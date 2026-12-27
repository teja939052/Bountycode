// Concurrent validation and decompression of a trusted, version-bound image.
// No bytes reach Pyodide until BOTH pinned digests and lengths match.
const digest=async bytes=>Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",bytes)),b=>b.toString(16).padStart(2,"0")).join("");
async function readExact(stream,size){
  const target=new Uint8Array(size),reader=stream.getReader();let offset=0;
  try{
    while(true){
      const {done,value}=await reader.read();
      if(done)break;
      if(offset+value.length>target.length)throw Error("Bootstrap exceeds expected length");
      target.set(value,offset);offset+=value.length;
    }
    if(offset!==target.length)throw Error("Bootstrap length mismatch");
    return target;
  }finally{await reader.cancel().catch(()=>{});reader.releaseLock();}
}
export async function loadVerifiedBootstrap(descriptor,fetchAsset=fetch){
  if(!descriptor||!Number.isSafeInteger(descriptor.gzipBytes)||descriptor.gzipBytes<=0||
      descriptor.gzipBytes>16*1024*1024||!Number.isSafeInteger(descriptor.rawBytes)||
      descriptor.rawBytes<=0||descriptor.rawBytes>32*1024*1024||
      !/^[a-f0-9]{64}$/.test(descriptor.gzipSha256)||!/^[a-f0-9]{64}$/.test(descriptor.rawSha256))
    throw Error("Invalid Python bootstrap descriptor");
  if(typeof DecompressionStream!=="function")throw Error("Bootstrap decompression unavailable");
  const response=await fetchAsset(descriptor.url);
  if(!response.ok||!response.body)throw Error("Bootstrap unavailable");
  const [encoded,decoded]=response.body.tee();
  const verified=readExact(encoded,descriptor.gzipBytes).then(async bytes=>{
    if(await digest(bytes)!==descriptor.gzipSha256)throw Error("Bootstrap transfer hash mismatch");
  });
  const raw=readExact(decoded.pipeThrough(new DecompressionStream("gzip")),descriptor.rawBytes).then(async bytes=>{
    if(await digest(bytes)!==descriptor.rawSha256)throw Error("Bootstrap image hash mismatch");
    return bytes;
  });
  const [,bytes]=await Promise.all([verified,raw]);
  return bytes;
}
