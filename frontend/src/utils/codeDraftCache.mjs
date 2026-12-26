// Account-scoped device draft cache. No identity is inferred from an access token.
// Legacy pp_code_* records are deliberately not read or migrated.
const TTL=7*86400000;
const MAX_CODE=256*1024;
const DRAFT_DB="bountycode-user-drafts";
const DRAFT_STORE="drafts";
function defaultDraftDb(){
 if(typeof indexedDB==="undefined")return null;
 let opening;
 const open=()=>{
  if(opening)return opening;
  opening=new Promise((resolve,reject)=>{
   const req=indexedDB.open(DRAFT_DB,1);
   req.onupgradeneeded=()=>{if(!req.result.objectStoreNames.contains(DRAFT_STORE))req.result.createObjectStore(DRAFT_STORE,{keyPath:"key"});};
   req.onsuccess=()=>{const db=req.result;db.onversionchange=()=>db.close();resolve(db);};
   req.onerror=()=>reject(req.error||Error("Draft storage unavailable"));
  }).catch(error=>{opening=null;throw error;});
  return opening;
 };
 const operation=(mode,fn)=>open().then(db=>new Promise((resolve,reject)=>{
  const tx=db.transaction(DRAFT_STORE,mode),request=fn(tx.objectStore(DRAFT_STORE));
  request.onsuccess=()=>resolve(request.result);request.onerror=()=>reject(request.error);
 }));
 return {get:key=>operation("readonly",store=>store.get(key)),put:record=>operation("readwrite",store=>store.put(record)),remove:key=>operation("readwrite",store=>store.delete(key))};
}
export function createCodeCache({owner=null,storage=null,idb=null,now=()=>Date.now(),currentOwner=()=>owner}={}){
 const memory=new Map();
 const getKey=(problemId,language)=>"bc:code-draft:v2:"+JSON.stringify([owner,problemId??null,language]);
 const current=()=>currentOwner()===owner;
 const persistent=typeof owner==="string"&&owner.length>0&&storage;
 const indexed=typeof owner==="string"&&owner.length>0?(idb||defaultDraftDb()):null;
 const validRecord=(record)=>record&&typeof record.code==="string"&&record.code.length<=MAX_CODE&&Number.isFinite(record.ts)&&now()-record.ts>=0&&now()-record.ts<TTL;
 function save(problemId,language,code){
  if(!current()||typeof code!=="string"||code.length>MAX_CODE)return false;
  const key=getKey(problemId,language),raw=JSON.stringify({code,ts:now()});
  try{if(persistent)storage.setItem(key,raw);memory.set(key,raw);while(memory.size>32)memory.delete(memory.keys().next().value);}catch{if(!indexed)return false;}
  if(indexed)void Promise.resolve(indexed.put({key,owner,code,ts:now()})).catch(()=>{});
  return true;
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
 async function hydrate(problemId,language){
  if(!current())return null;
  const key=getKey(problemId,language),sync=load(problemId,language);
  if(sync){if(indexed)void Promise.resolve(indexed.put({key,owner,code:sync,ts:now()})).catch(()=>{});return sync;}
  if(!indexed)return null;
  try{const record=await indexed.get(key);if(!current()||!validRecord(record))return null;const raw=JSON.stringify({code:record.code,ts:record.ts});memory.set(key,raw);try{if(persistent)storage.setItem(key,raw);}catch{}return record.code;}catch{return null;}
 }
 function remove(problemId,language){
  if(!current())return;
  try{const key=getKey(problemId,language);if(persistent)storage.removeItem(key);memory.delete(key);if(indexed)void Promise.resolve(indexed.remove(key)).catch(()=>{});}catch{}
 }
 return {getKey,save,load,hydrate,remove};
}
