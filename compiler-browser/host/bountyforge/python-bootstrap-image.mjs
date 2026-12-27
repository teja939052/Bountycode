// This private bootstrap image is generated before any student program is run.
// Accept only exact pinned bytes; storage and guest-provided assets are not trusted.
const digest=async bytes=>Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",bytes)),b=>b.toString(16).padStart(2,"0")).join("");
export async function loadVerifiedBootstrap(descriptor,fetchAsset=fetch){
  if(!descriptor||!Number.isSafeInteger(descriptor.gzipBytes)||descriptor.gzipBytes<=0||
     descriptor.gzipBytes>16*1024*1024||!Number.isSafeInteger(descriptor.rawBytes)||
     descriptor.rawBytes<=0||descriptor.rawBytes>32*1024*1024||
     !/^[a-f0-9]{64}$/.test(descriptor.gzipSha256)||! /^[a-f0-9]{64}$/.test(descriptor.rawSha256))throw Error("Invalid Python bootstrap descriptor");
  if(typeof DecompressionStream!=="function")throw Error("Bootstrap decompression unavailable");
  const response=await fetchAsset(descriptor.url);
  if(!response.ok||!response.body)throw Error("Bootstrap unavailable");
  const compressed=new Uint8Array(descriptor.gzipBytes);
  async function readExact(stream,target){
    const reader=stream.getReader();let offset=0;
    try {
      while(true){
        const {done,value}=await reader.read();
        if(done)break;
        if(offset+value.length>target.length)throw Error("Bootstrap exceeds expected length");
        target.set(value,offset);offset+=value.length;
      }
      if(offset!==target.length)throw Error("Bootstrap length mismatch");
    }finally{await reader.cancel().catch(()=>{});reader.releaseLock();}
  }
  await readExact(response.body,compressed);
  if(await digest(compressed)!==descriptor.gzipSha256)throw Error("Bootstrap transfer hash mismatch");
  const raw=new Uint8Array(descriptor.rawBytes);
  await readExact(new Blob([compressed]).stream().pipeThrough(new DecompressionStream("gzip")),raw);
  if(await digest(raw)!==descriptor.rawSha256)throw Error("Bootstrap image hash mismatch");
  return raw;
}
