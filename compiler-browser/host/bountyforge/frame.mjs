import { allowedParents, allowedParentSuffixes, splitCc } from "./config.mjs";
import {createProgramCache,validProgram} from "./cc-program-cache.mjs";
import {instrumentSource,terminalRuntimeTrace} from "./runtime-trace.mjs";
const protocol = "bountyforge-v1";
let active = false;
let worker;
let sparePython;
let spareExpiry;
function dropSpare() {
  clearTimeout(spareExpiry);
  sparePython?.terminate();
  sparePython = undefined;
}
// This interpreter receives no student program until consumed exactly once.
function primePython() {
  if (document.hidden) return;
  if (sparePython) {
    clearTimeout(spareExpiry);
    spareExpiry = setTimeout(dropSpare, 60000);
    return;
  }
  try {
    const fresh = new Worker(new URL("./worker.mjs",import.meta.url),{type:"module"});
    sparePython = fresh;
    const failed = () => { if (fresh === sparePython) dropSpare(); };
    fresh.onerror = fresh.onmessageerror = failed;
    fresh.onmessage = ({data}) => { if (data?.type === "prefetch-failed") failed(); };
    spareExpiry = setTimeout(failed, 60000);
    fresh.postMessage({type:"prefetch", language:"python"});
  } catch { dropSpare(); }
}
// A native spare loads only the trusted WASI guest adapter. No student code,
// stdin, Wasm instance, or filesystem has entered it until it is consumed.
let spareNative, nativeExpiry;
function dropNativeSpare() {
  clearTimeout(nativeExpiry);
  spareNative?.terminate();
  spareNative=undefined;
}
function primeNativeGuest() {
  if (document.hidden || spareNative) return;
  try {
    const fresh=new Worker(new URL("./cc-guest.mjs",import.meta.url),{type:"module"});
    spareNative=fresh;
    const failed=()=>{if(fresh===spareNative)dropNativeSpare();};
    fresh.onerror=fresh.onmessageerror=failed;
    nativeExpiry=setTimeout(failed,60000);
  } catch { dropNativeSpare(); }
}
function takeNativeGuest() {
  if (!spareNative) return {target:new Worker(new URL("./cc-guest.mjs",import.meta.url),{type:"module"}),primed:false};
  const target=spareNative;
  clearTimeout(nativeExpiry);
  spareNative=undefined;
  return {target,primed:true};
}
addEventListener("visibilitychange", () => { if (document.hidden) {dropSpare();dropNativeSpare();} });
let ccCompiler;
let ccGuest;
let ccCompilerLanguage;
let ccCompilerRuns = 0;
// BrowserCC creates a fresh Emscripten Clang and LLD instance for every
// compilation. The immutable WASM modules and frame-level program cache are
// reusable, but the generated compiler instances are not explicitly
// destructible. Keep the fast persistent-worker path while bounding retained
// linear memory, and never carry a C driver/FS lifetime into C++ (or vice
// versa). This is a lifecycle guard, not a compiler semantic change.
const CC_COMPILER_MAX_RUNS = 16;
const programs=createProgramCache();
// Immutable guest modules can be cloned into a fresh worker. The worker still
// receives a new WASI instance, stdin and filesystem on every run.
const guestModules=new Map();
function guestModuleKey(language,source,mode="normal"){return JSON.stringify([language,mode,source]);}
function cacheGuestModule(key,bytes){
  const existing=guestModules.get(key);
  if(existing){
    guestModules.delete(key);guestModules.set(key,existing);
    return {promise:existing.promise,hit:true};
  }
  // Cache the immutable module, not an instantiated guest. Compile once,
  // and cap pending entries too. A late completion cannot repopulate an
  // evicted/disposed cache or delete a newer same-key entry.
  const entry={promise:null,bytes:bytes.byteLength};
  entry.promise=Promise.resolve().then(()=>WebAssembly.compile(bytes)).catch(error=>{
    if(guestModules.get(key)===entry)guestModules.delete(key);
    throw error;
  });
  guestModules.set(key,entry);
  let retainedBytes=[...guestModules.values()].reduce((sum,item)=>sum+item.bytes,0);
  while(guestModules.size>4||retainedBytes>8*1024*1024){
    const oldest=guestModules.keys().next().value;
    retainedBytes-=guestModules.get(oldest).bytes;guestModules.delete(oldest);
  }
  return {promise:entry.promise,hit:false};
}
function discardCcCompiler(){ccCompiler?.terminate();ccCompiler=undefined;ccCompilerLanguage=undefined;ccCompilerRuns=0;}
function acquireCcCompiler(language) {
  if (ccCompiler && (ccCompilerLanguage !== language || ccCompilerRuns >= CC_COMPILER_MAX_RUNS)) discardCcCompiler();
  if (!ccCompiler) {
    ccCompiler = new Worker(new URL("./worker.mjs",import.meta.url),{type:"module"});
    ccCompilerLanguage = language;
  }
  ccCompilerRuns += 1;
  return ccCompiler;
}
let cancelActive;
function disposeRuntime(){cancelActive?.();cancelActive=undefined;active=false;dropSpare();dropNativeSpare();ccGuest?.terminate();ccGuest=undefined;discardCcCompiler();programs.clear();guestModules.clear();worker?.terminate();worker=undefined;}
addEventListener("pagehide",()=>disposeRuntime());
function isAllowedParent(origin) {
  if (allowedParents.includes(origin)) return true;
  if (!origin.startsWith("https://")) return false;
  try {
    const host = new URL(origin).hostname.toLowerCase();
    return allowedParentSuffixes.some((suffix) => host.endsWith(suffix));
  } catch { return false; }
}
function send(origin, message) { parent.postMessage({protocol, ...message}, origin); }
addEventListener("message", (event) => {
  const m = event.data;
  if (event.source === parent && isAllowedParent(event.origin) && m?.protocol === protocol && m.type === "dispose") {
    disposeRuntime();
    send(event.origin, {id:m.id, type:"disposed"});
    return;
  }
  if (!active && event.source === parent && isAllowedParent(event.origin) && m?.protocol === protocol && m.type === "hello") {
    send(event.origin, {type:"ready",ccSplitWorkers:splitCc,pythonSingleUse:true,pythonPersistent:false,pythonPrime:true});
    return;
  }
  // One empty interpreter per visible frame. Run may consume it while it
  // loads. The worker awaits the same initialization promise in either case.
  if (!active && event.source === parent && isAllowedParent(event.origin) &&
      m?.protocol === protocol && m.type === "prime-python" &&
      typeof m.id === "string" && m.id && m.language === "python") {
    primePython();
    return;
  }
  if (!active && event.source === parent && isAllowedParent(event.origin) && m?.protocol === protocol && m.type === "prefetch" && ["c","cpp"].includes(m.language) && typeof m.id === "string") {
    const origin = event.origin;
    active=true;
    let target,settled=false,timer;
    const complete=(ok,error)=>{if(settled)return;settled=true;clearTimeout(timer);cancelActive=undefined;active=false;if(target){target.onmessage=null;target.onerror=target.onmessageerror=null;}if(!ok){if(splitCc)discardCcCompiler();else{worker?.terminate();worker=undefined;}}else if(splitCc)primeNativeGuest();send(origin,{id:m.id,type:ok?"prefetch-ready":"prefetch-failed",language:m.language,...(error?{error}: {})});};
    cancelActive=()=>{settled=true;clearTimeout(timer);};
    try {
      if (splitCc) ccCompiler = acquireCcCompiler(m.language);
      else worker??=new Worker(new URL("./worker.mjs",import.meta.url),{type:"module"});
      target=splitCc?ccCompiler:worker;
      timer=setTimeout(()=>complete(false),240000);
      target.onmessage = ({data}) => {
        if (data?.type === "prefetch-ready" || data?.type === "prefetch-failed") complete(data.type==="prefetch-ready",data.error);
        else if (["runtime-progress","runtime-stage","runtime-profile"].includes(data?.type)) send(origin, {id:m.id, ...data});
      };
      target.onerror=target.onmessageerror=()=>complete(false);
      target.postMessage({type:"prefetch", language:m.language});
    } catch { complete(false); }
    return;
  }
  const precompile = m?.type === "precompile";
  if (active || event.source !== parent || !isAllowedParent(event.origin) ||
      m?.protocol !== protocol || (!precompile && m.type !== "run") || (precompile && !splitCc) ||
      !["c","cpp","python"].includes(m.language) ||
      typeof m.id !== "string" || typeof m.code !== "string" || typeof m.stdin !== "string" ||
      m.code.length > 120000 || m.stdin.length > 50000) return;
  active = true;
  const origin = event.origin;
  let timer;
  let finished = false;
  cancelActive=()=>{finished=true;clearTimeout(timer);};
  if(splitCc&&(m.language==="c"||m.language==="cpp")){
    const started=performance.now();
    let profile={programCacheHit:0},guestStarted=false;
    const instrumented=m.trace===true&&instrumentSource(m.language,m.code).instrumented;
    const sendProfile=()=>send(origin,{id:m.id,type:"runtime-profile",language:m.language,phases:profile});
    const end=(message,dropCompiler=false)=>{
      if(finished)return;finished=true;clearTimeout(timer);cancelActive=undefined;ccGuest?.terminate();ccGuest=undefined;
      if(dropCompiler)discardCcCompiler();
      if(ccCompiler){ccCompiler.onmessage=null;ccCompiler.onerror=ccCompiler.onmessageerror=()=>discardCcCompiler();}
      active=false;sendProfile();
      if(message.result)message.result.execution_time=(performance.now()-started)/1000;
      send(origin,{id:m.id,...message});
      if(!precompile&&m.prepareNext===true&&message.result&&message.result.exit_code!==124)primeNativeGuest();
    };
    const timeout=(execution)=>{
      const stderr=execution?"Time Limit: execution exceeded 10 seconds":"Time Limit: compiler preparation exceeded its deadline";
      end({type:"result",result:{success:false,stdout:"",stderr,exit_code:124,execution_time:(performance.now()-started)/1000,cc_guest_timeout:execution,
        ...(m.trace===true?{trace:terminalRuntimeTrace({language:m.language,stderr,exitCode:124,executionMs:performance.now()-started})}: {})}},!execution);
    };
    const runGuest=(bytes,key,trace=false)=>{
      if(finished)return;
      try{
        if(!validProgram(bytes))throw Error("Invalid compiler output");
        const {target,primed}=takeNativeGuest();
        ccGuest=target;
        const moduleCache=cacheGuestModule(key,bytes);
        profile.guestModuleCacheHit=Number(moduleCache.hit);
        profile.guestPrimed=Number(primed);
        const moduleStart=performance.now();
        target.onerror=target.onmessageerror=()=>end({type:"unavailable"});
        target.onmessage=({data})=>{
          if(finished||ccGuest!==target)return;
          if(data?.type==="running"&&!guestStarted){guestStarted=true;clearTimeout(timer);timer=setTimeout(()=>timeout(true),10000);send(origin,{id:m.id,type:"phase",phase:"executing"});}
          else if(data?.type==="result")end(guestStarted?data:{type:"unavailable"});
        };
        const sendBytes=()=>{
          if(finished||ccGuest!==target)return;
          try{const copy=bytes.slice();target.postMessage({bytes:copy,stdin:m.stdin,language:m.language,trace,instrumented},[copy.buffer]);}
          catch{end({type:"unavailable"});}
        };
        // Both cache hits and misses use the one compiled module. Worker
        // creation/boot runs in parallel; only engines that cannot clone the
        // module use the existing verified-bytes path.
        moduleCache.promise.then(module=>{
          if(finished||ccGuest!==target)return;
          profile.guestModulePreparationMs=performance.now()-moduleStart;
          try{target.postMessage({module,stdin:m.stdin,language:m.language,trace,instrumented});}
          catch{sendBytes();}
        },()=>{profile.guestModulePreparationMs=performance.now()-moduleStart;sendBytes();});
      }catch{end({type:"unavailable"});}
    };
    const cacheMode=instrumented?"trace-safe-v2":"normal";
    const moduleKey=guestModuleKey(m.language,m.code,cacheMode);
    const finishPrecompile=bytes=>{
      if(finished)return;
      primeNativeGuest();
      const prepared=cacheGuestModule(moduleKey,bytes);
      profile.guestModuleCacheHit=Number(prepared.hit);
      const moduleStart=performance.now();
      // "Draft ready" includes the Wasm module, not just bytecode. Remain
      // within the existing compile deadline; don't execute student code.
      prepared.promise.then(()=>{
        if(finished)return;
        profile.guestModulePreparationMs=performance.now()-moduleStart;
        end({type:"precompiled",language:m.language});
      },()=>end({type:"unavailable"}));
    };
    try{
      send(origin,{id:m.id,type:"phase",phase:"initializing"});
      timer=setTimeout(()=>timeout(false),240000);
      const cached=programs.get(m.language,m.code,cacheMode);
      if(cached){
        profile={programCacheHit:1,runtimePreparationMs:0};
        if (precompile) { finishPrecompile(cached); return; }
        runGuest(cached,moduleKey,m.trace===true);return;
      }
      ccCompiler = acquireCcCompiler(m.language);
      ccCompiler.onerror=ccCompiler.onmessageerror=()=>end({type:"unavailable"},true);
      ccCompiler.onmessage=({data})=>{
        if(finished)return;
        if(data?.type==="runtime-profile"){profile={...data.phases,programCacheHit:0};return;}
        if(data?.type==="compiled-program"){
          if(!validProgram(data.bytes)){end({type:"unavailable"},true);return;}
          programs.put(m.language,m.code,data.bytes,cacheMode);ccCompiler.onmessage=null;
          if (precompile) { finishPrecompile(data.bytes); return; }
          runGuest(data.bytes,moduleKey,m.trace===true);return;
        }
        if(data?.type==="result"){if(data.result?.success)end({type:"unavailable"},true);else end(data);return;}
        if(data?.type==="unavailable"){end(data,true);return;}
        if(["runtime-progress","runtime-metrics","runtime-stage","phase"].includes(data?.type))send(origin,{id:m.id,...data});
      };
      ccCompiler.postMessage({type:"compile-only",language:m.language,code:m.code,stdin:"",trace:instrumented,preparePch:precompile&&!instrumented});
    }catch{end({type:"unavailable"},true);}
    return;
  }
  function finish(message, terminateWorker = false) {
    if (finished) return;
    finished = true;
    clearTimeout(timer);
    cancelActive=undefined;
    // A fresh globals mapping does not isolate imported modules, the guest
    // filesystem or Python's JS bridge. Consume each Python worker exactly
    // once; keep only an empty spare that has not seen student source.
    if (terminateWorker || m.language === "python") {
      worker?.terminate();
      worker = undefined;
    }
    active = false;
    send(origin, {id:m.id, ...message});
    if (m.language === "python" && m.prepareNext === true && message.result &&
        message.result.exit_code !== 124) primePython();
  }
  try {
    if (m.language === "python" && !worker) {
      clearTimeout(spareExpiry);
      worker = sparePython;
      sparePython = undefined;
    }
    if (!worker) worker = new Worker(new URL("./worker.mjs", import.meta.url), {type:"module"});
    send(origin, {id:m.id, type:"phase", phase:"initializing"});
    timer = setTimeout(() => finish({type:"result", result:{success:false, stdout:"", stderr:"Time Limit: browser runtime exceeded its deadline", exit_code:124, execution_time:240}}, true), 240000);
    worker.onmessage = ({data}) => {
      if (finished) return;
      if (data?.type === "result" || data?.type === "unavailable") finish(data);
      else if (data?.type === "runtime-progress") send(origin, {id:m.id, ...data});
      else if (data?.type === "runtime-metrics") send(origin, {id:m.id, ...data});
      else if (data?.type === "runtime-profile") send(origin, {id:m.id, ...data});
      else if (data?.type === "runtime-stage" && typeof data.stage==="string" && data.stage.length<=100 && Number.isFinite(data.elapsedMs)) send(origin, {id:m.id, ...data});
      else if (data?.type === "phase") send(origin, {id:m.id, type:"phase", phase:data.phase});
      else if (data?.type === "running") {
        clearTimeout(timer);
        timer = setTimeout(() => finish({type:"result", result:{success:false, stdout:"", stderr:"Time Limit: execution exceeded 10 seconds", exit_code:124, execution_time:10}}, true), 10000);
        send(origin, {id:m.id, type:"phase", phase:"executing"});
      }
    };
    worker.onerror = worker.onmessageerror = () => finish({type:"unavailable"},true);
      worker.postMessage({language:m.language, code:m.code, stdin:m.stdin, trace:m.trace === true});
  } catch { finish({type:"unavailable"},true); }
});
// Do not broadcast to every configured parent. Browsers report a
// postMessage origin error when the target is not the actual embedding page,
// and the broad broadcast also leaks a readiness signal across staging aliases.
// The parent sends hello retries, so a missing ancestor-origin hint remains
// recoverable without weakening the allowlist.
const ancestorOrigin = globalThis.location?.ancestorOrigins?.[0] || "";
if (isAllowedParent(ancestorOrigin)) send(ancestorOrigin, {type:"ready",ccSplitWorkers:splitCc,pythonSingleUse:true,pythonPersistent:false,pythonPrime:true});
