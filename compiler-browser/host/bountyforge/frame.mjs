import { allowedParents, allowedParentSuffixes, splitCc } from "./config.mjs";
import {createProgramCache,validProgram} from "./cc-program-cache.mjs";
import {terminalRuntimeTrace} from "./runtime-trace.mjs";
const protocol = "bountyforge-v1";
let active = false;
let worker;
let sparePython;
let reservePython;
let spareExpiry;
function dropSpare() {
  clearTimeout(spareExpiry);
  sparePython?.terminate();
  reservePython?.terminate();
  sparePython = undefined;
  reservePython = undefined;
}
// This interpreter receives no student program until consumed exactly once.
function primePython(reserve = false) {
  if (document.hidden) return;
  const create = () => {
    const fresh = new Worker(new URL("./worker.mjs",import.meta.url),{type:"module"});
    const failed = () => { if (fresh === sparePython || fresh === reservePython) dropSpare(); };
    fresh.onerror = fresh.onmessageerror = failed;
    fresh.onmessage = ({data}) => { if (data?.type === "prefetch-failed") failed(); };
    fresh.postMessage({type:"prefetch", language:"python"});
    return fresh;
  };
  try {
    if (!sparePython) sparePython = create();
    if (reserve && !reservePython) reservePython = create();
    clearTimeout(spareExpiry);
    spareExpiry = setTimeout(dropSpare, 60000);
  } catch { dropSpare(); }
}
addEventListener("visibilitychange", () => { if (document.hidden) { dropSpare(); dropSpareCcGuest(); } });
let ccCompiler;
let ccGuest;
let spareCcGuest;
let reserveCcGuest;
let spareCcExpiry;
function dropSpareCcGuest() {
  clearTimeout(spareCcExpiry);
  spareCcGuest?.terminate();
  reserveCcGuest?.terminate();
  spareCcGuest = undefined;
  reserveCcGuest = undefined;
}
function primeCcGuest(reserve = false) {
  if (document.hidden) return;
  const create = () => {
    const fresh = new Worker(new URL("./cc-guest.mjs", import.meta.url), {type:"module"});
    fresh.onerror = fresh.onmessageerror = () => { if (spareCcGuest === fresh || reserveCcGuest === fresh) dropSpareCcGuest(); };
    return fresh;
  };
  try {
    if (!spareCcGuest) spareCcGuest = create();
    if (reserve && !reserveCcGuest) reserveCcGuest = create();
    clearTimeout(spareCcExpiry);
    spareCcExpiry = setTimeout(dropSpareCcGuest, 60000);
  } catch { dropSpareCcGuest(); }
}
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
  let promise=guestModules.get(key);
  if(promise)return {promise,hit:true};
  promise=WebAssembly.compile(bytes).then(module=>{
    guestModules.set(key,Promise.resolve(module));
    while(guestModules.size>4)guestModules.delete(guestModules.keys().next().value);
    return module;
  }).catch(error=>{guestModules.delete(key);throw error;});
  guestModules.set(key,promise);
  return {promise,hit:false};
}
function discardCcCompiler(){ccGuest?.terminate();ccGuest=undefined;ccCompiler?.terminate();ccCompiler=undefined;ccCompilerLanguage=undefined;ccCompilerRuns=0;}
function acquireCcCompiler(language) {
  if (ccCompiler && (ccCompilerLanguage !== language || ccCompilerRuns >= CC_COMPILER_MAX_RUNS)) discardCcCompiler();
  if (!ccCompiler) {
    ccCompiler = new Worker(new URL("./worker.mjs",import.meta.url),{type:"module"});
    ccCompilerLanguage = language;
  }
  ccCompilerRuns += 1;
  return ccCompiler;
}
function disposeRuntime(){active=false;dropSpare();dropSpareCcGuest();discardCcCompiler();programs.clear();guestModules.clear();worker?.terminate();worker=undefined;}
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
    primePython(m.reserve === true);
    return;
  }
  if (!active && event.source === parent && isAllowedParent(event.origin) && m?.protocol === protocol && m.type === "prefetch" && ["c","cpp"].includes(m.language) && typeof m.id === "string") {
    const origin = event.origin;
    active=true;
    let target,settled=false,timer;
    const complete=(ok,error)=>{if(settled)return;settled=true;clearTimeout(timer);active=false;if(target){target.onmessage=null;target.onerror=target.onmessageerror=null;}if(!ok){if(splitCc)discardCcCompiler();else{worker?.terminate();worker=undefined;}}send(origin,{id:m.id,type:ok?"prefetch-ready":"prefetch-failed",language:m.language,...(error?{error}: {})});};
    try {
      if (splitCc) ccCompiler = acquireCcCompiler(m.language);
      else worker??=new Worker(new URL("./worker.mjs",import.meta.url),{type:"module"});
      target=splitCc?ccCompiler:worker;
      timer=setTimeout(()=>complete(false),240000);
      target.onmessage = ({data}) => {
        if (data?.type === "prefetch-ready" || data?.type === "prefetch-failed") {
          if (splitCc && data.type === "prefetch-ready" && m.prepareNext === true) primeCcGuest(true);
          complete(data.type==="prefetch-ready",data.error);
        }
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
  let pythonNextPrimed = false;
  if(splitCc&&(m.language==="c"||m.language==="cpp")){
    const started=performance.now();
    let profile={programCacheHit:0},guestStarted=false;
    const sendProfile=()=>send(origin,{id:m.id,type:"runtime-profile",language:m.language,phases:profile});
    const end=(message,dropCompiler=false)=>{
      if(finished)return;finished=true;clearTimeout(timer);ccGuest?.terminate();ccGuest=undefined;
      if(dropCompiler)discardCcCompiler();
      if(ccCompiler){ccCompiler.onmessage=null;ccCompiler.onerror=ccCompiler.onmessageerror=()=>discardCcCompiler();}
      active=false;sendProfile();
      if(message.result)message.result.execution_time=(performance.now()-started)/1000;
      send(origin,{id:m.id,...message});
    };
    const timeout=(execution)=>{
      const stderr=execution?"Time Limit: execution exceeded 20 seconds":"Time Limit: compiler preparation exceeded its deadline";
      end({type:"result",result:{success:false,stdout:"",stderr,exit_code:124,execution_time:(performance.now()-started)/1000,cc_guest_timeout:execution,
        ...(m.trace===true?{trace:terminalRuntimeTrace({language:m.language,stderr,exitCode:124,executionMs:performance.now()-started})}: {})}},!execution);
    };
    const runGuest=(bytes,key,trace=false)=>{
      if(finished)return;
      try{
        if(!validProgram(bytes))throw Error("Invalid compiler output");
        const moduleCache=cacheGuestModule(key,bytes);
        clearTimeout(spareCcExpiry);
        ccGuest=spareCcGuest || new Worker(new URL("./cc-guest.mjs",import.meta.url),{type:"module"});
        spareCcGuest=reserveCcGuest;
        reserveCcGuest=undefined;
        if (spareCcGuest) spareCcExpiry=setTimeout(dropSpareCcGuest,60000);
        ccGuest.onerror=ccGuest.onmessageerror=()=>end({type:"unavailable"});
        ccGuest.onmessage=({data})=>{
          if(finished)return;
          if(data?.type==="running"&&!guestStarted){guestStarted=true;if(m.prepareNext === true)primeCcGuest();clearTimeout(timer);timer=setTimeout(()=>timeout(true),20000);send(origin,{id:m.id,type:"phase",phase:"executing"});}
          else if(data?.type==="result")end(guestStarted?data:{type:"unavailable"});
        };
        if(moduleCache.hit) moduleCache.promise.then(module=>{if(!finished)ccGuest?.postMessage({module,stdin:m.stdin,language:m.language,trace});}).catch(()=>{if(!finished){const copy=bytes.slice();ccGuest?.postMessage({bytes:copy,stdin:m.stdin,language:m.language,trace},[copy.buffer]);}});
        else {const copy=bytes.slice();ccGuest.postMessage({bytes:copy,stdin:m.stdin,language:m.language,trace},[copy.buffer]);}
      }catch{end({type:"unavailable"});}
    };
    try{
      send(origin,{id:m.id,type:"phase",phase:"initializing"});
      timer=setTimeout(()=>timeout(false),240000);
      const cacheMode=m.trace===true?"trace":"normal";
      const cached=programs.get(m.language,m.code,cacheMode);
      if(cached){
        profile={programCacheHit:1,runtimePreparationMs:0};
        if (precompile) { end({type:"precompiled",language:m.language}); return; }
        runGuest(cached,guestModuleKey(m.language,m.code,cacheMode),m.trace===true);return;
      }
      ccCompiler = acquireCcCompiler(m.language);
      ccCompiler.onerror=ccCompiler.onmessageerror=()=>end({type:"unavailable"},true);
      ccCompiler.onmessage=({data})=>{
        if(finished)return;
        if(data?.type==="runtime-profile"){profile={...data.phases,programCacheHit:0};return;}
        if(data?.type==="compiled-program"){
          if(!validProgram(data.bytes)){end({type:"unavailable"},true);return;}
          programs.put(m.language,m.code,data.bytes,cacheMode);ccCompiler.onmessage=null;
          if (precompile) { end({type:"precompiled",language:m.language}); return; }
          runGuest(data.bytes,guestModuleKey(m.language,m.code,cacheMode),m.trace===true);return;
        }
        if(data?.type==="result"){if(data.result?.success)end({type:"unavailable"},true);else end(data);return;}
        if(data?.type==="unavailable"){end(data,true);return;}
        if(["runtime-progress","runtime-metrics","runtime-stage","phase"].includes(data?.type))send(origin,{id:m.id,...data});
      };
      ccCompiler.postMessage({type:"compile-only",language:m.language,code:m.code,stdin:"",trace:m.trace===true});
    }catch{end({type:"unavailable"},true);}
    return;
  }
  function finish(message, terminateWorker = false) {
    if (finished) return;
    finished = true;
    clearTimeout(timer);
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
      sparePython = reservePython;
      reservePython = undefined;
      if (sparePython) spareExpiry = setTimeout(dropSpare, 60000);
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
        // Start an empty single-use spare while the current run is executing.
        if (m.language === "python" && m.prepareNext === true && !pythonNextPrimed) {
          pythonNextPrimed = true;
          primePython();
        }
        clearTimeout(timer);
        timer = setTimeout(() => finish({type:"result", result:{success:false, stdout:"", stderr:"Time Limit: execution exceeded 20 seconds", exit_code:124, execution_time:20}}, true), 20000);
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
