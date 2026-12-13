// The cache contains immutable compiled code, never instances or memory.
export function createModuleResolver(entries, compile, observe=()=>{}) {
  const known=new Map(entries);
  let hits=0, misses=0;
  return async function getModule(name,bytes) {
    const module=known.get(name);
    if(module instanceof WebAssembly.Module){
      hits++;
      observe({hits,misses});
      return module;
    }
    const compiled=await compile(name,bytes);
    misses++;
    observe({hits,misses});
    return compiled;
  };
}
