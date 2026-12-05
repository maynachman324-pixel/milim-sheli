#!/usr/bin/env python3
"""Build the standalone site of the volunteer-hours app (Netlify) from the same source as the claude.ai Artifact.

    python3 hitnadvut/build_site.py

Reads  hitnadvut/hitnadvut.html          (the source, also published as the Artifact)
Writes hitnadvut/site/index.html         (the site page)
       hitnadvut/site/_redirects         (Google sign-in through the site's own address, needed on iPhone/iPad)
The other files in hitnadvut/site (firebase-config.js, manifest, service worker, icons, _headers) are kept as they are.

The page keeps calling window.claude.use(...) exactly as in the Artifact; a small shim answers those calls here:
  db        -> Cloud Firestore (same document paths, real-time listeners, offline cache)
  user      -> the signed-in Google account (access itself is enforced by the Firestore security rules)
  downloads -> a normal browser download (share sheet on iPhone/iPad)
  mcp       -> Google Drive download_file_content, done with the Google sign-in's Drive read access
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'hitnadvut.html')
SITE = os.path.join(HERE, 'site')

src = open(SRC, encoding='utf-8').read()

# ---- wording that only fits the Artifact ----
REPL = [
    ('בטלפון: אם אחרי בחירת הקובץ המסך מתרוקן, העלו את הדוח מהמחשב או מדפדפן Safari בכתובת של המערכת. אפשר גם לשלוח את הקובץ לשיחה עם Claude, והוא ייבא אותו בשבילכם.',
     'בטלפון: אם בחירת הקובץ לא עובדת מתוך האפליקציה שבמסך הבית, פתחו את אותה כתובת ב־Safari.'),
    ('כל הנתונים והפעולות נגישים רק לבעלי המערכת ולמנהלים עם הרשאת עריכה (Editor). צופים אחרים רואים מסך חסום ואינם יכולים לקרוא או לשנות נתונים. כדי להוסיף מנהל/ת, שתפו את המערכת בהרשאת Editor.',
     'הנתונים שמורים ב־Firebase. רק חשבון ה־Google שמוגדר בכללי האבטחה של Firebase יכול לקרוא אותם או לשנות אותם. כל חשבון אחר מקבל מסך חסום. <button class="btn sm" data-act="site-signout">התנתקות</button>'),
    ('ההורדה אינה זמינה בתצוגה הזו. פתחו את המערכת ב־claude.ai.', 'ההורדה אינה זמינה בדפדפן הזה.'),
    ("'כדי לקרוא את קובץ הממצים צריך לחבר את Google Drive: ב־claude.ai ← הגדרות ← מחברים.'", "'כדי לקרוא את קובץ הממצים צריך להתחבר מחדש עם Google ולאשר גישת קריאה לדרייב. לחצו \"רענון עכשיו\".'"),
    ("'החיבור ל־Google Drive פג. חברו אותו מחדש ב־claude.ai ← הגדרות ← מחברים.'", "'הגישה לדרייב פגה. לחצו \"רענון עכשיו\" והתחברו שוב עם Google.'"),
    ("'בתצוגה הזו אין גישה ל־Google Drive. פתחו את המערכת ב־claude.ai.'", "'אין גישה ל־Google Drive בדפדפן הזה.'"),
]
for a, b in REPL:
    if a not in src:
        sys.exit('build_site: text to replace not found: ' + a[:60])
    src = src.replace(a, b)
src = src.replace("const APP_VERSION = 'גרסה ", "const APP_VERSION = 'אתר · גרסה ", 1)

# the <title> goes in the head
m = re.search(r'<title>.*?</title>\n?', src)
title = m.group(0).strip()
src = src[:m.start()] + src[m.end():]
src = src.replace('<meta name="claude:viewport-fit-sides" content="cover">\n', '', 1)

SHIM = r'''<script src="firebase-config.js"></script>
<script src="https://www.gstatic.com/firebasejs/10.12.2/firebase-app-compat.js"></script>
<script src="https://www.gstatic.com/firebasejs/10.12.2/firebase-auth-compat.js"></script>
<script src="https://www.gstatic.com/firebasejs/10.12.2/firebase-firestore-compat.js"></script>
<style>
#site-gate{position:fixed;inset:0;z-index:100;background:var(--bg,#f5f7f3);color:var(--ink,#1d2a23);display:flex;align-items:center;justify-content:center;padding:24px;font-family:"Heebo",system-ui,sans-serif}
#site-gate[hidden]{display:none!important}
#site-gate .box{max-width:420px;width:100%;display:flex;flex-direction:column;gap:14px;align-items:center;text-align:center}
#site-gate h1{font-family:"Frank Ruhl Libre","Heebo",Georgia,serif;font-size:1.8rem;margin:0;color:var(--accent,#2c6b4c)}
#site-gate p{margin:0;color:var(--muted,#5b6b61);line-height:1.6}
#site-gate .g{display:inline-flex;gap:10px;align-items:center;font:inherit;font-weight:600;font-size:1.05rem;padding:11px 20px;border-radius:10px;border:1px solid var(--line,#dde4dc);background:var(--surface,#fff);color:inherit;cursor:pointer}
#site-gate .err{color:var(--down,#b02a22)}
</style>
<script>
(function(){
  'use strict';
  var cfg = window.FIREBASE_CONFIG, ok = !!(cfg && cfg.apiKey && window.firebase);
  var DRIVE = 'https://www.googleapis.com/auth/drive.readonly', TOK = 'hitnadvut.driveToken';
  var IOS = /iPhone|iPad|iPod/.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
  if (ok) {
    var c = Object.assign({}, cfg);
    /* on the site's own address, sign-in goes through /__/auth on the same domain (see _redirects); Safari blocks the other way */
    if (location.protocol === 'https:' && !/firebaseapp\.com$|web\.app$/.test(location.hostname)) c.authDomain = location.host;
    firebase.initializeApp(c);
    var fs = firebase.firestore();
    fs.settings({ignoreUndefinedProperties: true, merge: true});
    fs.enablePersistence({synchronizeTabs: true}).catch(function(){});
  }
  function provider(){ var p = new firebase.auth.GoogleAuthProvider(); p.addScope(DRIVE); p.setCustomParameters({prompt: 'select_account'}); return p; }
  function saveTok(t){ try { if (t) sessionStorage.setItem(TOK, JSON.stringify({t: t, exp: Date.now() + 50 * 60000})); } catch (e) {} }
  function getTok(){ try { var v = JSON.parse(sessionStorage.getItem(TOK) || 'null'); return v && v.exp > Date.now() ? v.t : null; } catch (e) { return null; } }
  function dropTok(){ try { sessionStorage.removeItem(TOK); } catch (e) {} }

  /* ---- sign-in screen ---- */
  var gate;
  function showGate(html){
    if (!gate) { gate = document.createElement('div'); gate.id = 'site-gate'; document.body.appendChild(gate); }
    gate.innerHTML = '<div class="box" dir="rtl">' + html + '</div>'; gate.hidden = false;
    var b = gate.querySelector('[data-g="in"]'); if (b) b.onclick = signIn;
    var o = gate.querySelector('[data-g="out"]'); if (o) o.onclick = function(){ firebase.auth().signOut().then(function(){ location.reload(); }); };
  }
  function hideGate(){ if (gate) gate.hidden = true; }
  var G_ICON = '<svg width="20" height="20" viewBox="0 0 48 48" aria-hidden="true"><path fill="#FFC107" d="M43.6 20.5H42V20H24v8h11.3C33.7 32.7 29.2 36 24 36c-6.6 0-12-5.4-12-12s5.4-12 12-12c3.1 0 5.8 1.2 7.9 3l5.7-5.7C34 6.1 29.3 4 24 4 12.9 4 4 12.9 4 24s8.9 20 20 20 20-8.9 20-20c0-1.3-.1-2.4-.4-3.5z"/><path fill="#FF3D00" d="M6.3 14.7l6.6 4.8C14.7 15.1 19 12 24 12c3.1 0 5.8 1.2 7.9 3l5.7-5.7C34 6.1 29.3 4 24 4 16.3 4 9.7 8.3 6.3 14.7z"/><path fill="#4CAF50" d="M24 44c5.2 0 9.9-2 13.4-5.2l-6.2-5.2C29.2 35.1 26.7 36 24 36c-5.2 0-9.6-3.3-11.3-8l-6.5 5C9.5 39.6 16.2 44 24 44z"/><path fill="#1976D2" d="M43.6 20.5H42V20H24v8h11.3c-.8 2.2-2.2 4.2-4.1 5.6l6.2 5.2C36.9 39.2 44 34 44 24c0-1.3-.1-2.4-.4-3.5z"/></svg>';
  function gateSignIn(msg){ showGate('<h1>שעות התנדבות</h1><p>מעקב שעות התנדבות ומלגה. הכניסה עם חשבון Google.</p><button class="g" data-g="in">' + G_ICON + 'כניסה עם Google</button>' + (msg ? '<p class="err">' + msg + '</p>' : '')); }
  function signIn(){
    var a = firebase.auth();
    var after = function(r){ if (r && r.credential) saveTok(r.credential.accessToken); };
    var fail = function(e){ gateSignIn('הכניסה לא הצליחה: ' + ((e && (e.message || e.code)) || e)); };
    if (IOS && window.matchMedia('(display-mode: standalone)').matches) return a.signInWithRedirect(provider()).catch(fail);
    a.signInWithPopup(provider()).then(after, function(e){
      if (e && /popup-blocked|operation-not-supported|popup-closed-by-user|cancelled-popup/.test(e.code || '')) { if (/closed|cancelled/.test(e.code)) return gateSignIn(); return a.signInWithRedirect(provider()).catch(fail); }
      fail(e);
    });
  }

  var signedIn = new Promise(function(res){
    if (!ok) return;
    var a = firebase.auth();
    a.getRedirectResult().then(function(r){ if (r && r.credential) saveTok(r.credential.accessToken); }).catch(function(e){ gateSignIn('הכניסה לא הצליחה: ' + (e.message || e.code)); });
    a.onAuthStateChanged(function(u){
      if (!u) { dropTok(); return gateSignIn(); }
      /* one read to learn whether the security rules let this account in */
      firebase.firestore().doc('school/settings').get().then(function(){ hideGate(); res(u); }, function(e){
        if (e && e.code === 'permission-denied') showGate('<h1>אין גישה</h1><p>החשבון ' + (u.email || '') + ' לא מורשה לראות את הנתונים.</p><button class="g" data-g="out">התנתקות וכניסה עם חשבון אחר</button>');
        else { hideGate(); res(u); }
      });
    });
  });
  if (!ok) document.addEventListener('DOMContentLoaded', function(){ showGate('<h1>שעות התנדבות</h1><p>האתר עוד לא מחובר ל־Firebase. צריך למלא את firebase-config.js.</p>'); });
  document.addEventListener('click', function(e){ var t = e.target.closest && e.target.closest('[data-act="site-signout"]'); if (t) { e.preventDefault(); e.stopPropagation(); firebase.auth().signOut().then(function(){ location.reload(); }); } }, true);

  /* ---- Drive file download, with the Google sign-in's Drive read access ---- */
  function b64(buf){ var u = new Uint8Array(buf), s = '', i; for (i = 0; i < u.length; i += 0x8000) s += String.fromCharCode.apply(null, u.subarray(i, i + 0x8000)); return btoa(s); }
  function reauth(){
    var u = firebase.auth().currentUser; if (!u) return Promise.reject({code: 'needs_reauth'});
    return u.reauthenticateWithPopup(provider()).then(function(r){ var t = r.credential && r.credential.accessToken; saveTok(t); return t; },
      function(e){ if (e && /popup-blocked|operation-not-supported/.test(e.code || '')) { u.reauthenticateWithRedirect(provider()); return new Promise(function(){}); } throw {code: 'approval_required', message: e && e.message}; });
  }
  function driveGet(input, interactive, again){
    var t = getTok();
    var go = t ? Promise.resolve(t) : interactive ? reauth() : Promise.reject({code: 'approval_required'});
    return go.then(function(tok){
      return fetch('https://www.googleapis.com/drive/v3/files/' + encodeURIComponent(input.fileId) + '?alt=media&supportsAllDrives=true', {headers: {Authorization: 'Bearer ' + tok}});
    }).then(function(r){
      if (r.status === 401 || r.status === 403) { dropTok(); if (interactive && !again) return driveGet(input, true, true); throw {code: r.status === 401 ? 'approval_required' : 'tool_error', message: 'Drive ' + r.status}; }
      if (!r.ok) throw {code: r.status >= 500 ? 'server_unavailable' : 'tool_error', message: 'Drive ' + r.status, retryable: r.status >= 500};
      return r.arrayBuffer();
    }).then(function(buf){ return {content: [{type: 'resource', resource: {mimeType: 'application/octet-stream', blob: b64(buf)}}]}; });
  }
  var mcp = {
    callTool: function(server, tool, input){ return driveGet(input || {}, true); },
    watchTool: function(server, tool, input, handler, opts){
      var stop = false, run = function(){ driveGet(input || {}, false).then(function(r){ if (!stop) handler({type: 'data', result: r}); }, function(e){ if (!stop) handler({type: 'error', error: e}); }); };
      setTimeout(run, 0);
      var iv = setInterval(function(){ if (!document.hidden) run(); }, Math.max(30000, (opts && opts.refetchInterval) || 600000));
      return function(){ stop = true; clearInterval(iv); };
    },
    listTools: function(){ return Promise.resolve({servers: [{server: 'Google Drive', authStatus: 'connected', tools: [{name: 'download_file_content', description: ''}]}]}); },
    invalidate: function(){ return Promise.resolve(); }
  };

  /* ---- downloads: share sheet on iPhone/iPad, ordinary download elsewhere ---- */
  var MIME = {xlsx: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', csv: 'text/csv', json: 'application/json'};
  var downloads = {save: function(req){
    var ext = (req.filename.split('.').pop() || '').toLowerCase(), type = MIME[ext] || 'application/octet-stream';
    var blob = req.data instanceof Blob ? req.data : new Blob([req.data], {type: type});
    var file; try { file = new File([blob], req.filename, {type: type}); } catch (e) {}
    var plain = function(){ var a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = req.filename; document.body.appendChild(a); a.click(); setTimeout(function(){ URL.revokeObjectURL(a.href); a.remove(); }, 4000); return {status: 'saved'}; };
    if (IOS && file && navigator.canShare && navigator.canShare({files: [file]})) {
      return navigator.share({files: [file]}).then(function(){ return {status: 'saved'}; }, function(e){ if (e && e.name === 'AbortError') throw {code: 'declined'}; return plain(); });
    }
    return Promise.resolve(plain());
  }};

  window.claude = {use: function(name){
    if (name === 'downloads') return Promise.resolve(downloads);
    if (!ok) return Promise.resolve(null);
    return signedIn.then(function(u){
      if (name === 'db') return firebase.firestore();
      if (name === 'mcp') return mcp;
      if (name === 'user') return {canEdit: function(){ return Promise.resolve(true); }, isOwner: function(){ return Promise.resolve(true); }, can: function(){ return Promise.resolve(true); },
        id: function(){ return Promise.resolve(u.uid); }, me: function(){ return Promise.resolve({id: u.uid, name: u.displayName || '', email: u.email || null}); }, profiles: function(){ return Promise.resolve({}); }};
      return null;
    });
  }};

  if ('serviceWorker' in navigator) window.addEventListener('load', function(){ navigator.serviceWorker.register('sw.js').catch(function(){}); });
})();
</script>'''

HEAD = '''<!doctype html>
<html lang="he" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
''' + title + '''
<meta name="theme-color" content="#2c6b4c">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="default">
<meta name="apple-mobile-web-app-title" content="התנדבות">
<link rel="manifest" href="manifest.webmanifest">
<link rel="icon" href="icon-192.png" type="image/png">
<link rel="apple-touch-icon" href="apple-touch-icon.png">
<style>:root{color-scheme:light;padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}body{margin:0;font:14px system-ui,sans-serif}img{max-width:100%}[hidden]{display:none!important}</style>
''' + SHIM + '''
</head>
<body>
'''

out = HEAD + src + '\n</body>\n</html>\n'
os.makedirs(SITE, exist_ok=True)
open(os.path.join(SITE, 'index.html'), 'w', encoding='utf-8').write(out)

# ---- Google sign-in proxy (same-domain auth handler, needed by Safari on iPhone/iPad) ----
cfg_js = open(os.path.join(SITE, 'firebase-config.js'), encoding='utf-8').read()
pid = re.search(r'projectId\s*:\s*["\']([^"\']+)', cfg_js)
redirects = '# Google sign-in runs through the site\'s own address (Firebase "proxy auth requests")\n'
if pid:
    redirects += '/__/auth/*  https://%s.firebaseapp.com/__/auth/:splat  200\n' % pid.group(1)
open(os.path.join(SITE, '_redirects'), 'w', encoding='utf-8').write(redirects)

print('built', os.path.relpath(os.path.join(SITE, 'index.html')), '(%d KB)' % (len(out.encode()) // 1024), '| Firebase project:', pid.group(1) if pid else 'not set yet')
