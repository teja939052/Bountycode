// This runs only on trusted runtime-manifest assets after their size and SHA-256
// have been verified. No student source, instance, memory or guest snapshot.
export function createEarlyModulePreparation(compile, now=()=>performance.now()) {
  const pending=new Map();
  const started=now();
  let sealed=false,ready=0,failed=0;
  return {
    add(name,bytes,sha256) {
      if(sealed || typeof name!=="string" || !name.endsWith(".wasm") ||
         !/^[a-f0-9]{64}$/.test(sha256) || pending.has(name) || pending.size>=32) return;
      // Async WebAssembly compilation can overlap the remaining verified asset
      // downloads. Errors only disable sharing for that individual module.
      const task=Promise.resolve().then(()=>compile(name,bytes,sha256)).then(module=>{
        if(!(module instanceof WebAssembly.Module))throw Error("Expected compiled WebAssembly module");
        ready++;return [name,module];
      }).catch(()=>{failed++;return null;});
      pending.set(name,task);
    },
    async finish() {
      sealed=true;
      const readyBeforeWait=ready;
      const waitStarted=now();
      const entries=(await Promise.all(pending.values())).filter(Boolean);
      return {entries,readyBeforeWait,failed,waitMs:Math.max(0,now()-waitStarted),elapsedMs:Math.max(0,now()-started)};
    }
  };
}
