// Public formative JSON only. Never use this cache for authenticated API data.
// A fresh manifest is required after 60 seconds; already-open teaching content
// may remain readable, but new offline navigation fails closed after expiry.
const BASE="/content/";
const HASH=/^[a-f0-9]{64}$/;
const ID=/^[A-Za-z0-9][A-Za-z0-9_.:-]{0,199}$/;
const MAX_BYTES=256*1024;
const TTL=60_000;
const MAX=128;
const MAX_SHARDS=512;
const MAX_PENDING=8;
const PAGE_SIZE=48;
const plain=x=>!!x&&typeof x==='object'&&!Array.isArray(x);
const exact=(x,keys)=>plain(x)&&Object.keys(x).length===keys.length&&keys.every(k=>Object.hasOwn(x,k));
const text=(x,max=MAX_BYTES)=>typeof x==='string'&&x.trim().length>0&&x.length<=max;
const validMap=m=>plain(m)&&Object.keys(m).length<=MAX_SHARDS&&Object.entries(m).every(([k,v])=>/^(lesson|question)-[a-f0-9]{2}$/.test(k)&&typeof v==='string'&&HASH.test(v));
export function validNeutral(v){
 return exact(v,['layout','cells','caption'])&&['array','flow','relation','timeline','passage'].includes(v.layout)&&text(v.caption,500)&&Array.isArray(v.cells)&&v.cells.length>=1&&v.cells.length<=12&&v.cells.every(c=>exact(c,['label','value'])&&text(c.label,80)&&text(c.value,180))&&new Set(v.cells.map(c=>c.label)).size===v.cells.length;
}
function validPublicVisual(v){
 if(!plain(v))return false;
 if(!Object.hasOwn(v,"visual"))return validNeutral(v);
 if(!exact(v,["layout","cells","caption","visual"])||!validNeutral({layout:v.layout,cells:v.cells,caption:v.caption}))return false;
 const g=v.visual,num=(x,lo,hi)=>typeof x==="number"&&Number.isFinite(x)&&x>=lo&&x<=hi;
 if(!plain(g))return false;
 if(g.kind==="coordinates")return exact(g,["kind","x","y","extent"])&&num(g.extent,1,1e9)&&num(g.x,-g.extent,g.extent)&&num(g.y,-g.extent,g.extent);
 return g.kind==="clock"&&exact(g,["kind","hour","minute"])&&num(g.hour,0,359.999999)&&num(g.minute,0,359.999999);
}
function validNeutralSequence(q){
 if(!Object.hasOwn(q,"neutral_sequence"))return true;
 const pages=q.neutral_sequence;
 if(!validNeutral(q.neutral)||!Array.isArray(pages)||pages.length<1||pages.length>16||!pages.every(validPublicVisual))return false;
 const first=pages[0],n=q.neutral;
 return first.layout===n.layout&&first.caption===n.caption&&first.cells.length===n.cells.length&&first.cells.every((c,i)=>c.label===n.cells[i].label&&c.value===n.cells[i].value);
}
export function validPublicQuestion(q){
 if(!plain(q))return false;
 const code=q.format==="code",keys=['kind','id','version','title','skill_id','mode','prompt','difficulty',code?'format':'options'];
 if(Object.hasOwn(q,'neutral'))keys.push('neutral');
 if(Object.hasOwn(q,'neutral_sequence'))keys.push('neutral_sequence');
 return exact(q,keys)&&q.kind==="question"&&q.mode==="public_formative_read_only"&&typeof q.id==='string'&&ID.test(q.id)
  &&text(q.prompt)&&text(q.title)&&text(q.version,200)&&typeof q.skill_id==='string'&&ID.test(q.skill_id)
  &&['easy','medium','hard','beginner','intermediate','advanced','expert'].includes(q.difficulty)
  &&(code||(Array.isArray(q.options)&&q.options.length>=2&&q.options.length<=6&&q.options.every(x=>text(x))))
  &&(!Object.hasOwn(q,'neutral')||validNeutral(q.neutral))&&validNeutralSequence(q);
}
// Keep the client lesson boundary as narrow as the canonical CDN exporter.
const PHASES=["feel","discover","predict","build","break","transfer","return"];
export function validPublicLesson(item){
 const keys=["kind","id","version","title","skill_id","mode","objective","theme","scenes"];
 if(!exact(item,keys)||item.kind!=="lesson"||item.mode!=="public_formative_read_only"
    ||typeof item.id!=="string"||!ID.test(item.id)||typeof item.skill_id!=="string"||!ID.test(item.skill_id)
    ||!text(item.version,200)||!text(item.title)||!text(item.objective)||!text(item.theme,80)
    ||!Array.isArray(item.scenes)||item.scenes.length!==PHASES.length)return false;
 return item.scenes.every((scene,i)=>{
  const phase=PHASES[i],required=["phase","title","narration"];
  if(!plain(scene)||scene.phase!==phase||!text(scene.title)||!text(scene.narration))return false;
  if(phase==="predict")return exact(scene,[...required,"prompt","options"])&&text(scene.prompt)
    &&Array.isArray(scene.options)&&scene.options.length>=2&&scene.options.length<=6
    &&scene.options.every(v=>text(v));
  if(phase==="discover"&&(Object.hasOwn(scene,"code")||Object.hasOwn(scene,"language")))
    return exact(scene,[...required,"code","language"])&&text(scene.code)&&text(scene.language,80);
  if(phase==="build"&&Object.hasOwn(scene,"visual_lab"))
    return exact(scene,[...required,"visual_lab"])&&scene.visual_lab===true;
  return exact(scene,required);
 });
}
function validShardEntry(e){return exact(e,["id","version","title","skill_id","hash"])&&validEntry({id:e.id,version:e.version,title:e.title,hash:e.hash})&&typeof e.skill_id==="string"&&ID.test(e.skill_id);}
function validEntry(e){return exact(e,['id','version','title','hash'])&&typeof e.id==='string'&&ID.test(e.id)&&text(e.version,200)&&text(e.title,200)&&typeof e.hash==='string'&&HASH.test(e.hash);}

function bounded(promise,ms){let timer;return Promise.race([promise,new Promise((_,reject)=>{timer=setTimeout(()=>reject(Error("Cache unavailable")),ms)})]).finally(()=>clearTimeout(timer));}
export async function sha256(text){
 const bytes=new TextEncoder().encode(text);
 const digest=await crypto.subtle.digest("SHA-256",bytes);
 return Array.from(new Uint8Array(digest),x=>x.toString(16).padStart(2,"0")).join("");
}
export function validManifest(m){
 return plain(m)&&m.schema===1&&Number.isInteger(m.count)&&m.count>=0&&m.count<=14000&&validMap(m.shards)&&(!Object.hasOwn(m,'catalog')||validMap(m.catalog))&&(m.count!==0||Object.keys(m.shards).length===0&&Object.keys(m.catalog??{}).length===0);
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
   if(r.body?.getReader){
    const reader=r.body.getReader(),decoder=new TextDecoder("utf-8",{fatal:true});
    let size=0,raw="";
    try{for(;;){const {done,value}=await reader.read();if(done)break;size+=value.byteLength;
      if(size>MAX_BYTES){void reader.cancel().catch(()=>{});throw Error("Content too large");}
      raw+=decoder.decode(value,{stream:true});}
      return raw+decoder.decode();
    }finally{reader.releaseLock();}
   }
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
  if(pending.size>=MAX_PENDING)throw Error("Too many content reads");
  const promise=(async()=>{
   let raw=null;
   try{if(persistent)raw=await bounded(Promise.resolve().then(()=>persistent.get(key)),300);}catch{}
   if(typeof raw!=="string"||new TextEncoder().encode(raw).length>MAX_BYTES||await hash(raw)!==key){
    raw=await fetchText("objects/"+key+".json","force-cache");
    if(await hash(raw)!==key)throw Error("Content integrity failure");
   }
   const value=JSON.parse(raw);
   remember(key,value);
   if(persistent)void Promise.resolve().then(()=>persistent.put(key,raw)).catch(()=>{});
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
   if(!exact(list,["schema","entries"])||list.schema!==1||!Array.isArray(list.entries)||list.entries.length>m.count||!list.entries.every(validShardEntry)||new Set(list.entries.map(e=>e.id)).size!==list.entries.length)return null;
   const matches=list.entries.filter(x=>x?.id===id);
   if(matches.length!==1||typeof matches[0].hash!=="string"||!HASH.test(matches[0].hash))return null;
   const entry=matches[0],payload=await object(entry.hash);
   // A manifest may have expired or been replaced while object reads were in flight.
   if(m!==manifest||now()>=expires)return null;
   if(!plain(payload)||payload.kind!==kind||payload.id!==id||payload.version!==entry.version||payload.mode!=="public_formative_read_only"||(kind==="question"?!validPublicQuestion(payload):!validPublicLesson(payload)))return null;
   if(payload.skill_id!==entry.skill_id||Array.from(payload.title.trim()).slice(0,200).join("")!==entry.title)return null;
   return structuredClone(payload);
  }catch{return null;}
 }
 // Public catalog discovery is informational only, never a launch entitlement.
 async function listSkill(kind,skill,page=1){
  if(!["lesson","question"].includes(kind)||typeof skill!=="string"||!ID.test(skill)||!Number.isSafeInteger(page)||page<1)return null;
  try{
   const m=await index();if(!m||!m.catalog)return null;
   const current=()=>m===manifest&&now()<expires;
   const bucket=m.catalog[kind+"-"+(await hash(skill)).slice(0,2)];
   if(!bucket)return current()?{skill_id:skill,kind,page,pages:0,total:0,entries:[]}:null;
   const directory=await object(bucket);
   if(!exact(directory,["schema","groups"])||directory.schema!==1||!Array.isArray(directory.groups)||directory.groups.length>m.count)return null;
   const matches=directory.groups.filter(g=>g?.skill_id===skill);
   if(!matches.length)return current()?{skill_id:skill,kind,page,pages:0,total:0,entries:[]}:null;
   if(matches.length!==1)return null;
   const g=matches[0];
   if(!exact(g,["skill_id","count","pages"])||!Number.isSafeInteger(g.count)||g.count<1||g.count>m.count||!Array.isArray(g.pages)||g.pages.length!==Math.ceil(g.count/PAGE_SIZE)||!g.pages.every(x=>typeof x==="string"&&HASH.test(x))||new Set(g.pages).size!==g.pages.length)return null;
   if(page>g.pages.length)return current()?{skill_id:skill,kind,page,pages:g.pages.length,total:g.count,entries:[]}:null;
   const data=await object(g.pages[page-1]),size=Math.min(PAGE_SIZE,g.count-(page-1)*PAGE_SIZE);
   if(!exact(data,["schema","kind","skill_id","page","entries"])||data.schema!==1||data.kind!==kind||data.skill_id!==skill||data.page!==page||!Array.isArray(data.entries)||data.entries.length!==size||!data.entries.every(validEntry)||new Set(data.entries.map(e=>e.id)).size!==size||!current())return null;
   return {skill_id:skill,kind,page,pages:g.pages.length,total:g.count,entries:structuredClone(data.entries)};
  }catch{return null;}
 }
 let prefetching=0;
 async function prefetch(kind,id){
  const conn=typeof navigator!=="undefined"?navigator.connection:null;
  if(conn?.saveData||["slow-2g","2g"].includes(conn?.effectiveType)||prefetching>=2||typeof document!=="undefined"&&document.hidden)return;
  prefetching++;try{await get(kind,id);}finally{prefetching--;}
 }
 return {get,prefetch,listSkill};
}

// Dedicated public cache. Do not migrate legacy account-scoped data into it.
function publicVault(){
 let opening;
 function open(){
  if(opening)return opening;
  opening=new Promise((resolve,reject)=>{
   if(typeof indexedDB==="undefined"){reject(Error("No IndexedDB"));return;}
   const request=indexedDB.open("bountycode-public-content",1);
   request.onupgradeneeded=()=>{if(!request.result.objectStoreNames.contains("objects")){const store=request.result.createObjectStore("objects",{keyPath:"key"});store.createIndex("at","at");}};
   request.onsuccess=()=>{const db=request.result;db.onversionchange=()=>{db.close();opening=undefined;};resolve(db);};
   request.onerror=()=>reject(request.error);
   request.onblocked=()=>reject(Error("Cache upgrade blocked"));
  }).catch(e=>{opening=undefined;throw e;});
  return opening;
 }
 return {
  async get(key){const db=await open();return new Promise((resolve,reject)=>{const r=db.transaction("objects").objectStore("objects").get(key);r.onsuccess=()=>resolve(r.result?.raw??null);r.onerror=()=>reject(r.error);});},
  async put(key,raw){const db=await open();return new Promise((resolve,reject)=>{const tx=db.transaction("objects","readwrite"),store=tx.objectStore("objects");store.put({key,raw,at:Date.now()});const count=store.count();count.onsuccess=()=>{let excess=count.result-MAX;if(excess<=0)return;const cursor=store.indexNames.contains("at")?store.index("at").openKeyCursor():store.openKeyCursor();cursor.onsuccess=()=>{const row=cursor.result;if(row&&excess>0){store.delete(row.primaryKey);excess--;row.continue();}};};tx.oncomplete=()=>resolve();tx.onabort=()=>reject(tx.error);tx.onerror=()=>reject(tx.error);});}
 };
}
export const publicContent=createContentLoader({persistent:publicVault()});
// Only plain internal lesson/practice/coding destinations are eligible for speculative public reads.
// Assessment, reference-answer, repair and arbitrary URLs must never be prefetched here.
export function publicDestination(path){
 if(typeof path!=="string")return null;
 const m=/^\/(lessons|prepare\/practice|solve)\/([^/?#]+)$/.exec(path);
 if(!m)return null;
 try{const id=decodeURIComponent(m[2]);return ID.test(id)?{kind:m[1]==="lessons"?"lesson":"question",id}:null;}catch{return null;}
}
export function prefetchDestination(path){
 const target=publicDestination(path);
 if(target)void publicContent.prefetch(target.kind,target.id);
}
