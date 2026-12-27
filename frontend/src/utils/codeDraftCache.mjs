// Account-scoped device draft cache. No identity is inferred from an access token.
// Legacy pp_code_* records are deliberately not read or migrated.
const TTL=7*86400000;
const MAX_CODE=256*1024;
export function createCodeCache({owner=null,storage=null,now=()=>Date.now(),currentOwner=()=>owner}={}){
 const memory=new Map();
 const getKey=(problemId,language)=>"bc:code-draft:v2:"+JSON.stringify([owner,problemId??null,language]);
 const current=()=>currentOwner()===owner;
 const persistent=typeof owner==="string"&&owner.length>0&&storage;
 function save(problemId,language,code){
  if(!current()||typeof code!=="string"||code.length>MAX_CODE)return false;
  const key=getKey(problemId,language),raw=JSON.stringify({code,ts:now()});
  try{if(persistent)storage.setItem(key,raw);else{memory.set(key,raw);while(memory.size>32)memory.delete(memory.keys().next().value);}return true;}catch{return false;}
 }
 function load(problemId,language){
  if(!current())return null;
  const key=getKey(problemId,language);
  try{
   const raw=persistent?storage.getItem(key):memory.get(key);
   if(typeof raw!=="string")return null;
   const record=JSON.parse(raw),age=now()-record.ts;
   if(typeof record.code!=="string"||record.code.length>MAX_CODE||!Number.isFinite(age)||age<0||age>=TTL)return null;
   return record.code;
  }catch{return null;}
 }
 function remove(problemId,language){
  if(!current())return;
  try{const key=getKey(problemId,language);if(persistent)storage.removeItem(key);else memory.delete(key);}catch{}
 }
 return {getKey,save,load,remove};
}
