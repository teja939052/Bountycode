// Measure only the existing pinned loader, before any student code runs.
// No snapshot, interpreter reuse across students, asset replacement or timing
// inference from cache status. Worker resource durations can overlap.
const assetNames={
  pyodideModule:"pyodide.mjs",
  pyodideGlue:"pyodide.asm.js",
  pyodideWasm:"pyodide.asm.wasm",
  pyodideStdlib:"python_stdlib.zip",
  pyodideLock:"pyodide-lock.json",
};
const nonnegative=n=>typeof n==="number"&&Number.isFinite(n)&&n>=0;
const elapsed=(a,b)=>Math.max(0,Math.round(b-a));
export function createPythonInitialization({indexURL,importLoader,clock=performance,resourceEntries=name=>clock.getEntriesByName?.(name,"resource")??[]}) {
  let state="absent", promise, measurements;
  const now=()=>clock.now();
  function resources(start,finish) {
    const result={};
    for(const [label,name] of Object.entries(assetNames)){
      const url=new URL(name,indexURL).href;
      try{
        // Do not infer a cache hit from zero transferSize or count earlier or
        // unrelated requests. Absence of Resource Timing is not zero latency.
        const entries=resourceEntries(url).filter(e=>e?.entryType==="resource"&&e.name===url&&
          nonnegative(e.startTime)&&e.startTime>=start&&nonnegative(e.responseEnd)&&e.responseEnd<=finish&&
          e.responseEnd>=e.startTime&&nonnegative(e.duration));
        if(entries.length===1){
          const e=entries[0];
          result[label+"ResourceMs"]=Math.round(e.duration);
          result[label+"ResourceStartMs"]=elapsed(start,e.startTime);
          result[label+"ResourceEndMs"]=elapsed(start,e.responseEnd);
        }
      }catch{ /* optional timing API must never block execution */ }
    }
    return result;
  }
  function initialize(){
    if(promise)return promise;
    state="pending";
    const start=now();
    promise=Promise.resolve().then(importLoader).then(async ({loadPyodide})=>{
      const imported=now();
      const py=await loadPyodide({indexURL});
      const finish=now();
      measurements=Object.freeze({pythonLoaderImportMs:elapsed(start,imported),pythonLoadPyodideMs:elapsed(imported,finish),
        pythonInitializationTotalMs:elapsed(start,finish),...resources(start,finish)});
      state="ready";
      return py;
    }).catch(error=>{state="failed";throw error;});
    return promise;
  }
  return {initialize,get state(){return state;},get measurements(){return measurements;}};
}
