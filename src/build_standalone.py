import sys
src=open(sys.argv[1],encoding='utf8').read()
i=src.index('<div class="wrap">')
head,body=src[:i],src[i:]
icon="data:image/svg+xml,"+"%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' rx='14' fill='%232F55D4'/%3E%3Cpath d='M14 18c6-2 12-2 18 2 6-4 12-4 18-2v28c-6-2-12-2-18 2-6-4-12-4-18-2z' fill='none' stroke='white' stroke-width='4' stroke-linejoin='round'/%3E%3Cpath d='M18 40h12' stroke='%23FFE066' stroke-width='5' stroke-linecap='round'/%3E%3C/svg%3E"
shim=r'''<script src="firebase-config.js"></script>
<script src="https://www.gstatic.com/firebasejs/10.12.2/firebase-app-compat.js"></script>
<script src="https://www.gstatic.com/firebasejs/10.12.2/firebase-auth-compat.js"></script>
<script src="https://www.gstatic.com/firebasejs/10.12.2/firebase-firestore-compat.js"></script>
<script>
/* Standalone build.
   Sync: Firebase Auth (email + password) and Firestore at data/users/{uid}/{doc}, the same shape the Artifact db uses.
   AI: Claude Messages API with the user's own key, kept in her private Firestore doc so every device has it.
   Without a key: free MyMemory translation (see the script after the app). */
window.STANDALONE=true;
const KEY_LS="milim-sheli-apikey";
let fb=null,fbUser=null,apiKey="";
try{apiKey=localStorage.getItem(KEY_LS)||""}catch(e){}
const cfg=window.FIREBASE_CONFIG;
const syncReady=!!(cfg&&cfg.apiKey&&window.firebase);
if(syncReady){try{fb=firebase.initializeApp(cfg);firebase.firestore().enablePersistence({synchronizeTabs:true}).catch(()=>{})}catch(e){fb=null}}
const authKnown=new Promise(res=>{if(!fb)return res(null);firebase.auth().onAuthStateChanged(u=>{fbUser=u;res(u)})});
function keyDoc(){return firebase.firestore().doc("data/users/"+fbUser.uid+"/secret_apikey")}
authKnown.then(async u=>{if(!u)return;try{const d=await keyDoc().get();const k=d.exists?(d.data().key||""):"";
  if(k){apiKey=k;try{localStorage.setItem(KEY_LS,k)}catch(e){}}else if(apiKey){await keyDoc().set({type:"secret",key:apiKey})}}catch(e){}});
function getKey(){return apiKey}
async function setKey(k){apiKey=k;try{k?localStorage.setItem(KEY_LS,k):localStorage.removeItem(KEY_LS)}catch(e){}
  if(fbUser){try{k?await keyDoc().set({type:"secret",key:k}):await keyDoc().delete()}catch(e){}}}
window.keySyncs=()=>!!fbUser;
/* Key type picks the provider: AIza… = Google Gemini (free tier), sk-ant… = Claude */
window.keyProvider=k=>/^AIza/.test(k||"")?"Gemini של Google":"Claude";
function parseJsonText(text){const m=String(text||"").match(/\{[\s\S]*\}/);if(!m)throw {code:"invalid_json"};return JSON.parse(m[0])}
const GEMINI_MODELS=["gemini-flash-latest","gemini-2.5-flash","gemini-2.0-flash"];
let geminiModel=null;
async function geminiJson(prompt,key){
  const models=geminiModel?[geminiModel]:GEMINI_MODELS;
  for(const model of models){
    let res;
    try{res=await fetch("https://generativelanguage.googleapis.com/v1beta/models/"+model+":generateContent",{method:"POST",headers:{"content-type":"application/json","x-goog-api-key":key},
      body:JSON.stringify({contents:[{role:"user",parts:[{text:prompt}]}],generationConfig:{responseMimeType:"application/json"}})})}
    catch(e){throw {code:"network"}}
    if(res.status===404)continue;
    if(res.status===400||res.status===401||res.status===403){let t="";try{t=await res.text()}catch(e){}if(/API.?key|PERMISSION|API_KEY/i.test(t))throw {code:"bad_key"};throw {code:"api_error"}}
    if(res.status===429)throw {code:"rate_limited"};
    if(!res.ok)throw {code:"api_error"};
    geminiModel=model;
    const data=await res.json();
    const text=((data.candidates||[])[0]?.content?.parts||[]).map(p=>p.text||"").join("");
    if(!text)throw {code:"refusal"};
    return parseJsonText(text);
  }
  throw {code:"api_error"};
}
async function claudeJson(prompt){
  const key=getKey();if(!key)throw {code:"no_key"};
  if(/^AIza/.test(key))return geminiJson(prompt,key);
  let res;
  try{res=await fetch("https://api.anthropic.com/v1/messages",{method:"POST",headers:{"content-type":"application/json","x-api-key":key,"anthropic-version":"2026-10-21","anthropic-beta":"server-side-fallback-2026-07-01","anthropic-dangerous-direct-browser-access":"true"},
    body:JSON.stringify({model:"claude-opus-5-5",max_tokens:4000,output_config:{effort:"low"},fallbacks:"default",
      messages:[{role:"user",content:prompt+"\n\nReply with the JSON object only, with no other text."}]})})}
  catch(e){throw {code:"network"}}
  if(res.status===401||res.status===403)throw {code:"bad_key"};
  if(res.status===429)throw {code:"rate_limited"};
  if(!res.ok)throw {code:"api_error"};
  const data=await res.json();
  if(data.stop_reason==="refusal")throw {code:"refusal"};
  return parseJsonText((data.content||[]).filter(b=>b.type==="text").map(b=>b.text).join(""));
}
window.claude={use:async n=>{
  if(n==="sample")return {json:claudeJson};
  if(n==="db"){const u=await authKnown;return u?firebase.firestore():null}
  if(n==="user"){const u=await authKnown;return u?{id:async()=>u.uid}:null}
  return null;
}};
/* Account section inside the ⚙ sheet */
const AUTH_ERR={"auth/invalid-email":"כתובת המייל לא תקינה.","auth/missing-password":"צריך סיסמה.","auth/weak-password":"הסיסמה צריכה לפחות 6 תווים.","auth/email-already-in-use":"כבר יש חשבון עם המייל הזה. לחצי \"התחברות\".","auth/invalid-credential":"המייל או הסיסמה לא נכונים.","auth/wrong-password":"הסיסמה לא נכונה.","auth/user-not-found":"אין חשבון עם המייל הזה. לחצי \"יצירת חשבון\".","auth/too-many-requests":"יותר מדי ניסיונות. נסי שוב בעוד כמה דקות.","auth/network-request-failed":"אין חיבור לאינטרנט.","auth/operation-not-allowed":"צריך להפעיל התחברות עם מייל וסיסמה ב־Firebase."};
window.accountHtml=()=>{
  if(!fb)return `<div class="stack" style="gap:8px"><div class="label">סנכרון בין מכשירים</div><div class="small muted">הסנכרון עוד לא הוגדר באתר הזה, ולכן המילים נשמרות רק בדפדפן הזה.</div></div>`;
  if(fbUser)return `<div class="stack" style="gap:8px"><div class="label">החשבון שלך</div><div class="row"><span class="grow small">מחוברת כ־<b class="lat">${esc(fbUser.email||"")}</b>. המילים מסתנכרנות בין כל המכשירים שמחוברים לחשבון הזה.</span><button id="ac-out">התנתקות</button></div></div>`;
  return `<div class="stack" style="gap:8px"><div class="label">התחברות לסנכרון</div><div class="small muted">מתחברים עם אותו מייל וסיסמה באייפון, באייפד ובמחשב, וכל המילים מסתנכרנות ביניהם.</div>
    <input id="ac-em" type="email" dir="ltr" autocomplete="email" placeholder="מייל">
    <input id="ac-pw" type="password" dir="ltr" autocomplete="current-password" placeholder="סיסמה (לפחות 6 תווים)">
    <div class="row"><button class="primary" id="ac-in">התחברות</button><button id="ac-new">יצירת חשבון</button><button class="ghost" id="ac-reset">שכחתי סיסמה</button></div><div id="ac-st"></div></div>`;
};
window.accountBind=()=>{
  const st=t=>{const e=document.getElementById("ac-st");if(e)e.innerHTML=t};
  const fail=e=>st(`<div class="feedback no">${esc(AUTH_ERR[e&&e.code]||"ההתחברות לא הצליחה. נסי שוב.")}</div>`);
  const em=()=>document.getElementById("ac-em").value.trim(),pw=()=>document.getElementById("ac-pw").value;
  const done=()=>{st(`<div class="feedback ok">מחוברת. טוען את המילים שלך…</div>`);setTimeout(()=>location.reload(),600)};
  const i=document.getElementById("ac-in");if(i)i.onclick=()=>firebase.auth().signInWithEmailAndPassword(em(),pw()).then(done,fail);
  const n=document.getElementById("ac-new");if(n)n.onclick=()=>firebase.auth().createUserWithEmailAndPassword(em(),pw()).then(done,fail);
  const r=document.getElementById("ac-reset");if(r)r.onclick=()=>{if(!em())return st(`<div class="feedback no">כתבי קודם את המייל.</div>`);firebase.auth().sendPasswordResetEmail(em()).then(()=>st(`<div class="feedback ok">שלחתי מייל לאיפוס הסיסמה.</div>`),fail)};
  const o=document.getElementById("ac-out");if(o)o.onclick=()=>firebase.auth().signOut().then(()=>{try{localStorage.removeItem(KEY_LS)}catch(e){}location.reload()});
};
</script>
'''
post=r'''<script>
/* Free translation (MyMemory) when no Claude key is saved */
async function mm(text,from,to){
  const r=await fetch("https://api.mymemory.translated.net/get?q="+encodeURIComponent(text)+"&langpair="+from+"|"+to);
  if(!r.ok)throw {code:"network"};return r.json();
}
const _translate=translate,_translateSentence=translateSentence,_errMsg=errMsg;
translate=async function(term,context){
  if(getKey())return _translate(term,context);
  const he=isHe(term),d=await mm(term.trim(),he?"he":"en",he?"en":"he");
  const primary=String(d.responseData&&d.responseData.translatedText||"").trim();
  if(!primary)throw {code:"api_error"};
  const seen=new Set([primary.toLowerCase()]),alts=[];
  (d.matches||[]).sort((a,b)=>(+b.match||0)-(+a.match||0)).forEach(m=>{const t=String(m.translation||"").trim();if(t&&t.length<60&&!seen.has(t.toLowerCase())&&alts.length<4){seen.add(t.toLowerCase());alts.push({text:t,note:""})}});
  return {lang:he?"he":"en",en:he?primary:term,pos:"",primary,accepted:[primary],alternatives:alts,phrases:[],ctxNote:""};
};
translateSentence=async function(sen){
  if(getKey())return _translateSentence(sen);
  const d=await mm(sen.trim(),"en","he");const t=String(d.responseData&&d.responseData.translatedText||"").trim();if(!t)throw {};return t;
};
const _setSync=setSync;
setSync=function(m){_setSync(m);const c=document.getElementById("sync");if(!c)return;c.style.cursor="pointer";c.onclick=openSettings;if(m==="local"&&fb&&!fbUser){c.textContent="התחברי לסנכרון";c.title="לחיצה פותחת התחברות"}};
setSync(S.mode);
errMsg=function(e){
  if(e&&e.code==="no_key")return "התכונה הזאת עובדת עם מפתח AI. אפשר להוסיף מפתח Gemini חינמי בהגדרות (⚙ למעלה).";
  if(e&&e.code==="bad_key")return "מפתח ה־AI לא תקין. בדקי אותו בהגדרות (⚙).";
  if(e&&e.code==="rate_limited")return "הגעת למגבלת השימוש החינמית לרגע זה. נסי שוב בעוד דקה.";
  if(e&&e.code==="network")return "אין חיבור לאינטרנט, או ששירות התרגום לא זמין. נסי שוב.";
  return _errMsg(e);
};
</script>
'''
head=head.replace('<title>','<title>',1)
out=('<!doctype html><html lang="he" dir="rtl"><head><meta charset="utf-8">'
 '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
 '<meta name="theme-color" content="#2F55D4"><meta name="apple-mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-title" content="מילים שלי">'
 f'<link rel="icon" href="{icon}"><link rel="apple-touch-icon" href="{icon}">'
 '<style>:root{padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}body{margin:0}img{max-width:100%}[hidden]{display:none!important}</style>'
 + head.replace('<meta name="claude:viewport-fit-sides" content="cover">\n','') + '</head><body>')
mainstart=body.index('<script>')
body=body[:mainstart]+shim+body[mainstart:]
body=body.replace('lsLoad();setSync("local");route();initCaps();\n</script>','lsLoad();setSync("local");route();initCaps();\n</script>\n'+post,1)
assert post in body
body=body.replace('"התחברי ל־claude.ai כדי לשמור בין מכשירים"','"לחיצה פותחת התחברות לסנכרון בין מכשירים"')
body=body.replace('התרגום האוטומטי עובד כשפותחים את הקישור ב־claude.ai. אפשר להקליד תרגום משלך.','התרגום האוטומטי לא זמין כרגע. אפשר להקליד תרגום משלך.')
open(sys.argv[2],'w',encoding='utf8').write(out+body+'</html>\n')
