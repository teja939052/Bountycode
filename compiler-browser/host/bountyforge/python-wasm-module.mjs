// The immutable runtime owns the module; never accept a module from guest code.
const hex=bytes=>Array.from(new Uint8Array(bytes),b=>b.toString(16).padStart(2,"0")).join("");
export async function compileVerifiedPythonWasm(url,descriptor,fetchAsset=fetch){
  if(!descriptor||!Number.isSafeInteger(descriptor.size)||descriptor.size<8||descriptor.size>16*1024*1024||
      !/^[a-f0-9]{64}$/.test(descriptor.sha256))throw Error("Invalid Python Wasm descriptor");
  const response=await fetchAsset(url);
  if(!response.ok||!response.body)throw Error("Python Wasm unavailable");
  // Bound both branches before the engine sees a byte. A malicious oversized
  // response cannot drive unbounded compilation or buffering.
  let received=0;
  const bounded=response.body.pipeThrough(new TransformStream({
    transform(chunk,controller){
      received+=chunk.length;
      if(received>descriptor.size)throw Error("Python Wasm exceeds expected size");
      controller.enqueue(chunk);
    },
    flush(){if(received!==descriptor.size)throw Error("Python Wasm size mismatch");}
  }));
  const [compileBody,verifyBody]=bounded.tee();
  const compileResponse=new Response(compileBody,{headers:{"Content-Type":"application/wasm"}});
  const bytes=new Uint8Array(descriptor.size);
  const reader=verifyBody.getReader();
  const verified=(async()=>{
    let offset=0;
    try{
      while(true){
        const {done,value}=await reader.read();
        if(done)break;
        if(offset+value.length>bytes.length)throw Error("Python Wasm exceeds expected size");
        bytes.set(value,offset);offset+=value.length;
      }
      if(offset!==bytes.length||hex(await crypto.subtle.digest("SHA-256",bytes))!==descriptor.sha256)
        throw Error("Python Wasm integrity mismatch");
    }finally{await reader.cancel().catch(()=>{});reader.releaseLock();}
  })();
  const compiled=typeof WebAssembly.compileStreaming==="function"
    ? WebAssembly.compileStreaming(compileResponse)
    : compileResponse.arrayBuffer().then(b=>WebAssembly.compile(b));
  const [module]=await Promise.all([compiled,verified]);
  return module;
}
