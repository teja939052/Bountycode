// The catalog is embedded in a verified immutable runtime, never user supplied.
export async function loadStarterArtifact(catalog,language,source,base,fetchAsset=fetch){
  const entry=catalog.find(e=>e.language===language&&e.source===source);
  if(!entry)return null;
  const extension=language==="java"?"json":"wasm";
  if(!["c","cpp","java"].includes(language)||!/^[a-f0-9]{64}$/.test(entry.sha256)||
    entry.file!==entry.sha256+"."+extension||!Number.isSafeInteger(entry.size)||
    entry.size<8||entry.size>(language==="java"?1048576:8388608))return null;
  const abort=new AbortController();
  const timeout=setTimeout(()=>abort.abort(),1000);
  try{
    const response=await fetchAsset(new URL(entry.file,base),{signal:abort.signal});
    if(!response.ok||!response.body)return null;
    const reader=response.body.getReader();
    const bytes=new Uint8Array(entry.size);
    let offset=0;
    try{
      while(true){
        const {value,done}=await reader.read();
        if(done)break;
        if(offset+value.length>bytes.length){await reader.cancel();return null;}
        bytes.set(value,offset);offset+=value.length;
      }
    }finally{reader.releaseLock();}
    if(offset!==bytes.length)return null;
    const digest=new Uint8Array(await crypto.subtle.digest("SHA-256",bytes));
    const hash=Array.from(digest,b=>b.toString(16).padStart(2,"0")).join("");
    return hash===entry.sha256?bytes:null;
  }catch{return null;}finally{clearTimeout(timeout);}
}
export function decodeStarterClasses(bytes){
  try{
    const files=JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(bytes));
    if(!Array.isArray(files)||!files.length||files.length>256||
      files.some(b=>!Array.isArray(b)||b.length<10||
        ![202,254,186,190,0,0,0,65].every((x,i)=>b[i]===x)||
        b.some(x=>!Number.isInteger(x)||x<0||x>255))||
      files.reduce((n,b)=>n+b.length,0)>262144)return null;
    return files;
  }catch{return null;}
}
