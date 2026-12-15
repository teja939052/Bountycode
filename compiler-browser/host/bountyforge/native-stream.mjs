// Stream only individually verified chunks in manifest order. The full asset
// digest must pass before closing the stream. No module is instantiated here.
export function verifiedNativeResponse({asset,loadChunk,digest,onProgress=()=>{},onVerified=()=>{},concurrency=2,signal}) {
  const abort=new AbortController();
  const forwardAbort=()=>abort.abort();
  signal?.addEventListener("abort",forwardAbort,{once:true});
  if(signal?.aborted)abort.abort();
  const pending=new Map();
  const target=new Uint8Array(asset.size);
  let next=0,consumed=0,offset=0;
  const cleanup=()=>signal?.removeEventListener("abort",forwardAbort);
  const refill=()=>{
    while(next<asset.chunks.length&&pending.size<concurrency&&!abort.signal.aborted){
      const i=next++;
      // Observe early failures even when a preceding chunk is still downloading.
      pending.set(i,Promise.resolve().then(()=>loadChunk(asset.chunks[i],i,abort.signal))
        .then(bytes=>({bytes}),error=>({error})));
    }
  };
  const stream=new ReadableStream({
    async pull(controller){
      try {
        if(abort.signal.aborted)throw Error("Native asset stream aborted");
        refill();
        if(consumed===asset.chunks.length){
          if(offset!==asset.size||await digest(target)!==asset.sha256)throw Error("Reconstructed runtime failed integrity verification");
          cleanup();
          controller.close();
          // Best-effort cache write only after full integrity verification.
          try {void Promise.resolve(onVerified(target)).catch(()=>{});}catch{}
          return;
        }
        const item=await pending.get(consumed);
        pending.delete(consumed);
        if(item.error)throw item.error;
        if(abort.signal.aborted)throw Error("Native asset stream aborted");
        const bytes=item.bytes,entry=asset.chunks[consumed];
        if(!(bytes instanceof Uint8Array)||bytes.length!==entry.size||offset+bytes.length>target.length||
            await digest(bytes)!==entry.sha256)throw Error("Runtime chunk failed integrity verification");
        target.set(bytes,offset);
        offset+=bytes.length;consumed++;
        onProgress(offset);
        controller.enqueue(bytes);
        refill();
      } catch(error){abort.abort();cleanup();controller.error(error);}
    },
    cancel(){abort.abort();cleanup();}
  },{highWaterMark:0});
  return new Response(stream,{status:200,headers:{"Content-Type":"application/wasm"}});
}
