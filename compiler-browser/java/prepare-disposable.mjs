// Adapter for the certified Vite output only. Do not guess symbol names after
// an upstream build changes. The student JVM still receives exactly one run.
import assert from "node:assert/strict";
import {createHash} from "node:crypto";

function replaceOnce(source, anchor, replacement) {
  assert.equal(source.split(anchor).length, 2, "Java bridge anchor changed: " + anchor);
  return source.replace(anchor, () => replacement);
}

export function prepareDisposable(bridge, runner) {
  const hash = value => createHash("sha256").update(value).digest("hex");
  assert.equal(hash(bridge),"a939679e576bf78ef8a0d2b39c34db802e26f5ef50f6584564849056351fe5cd");
  assert.equal(hash(runner),"82a0209462b92b10bf19aa7d9513aa6975346c0c74a24404a9817a6586b6d875");
  // bf creates an empty WASI engine. Only execute(request) loads student
  // classes. A request may arrive while engine creation is still in progress.
  runner = replaceOnce(runner,"let Sf,Cf;", "let Sf,Cf,bfPreparing;");
  runner = replaceOnce(runner,"if(Cf!==void 0){",`
    if (e.action === "prepare-empty") {
      if (!bfPreparing && !Sf && Cf === undefined) {
        bfPreparing = Promise.resolve().then(() => bf(t, event => xf.postMessage(event)));
        bfPreparing.catch(() => xf.postMessage({type:"prepare-failed"}));
      }
      return;
    }
    if(Cf!==void 0){`);
  runner = replaceOnce(runner, "Cf=e.id;try{if(!Sf)", "Cf=e.id;try{if(bfPreparing)Sf=await bfPreparing;if(!Sf)");
  bridge = replaceOnce(bridge,"function O(e){",`
    let bfSpare, bfExpiry;
    function bfDrop(){
      clearTimeout(bfExpiry);
      bfSpare?.terminate();
      bfSpare=undefined;
    }
    function bfPrime(url,assets){
      if (bfSpare || document.hidden || navigator.deviceMemory <= 4 || navigator.hardwareConcurrency <= 2) return;
      try {
        const fresh = bfSpare = O(url);
        const fail = () => { if (bfSpare === fresh) bfDrop(); };
        fresh.onerror = fresh.onmessageerror = fail;
        fresh.onmessage = ({data}) => { if (data?.type === "prepare-failed") fail(); };
        bfExpiry = setTimeout(fail, 45000);
        k(fresh,{id:0,action:"prepare-empty"},assets);
      } catch { bfDrop(); }
    }
    addEventListener("pagehide",bfDrop);
    addEventListener("visibilitychange",()=>{if(document.hidden)bfDrop();});
    function O(e){`);
  bridge = replaceOnce(bridge,"f=O(n);let t=++_",`
    L.preparedExecutionWorker = bfSpare ? 1 : 0,
    f=bfSpare ?? O(n);
    clearTimeout(bfExpiry);
    bfSpare=undefined;
    let t=++_`);
  bridge = replaceOnce(bridge,"classBytes:C(e)},i)", "classBytes:C(e)},L.preparedExecutionWorker?undefined:i)");
  bridge = replaceOnce(bridge,"function z(e,t=1,n,i=!1){if(!w){",`
    function z(e,t=1,n,i=!1){if(!w){
      if (e === "result" && t === 0 && !n && r.prepareNext && y) {
        void y.then(([url,assets])=>{ if(!m) bfPrime(url,assets); }).catch(()=>{});
      }`);
  return {bridge,runner};
}
