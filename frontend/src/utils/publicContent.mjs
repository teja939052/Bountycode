// Public formative JSON only. Never use this cache for authenticated API data.
// A fresh manifest is required after 60 seconds; already-open teaching content
// may remain readable, but new offline navigation fails closed after expiry.
const BASE="/content/";
const HASH=/^[a-f0-9]{64}$/;
const ID=/^[A-Za-z0-9][A-Za-z0-9_.:-]{0,199}$/;
const MAX_BYTES=256*1024;
const TTL=60_000;
const MAX=128;
export async function sha256(text){
 const bytes=new TextEncoder().encode(text);
 const digest=await crypto.subtle.digest("SHA-256",bytes);
 return Array.from(new Uint8Array(digest),x=>x.toString(16).padStart(2,"0")).join("");
}
export function validManifest(m){
 return !!m&&m.schema===1&&Number.isInteger(m.count)&&m.count>=0&&m.count<=14000&&m.shards&&typeof m.shards==="object"&&!Array.isArray(m.shards)&&Object.entries(m.shards).every(([k,v])=>/^(lesson|question)-[a-f0-9]{2}$/.test(k)&&typeof v==="string"&&HASH.test(v));
}
export function createContentLoader({fetcher=(...args)=>fetch(...args),persistent=null,hash=sha256,now=()=>Date.now()}={}){
 const memory=new Map(),pending=new Map();
 let manifest=null,expires=0,manifestPending=null;
 const remember=(key,value)=>{memory.delete(key);memory.set(key,value);while(memory.size>MAX)memory.delete(memory.keys().next().value);};
 async function fetchText(path,cache){
  const controller=new AbortController(),timer=setTimeout(()=>controller.abort(),4000);
  try{
   const r=await fetcher(BASE+path,{cache,credentials:"omit",redirect:"error",signal:controller.signal});
   if(!r.ok||!r.headers.get("content-type")?.includes("application/json"))throw Error("Content unavailable");
   const length=Number(r.headers.get("content-length")||0);
   if(length>MAX_BYTES)throw Error("Content too large");
   const raw=await r.text();if(new TextEncoder().encode(raw).length>MAX_BYTES)throw Error("Content too large");return raw;
  }finally{clearTimeout(timer);}
 }
 async function index(){
  if(manifest&&now()<expires)return manifest;
  if(manifestPending)return manifestPending;
  manifestPending=(async()=>{try{const next=JSON.parse(await fetchText("manifest.json","no-store"));if(!validManifest(next))throw Error("Invalid manifest");manifest=next;expires=now()+TTL;return next;}catch{manifest=null;expires=0;return null;}finally{manifestPending=null;}})();
  return manifestPending;
 }
 async function object(key){
  if(!HASH.test(key))throw Error("Invalid object hash");
  if(memory.has(key)){const value=memory.get(key);remember(key,value);return value;}
  if(pending.has(key))return pending.get(key);
  const promise=(async()=>{
   let raw=null;
   try{raw=await persistent?.get(key);}catch{}
   if(typeof raw!=="string"||new TextEncoder().encode(raw).length>MAX_BYTES||await hash(raw)!==key){
    raw=await fetchText("objects/"+key+".json","force-cache");
    if(await hash(raw)!==key)throw Error("Content integrity failure");
   }
   const value=JSON.parse(raw);
   remember(key,value);
   if(persistent)void persistent.put(key,raw).catch(()=>{});
   return value;
  })().finally(()=>pending.delete(key));
  pending.set(key,promise);return promise;
 }
 async function get(kind,id){
  if(!["lesson","question"].includes(kind)||typeof id!=="string"||!ID.test(id))return null;
  try{
   const m=await index();if(!m)return null;
   const shard=m.shards[kind+"-"+(await hash(id)).slice(0,2)];if(!shard)return null;
   const list=await object(shard);
   if(list.schema!==1||!Array.isArray(list.entries))return null;
   const matches=list.entries.filter(x=>x?.id===id);
   if(matches.length!==1||typeof matches[0].hash!=="string"||!HASH.test(matches[0].hash))return null;
   const entry=matches[0],payload=await object(entry.hash);
   if(payload.kind!==kind||payload.id!==id||payload.version!==entry.version||payload.mode!=="public_formative_read_only")return null;
   return structuredClone(payload);
  }catch{return null;}
 }
 let prefetching=0;
 async function prefetch(kind,id){
  const conn=typeof navigator!=="undefined"?navigator.connection:null;
  if(conn?.saveData||["slow-2g","2g"].includes(conn?.effectiveType)||prefetching>=2)return;
  prefetching++;try{await get(kind,id);}finally{prefetching--;}
 }
 return {get,prefetch};
}

// Dedicated public cache. Do not migrate legacy account-scoped data into it.
function publicVault(){
 let opening;
 function open(){
  if(opening)return opening;
  opening=new Promise((resolve,reject)=>{
   if(typeof indexedDB==="undefined"){reject(Error("No IndexedDB"));return;}
   const request=indexedDB.open("bountycode-public-content",1);
   request.onupgradeneeded=()=>request.result.createObjectStore("objects",{keyPath:"key"});
   request.onsuccess=()=>{const db=request.result;db.onversionchange=()=>{db.close();opening=undefined;};resolve(db);};
   request.onerror=()=>reject(request.error);
   request.onblocked=()=>reject(Error("Cache upgrade blocked"));
  }).catch(e=>{opening=undefined;throw e;});
  return opening;
 }
 return {
  async get(key){const db=await open();return new Promise((resolve,reject)=>{const r=db.transaction("objects").objectStore("objects").get(key);r.onsuccess=()=>resolve(r.result?.raw??null);r.onerror=()=>reject(r.error);});},
  async put(key,raw){const db=await open();return new Promise((resolve,reject)=>{const tx=db.transaction("objects","readwrite"),store=tx.objectStore("objects");store.put({key,raw,at:Date.now()});const r=store.getAll();r.onsuccess=()=>{const rows=r.result.sort((a,b)=>a.at-b.at);for(const row of rows.slice(0,Math.max(0,rows.length-MAX)))store.delete(row.key);};tx.oncomplete=()=>resolve();tx.onabort=()=>reject(tx.error);tx.onerror=()=>reject(tx.error);});}
 };
}
export const publicContent=createContentLoader({persistent:publicVault()});
