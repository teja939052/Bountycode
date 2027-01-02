// Only immutable, content-addressed WebAssembly.Module objects are retained.
const DB = "bountyforge-java-wasm-v1";
const BUDGET = 800;
const EARLY_READ_BUDGET = 200;
function open(budget:number): Promise<IDBDatabase | null> {
  return new Promise(resolve=>{
    let settled=false;
    const finish=(db: IDBDatabase|null=null)=>{
      if(settled){db?.close();return;}
      settled=true;clearTimeout(timer);resolve(db);
    };
    const timer=setTimeout(()=>finish(),budget);
    try {
      if(typeof indexedDB==="undefined"){finish();return;}
      const req=indexedDB.open(DB,1);
      req.onupgradeneeded=()=>{if(!req.result.objectStoreNames.contains("modules"))req.result.createObjectStore("modules");};
      req.onsuccess=()=>finish(req.result);
      req.onerror=req.onblocked=()=>finish();
    }catch{finish();}
  });
}
async function transaction(mode: IDBTransactionMode, op: (store: IDBObjectStore)=>IDBRequest, budget=BUDGET): Promise<unknown> {
  // Open + transaction have one deadline, rather than stacking two
  // independent waits before a verified-byte compile can begin.
  const end=performance.now()+budget;
  const db=await open(budget);
  if(!db)return null;
  const remaining=Math.max(0,end-performance.now());
  if(remaining===0){db.close();return null;}
  return new Promise(resolve=>{
    let settled=false, tx: IDBTransaction|undefined, value: unknown=null;
    const finish=(result: unknown=null)=>{
      if(settled)return;
      settled=true;clearTimeout(timer);db.close();resolve(result);
    };
    const timer=setTimeout(()=>{try{tx?.abort();}catch{}finish();},remaining);
    try {
      tx=db.transaction("modules",mode);
      const req=op(tx.objectStore("modules"));
      req.onsuccess=()=>{value=req.result;};
      tx.oncomplete=()=>finish(value);
      tx.onerror=tx.onabort=()=>finish();
    }catch{finish();}
  });
}
export async function compileCachedModule(name: string, bytes: Uint8Array<ArrayBuffer>, verifiedSha256?: string): Promise<WebAssembly.Module> {
  let key: string|undefined;
  try {
    // Only the trusted asset loader supplies an already-verified digest.
    // Workers without that callback still compute the digest from the bytes.
    const hex=verifiedSha256 && /^[a-f0-9]{64}$/.test(verifiedSha256)
      ? verifiedSha256
      : Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",bytes)),b=>b.toString(16).padStart(2,"0")).join("");
    key=name+":"+hex;
    const cached=await transaction("readonly",store=>store.get(key!),verifiedSha256?EARLY_READ_BUDGET:BUDGET);
    if(cached instanceof WebAssembly.Module)return cached;
  }catch{/* Storage is an optimization, not a dependency. */}
  const module=await WebAssembly.compile(bytes);
  if(key)void transaction("readwrite",store=>store.put(module,key!)).catch(()=>{});
  return module;
}
