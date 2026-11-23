import sys
src=open(sys.argv[1],encoding='utf8').read()
i=src.index('<div class="wrap">')
head,body=src[:i],src[i:]
icon="data:image/svg+xml,"+"%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' rx='14' fill='%232F55D4'/%3E%3Cpath d='M14 18c6-2 12-2 18 2 6-4 12-4 18-2v28c-6-2-12-2-18 2-6-4-12-4-18-2z' fill='none' stroke='white' stroke-width='4' stroke-linejoin='round'/%3E%3Cpath d='M18 40h12' stroke='%23FFE066' stroke-width='5' stroke-linecap='round'/%3E%3C/svg%3E"
shim=r'''<script>
/* Standalone build: Claude via the user's own API key, free translator otherwise */
window.STANDALONE=true;
const KEY_LS="milim-sheli-apikey";
function getKey(){try{return localStorage.getItem(KEY_LS)||""}catch(e){return ""}}
function setKey(k){try{k?localStorage.setItem(KEY_LS,k):localStorage.removeItem(KEY_LS)}catch(e){}}
async function claudeJson(prompt){
  const key=getKey();if(!key)throw {code:"no_key"};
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
  const text=(data.content||[]).filter(b=>b.type==="text").map(b=>b.text).join("");
  const m=text.match(/\{[\s\S]*\}/);if(!m)throw {code:"invalid_json"};
  return JSON.parse(m[0]);
}
window.claude={use:async n=>n==="sample"?{json:claudeJson}:null};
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
errMsg=function(e){
  if(e&&e.code==="no_key")return "התכונה הזאת עובדת עם מפתח Claude. אפשר להוסיף אותו בהגדרות (⚙ למעלה).";
  if(e&&e.code==="bad_key")return "מפתח ה־Claude לא תקין. בדקי אותו בהגדרות (⚙).";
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
body=body.replace('"התחברי ל־claude.ai כדי לשמור בין מכשירים"','"המילים נשמרות בדפדפן הזה. לגיבוי: ⚙ ואז ייצוא"')
body=body.replace('התרגום האוטומטי עובד כשפותחים את הקישור ב־claude.ai. אפשר להקליד תרגום משלך.','התרגום האוטומטי לא זמין כרגע. אפשר להקליד תרגום משלך.')
open(sys.argv[2],'w',encoding='utf8').write(out+body+'</html>\n')
