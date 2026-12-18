// Only fixed practice driver profiles are cacheable. No source, guest state,
// filesystem or compiled student program is retained by this cache.
const profiles = new Set([
  JSON.stringify(["main.c",["-std=c17","-O0","-Wl,--max-memory=67108864"]]),
  JSON.stringify(["main.cpp",["-std=c++17","-O0","-fno-exceptions","-Wl,--max-memory=67108864"]])
]);
function copy(plan) {
  return {compilerArgs:plan.compilerArgs.slice(),linkerArgs:plan.linkerArgs.slice(),
    compilerArtifact:plan.compilerArtifact,linerArtifact:plan.linerArtifact};
}
function valid(plan) {
  return plan && Array.isArray(plan.compilerArgs) && Array.isArray(plan.linkerArgs) &&
    plan.compilerArgs.length>0 && plan.linkerArgs.length>0 &&
    plan.compilerArgs.every(x=>typeof x==="string") && plan.linkerArgs.every(x=>typeof x==="string") &&
    typeof plan.compilerArtifact==="string" && typeof plan.linerArtifact==="string";
}
export function createDriverInvocationCache() {
  const plans = new Map();
  return {async get(fileName,flags,load,allow=true) {
    const key=JSON.stringify([fileName,flags]);
    const cacheable=allow && profiles.has(key);
    if(cacheable && plans.has(key))return {invocation:copy(plans.get(key)),hit:true};
    const invocation=await load();
    if(!valid(invocation))throw Error("Invalid compiler driver invocation");
    if(cacheable)plans.set(key,copy(invocation));
    return {invocation:copy(invocation),hit:false};
  }};
}
