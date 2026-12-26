// Small, account-scoped queue for non-critical telemetry. It never stores
// private lesson answers or grading data. A server acknowledgement removes an
// item; a conflict remains visible until a caller explicitly retries/discards.
const DB_NAME="bountycode-offline-events";
const STORE="events";
const MAX_EVENTS=200;
const validOwner=owner=>typeof owner==="string"&&owner.length>0&&owner.length<=200;
const id=()=>globalThis.crypto?.randomUUID?.()||`${Date.now()}-${Math.random().toString(16).slice(2)}`;

function browserStore(){
 if(typeof indexedDB==="undefined")return null;
 let opening;
 const open=()=>{
  if(opening)return opening;
  opening=new Promise((resolve,reject)=>{
   const req=indexedDB.open(DB_NAME,1);
   req.onupgradeneeded=()=>{if(!req.result.objectStoreNames.contains(STORE))req.result.createObjectStore(STORE,{keyPath:"id"});};
   req.onsuccess=()=>{const db=req.result;db.onversionchange=()=>db.close();resolve(db);};
   req.onerror=()=>reject(req.error||Error("Offline queue unavailable"));
  }).catch(error=>{opening=null;throw error;});
  return opening;
 };
 const op=(mode,fn)=>open().then(db=>new Promise((resolve,reject)=>{const tx=db.transaction(STORE,mode),req=fn(tx.objectStore(STORE));req.onsuccess=()=>resolve(req.result);req.onerror=()=>reject(req.error);}));
 return {
  list:owner=>op("readonly",store=>store.getAll()).then(rows=>rows.filter(row=>row.owner===owner).sort((a,b)=>a.createdAt-b.createdAt)),
  put:item=>op("readwrite",store=>store.put(item)),
  remove:key=>op("readwrite",store=>store.delete(key)),
 };
}

export function createOfflineEventQueue({store=browserStore(),now=()=>Date.now(),makeId=id}={}){
 const memory=[];
 const list=async owner=>{
  if(!validOwner(owner))return [];
  try{return store?await store.list(owner):memory.filter(item=>item.owner===owner).sort((a,b)=>a.createdAt-b.createdAt);}
  catch{return memory.filter(item=>item.owner===owner).sort((a,b)=>a.createdAt-b.createdAt);}
 };
 const save=async item=>{if(store)try{await store.put(item);return;}catch{}memory.push(item);while(memory.length>MAX_EVENTS)memory.shift();};
 const remove=async key=>{if(store)try{await store.remove(key);}catch{}const index=memory.findIndex(item=>item.id===key);if(index>=0)memory.splice(index,1);};
 async function enqueue(owner,payload){
  if(!validOwner(owner)||!payload||typeof payload!=="object")throw Error("Offline event owner and payload are required");
  const item={id:makeId(),owner,payload,createdAt:now(),status:"queued",attempts:0};
  await save(item);return item;
 }
 async function replay(owner,send){
  const report={acknowledged:0,conflicts:0,retried:0,remaining:0};
  for(const item of await list(owner)){
   if(item.status==="conflict")continue;
   try{
    const response=await send(item.payload,item);
    if(response?.acknowledged===true||response?.accepted===true||response?.recorded===true){await remove(item.id);report.acknowledged++;continue;}
    if(response?.conflict){item.status="conflict";item.conflict=response.conflict;item.attempts++;await save(item);report.conflicts++;continue;}
    item.attempts++;await save(item);report.retried++;
   }catch(error){
    const status=error?.status;
    if(status===409){item.status="conflict";item.conflict={reason:"server_conflict",message:error.message||"The server rejected this event as conflicting."};item.attempts++;await save(item);report.conflicts++;}
    else {item.attempts++;await save(item);report.retried++;}
   }
  }
  report.remaining=(await list(owner)).length;return report;
 }
 async function resolve(owner,eventId,action){
  const items=await list(owner),item=items.find(row=>row.id===eventId);
  if(!item)throw Error("Queued event not found");
  if(action==="discard"){await remove(item.id);return {action,eventId,remaining:(await list(owner)).length};}
  if(action!=="retry")throw Error("Conflict resolution must be retry or discard");
  item.status="queued";delete item.conflict;await save(item);return {action,eventId,remaining:(await list(owner)).length};
 }
 return {enqueue,list,replay,resolve};
}

export const offlineEventQueue=createOfflineEventQueue();
