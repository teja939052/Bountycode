import { allowedParents, allowedParentSuffixes, splitCc } from "./config.mjs";
import {createProgramCache,validProgram} from "./cc-program-cache.mjs";
const protocol = "bountyforge-v1";
let active = false;
let worker;
let pythonBootstrap;
let captureAttempted = false;
const canCapture = (navigator.deviceMemory ?? 4) >= 4;
function bootstrapRequest() {
  const capture = canCapture && !captureAttempted;
  captureAttempted = true;
  return {type:"prefetch",language:"python",capture,snapshot:pythonBootstrap};
}
function acceptBootstrap(data, request) {
  if (request.capture && !pythonBootstrap && data.bytes instanceof Uint8Array &&
      data.bytes.buffer instanceof ArrayBuffer && data.bytes.buffer.byteLength <= 32*1024*1024)
    pythonBootstrap = data.bytes;
}
let ccCompiler;
let ccGuest;
const programs=createProgramCache();
function discardCcCompiler(){ccGuest?.terminate();ccGuest=undefined;ccCompiler?.terminate();ccCompiler=undefined;}
function disposeRuntime(){active=false;pythonBootstrap=undefined;discardCcCompiler();programs.clear();worker?.terminate();worker=undefined;}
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
    send(event.origin, {type:"ready",ccSplitWorkers:splitCc,pythonPrewarm:true,pythonDisposable:true});
    return;
  }
  if (!active && event.source === parent && isAllowedParent(event.origin) && m?.protocol === protocol && m.type === "prefetch" && ["c","cpp","python"].includes(m.language) && typeof m.id === "string") {
    const origin = event.origin;
    active=true;
    const nativeSplit=splitCc && m.language!=="python";
    let target,settled=false,timer;
    const complete=ok=>{if(settled)return;settled=true;clearTimeout(timer);active=false;if(target){target.onmessage=null;target.onerror=target.onmessageerror=null;}if(!ok){if(nativeSplit)discardCcCompiler();else{worker?.terminate();worker=undefined;}}send(origin,{id:m.id,type:ok?"prefetch-ready":"prefetch-failed",language:m.language});};
    try {
      if (nativeSplit) ccCompiler??=new Worker(new URL("./worker.mjs",import.meta.url),{type:"module"});
      else worker??=new Worker(new URL("./worker.mjs",import.meta.url),{type:"module"});
      target=nativeSplit?ccCompiler:worker;
      const request = m.language==="python" ? bootstrapRequest() : {type:"prefetch",language:m.language};
      timer=setTimeout(()=>complete(false),240000);
      target.onmessage = ({data}) => {
        if (data?.type==="python-bootstrap") { acceptBootstrap(data,request); return; }
        if (data?.type === "prefetch-ready" || data?.type === "prefetch-failed") complete(data.type==="prefetch-ready");
        else if (["runtime-progress","runtime-stage","runtime-profile"].includes(data?.type)) send(origin, {id:m.id, ...data});
      };
      target.onerror=target.onmessageerror=()=>complete(false);
      target.postMessage(request);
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
  if(splitCc&&(m.language==="c"||m.language==="cpp")){
    const started=performance.now();
    let profile={programCacheHit:0},guestStarted=false;
    const sendProfile=()=>send(origin,{id:m.id,type:"runtime-profile",language:m.language,phases:profile});
    const end=(message,dropCompiler=false,dropGuest=false)=>{
      if(finished)return;finished=true;clearTimeout(timer);
      if (dropGuest) { ccGuest?.terminate(); ccGuest=undefined; }
      if(dropCompiler)discardCcCompiler();
      if(ccGuest){ccGuest.onmessage=null;ccGuest.onerror=ccGuest.onmessageerror=null;}
      if(ccCompiler){ccCompiler.onmessage=null;ccCompiler.onerror=ccCompiler.onmessageerror=()=>discardCcCompiler();}
      active=false;sendProfile();
      if(message.result)message.result.execution_time=(performance.now()-started)/1000;
      send(origin,{id:m.id,...message});
    };
    const timeout=(execution)=>end({type:"result",result:{success:false,stdout:"",stderr:execution?"Time Limit: execution exceeded 10 seconds":"Time Limit: compiler preparation exceeded its deadline",exit_code:124,execution_time:0,cc_guest_timeout:execution}},!execution,true);
    const runGuest=bytes=>{
      if(finished)return;
      try{
        if(!validProgram(bytes))throw Error("Invalid compiler output");
        ccGuest??=new Worker(new URL("./cc-guest.mjs",import.meta.url),{type:"module"});
        ccGuest.onerror=ccGuest.onmessageerror=()=>end({type:"unavailable"},false,true);
        ccGuest.onmessage=({data})=>{
          if(finished)return;
          if(data?.type==="running"&&!guestStarted){guestStarted=true;clearTimeout(timer);timer=setTimeout(()=>timeout(true),10000);send(origin,{id:m.id,type:"phase",phase:"executing"});}
          else if(data?.type==="result")end(guestStarted?data:{type:"unavailable"},false,!guestStarted);
        };
        const copy=bytes.slice();ccGuest.postMessage({bytes:copy,stdin:m.stdin},[copy.buffer]);
      }catch{end({type:"unavailable"});}
    };
    try{
      send(origin,{id:m.id,type:"phase",phase:"initializing"});
      timer=setTimeout(()=>timeout(false),240000);
      const cached=programs.get(m.language,m.code);
      if(cached){
        profile={programCacheHit:1,runtimePreparationMs:0};
        if (precompile) { end({type:"precompiled",language:m.language}); return; }
        runGuest(cached);return;
      }
      ccCompiler??=new Worker(new URL("./worker.mjs",import.meta.url),{type:"module"});
      ccCompiler.onerror=ccCompiler.onmessageerror=()=>end({type:"unavailable"},true);
      ccCompiler.onmessage=({data})=>{
        if(finished)return;
        if(data?.type==="runtime-profile"){profile={...data.phases,programCacheHit:0};return;}
        if(data?.type==="compiled-program"){
          if(!validProgram(data.bytes)){end({type:"unavailable"},true);return;}
          programs.put(m.language,m.code,data.bytes);ccCompiler.onmessage=null;
          if (precompile) { end({type:"precompiled",language:m.language}); return; }
          runGuest(data.bytes);return;
        }
        if(data?.type==="result"){if(data.result?.success)end({type:"unavailable"},true);else end(data);return;}
        if(data?.type==="unavailable"){end(data,true);return;}
        if(["runtime-progress","runtime-metrics","runtime-stage","phase"].includes(data?.type))send(origin,{id:m.id,...data});
      };
      ccCompiler.postMessage({type:"compile-only",language:m.language,code:m.code,stdin:""});
    }catch{end({type:"unavailable"},true);}
    return;
  }
  function finish(message, terminateWorker = false) {
    if (finished) return;
    finished = true;
    clearTimeout(timer);
    if (terminateWorker) { worker?.terminate(); worker = undefined; }
    active = false;
    send(origin, {id:m.id, ...message});
  }
  try {
    const bootstrap = !worker && m.language==="python" ? bootstrapRequest() : undefined;
    if (!worker) worker = new Worker(new URL("./worker.mjs", import.meta.url), {type:"module"});
    const run = () => worker.postMessage({language:m.language, code:m.code, stdin:m.stdin});
    let awaitingBootstrap = Boolean(bootstrap);
    send(origin, {id:m.id, type:"phase", phase:"initializing"});
    timer = setTimeout(() => finish({type:"result", result:{success:false, stdout:"", stderr:"Time Limit: browser runtime exceeded its deadline", exit_code:124, execution_time:240}}, true), 240000);
    worker.onmessage = ({data}) => {
      if (awaitingBootstrap) {
        if (data?.type==="python-bootstrap") acceptBootstrap(data,bootstrap);
        if (data?.type==="prefetch-failed") {
          pythonBootstrap=undefined;
          finish({type:"unavailable"},true);
        }
        if (data?.type==="prefetch-ready") { awaitingBootstrap=false; run(); }
        return;
      }
      if (data?.type === "result" || data?.type === "unavailable") finish(data, m.language === "python");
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
    if (bootstrap) worker.postMessage(bootstrap);
    else run();
  } catch { finish({type:"unavailable"}); }
});
// Do not broadcast to every configured parent. Browsers report a
// postMessage origin error when the target is not the actual embedding page,
// and the broad broadcast also leaks a readiness signal across staging aliases.
// The parent sends hello retries, so a missing ancestor-origin hint remains
// recoverable without weakening the allowlist.
const ancestorOrigin = globalThis.location?.ancestorOrigins?.[0] || "";
if (isAllowedParent(ancestorOrigin)) send(ancestorOrigin, {type:"ready",ccSplitWorkers:splitCc,pythonPrewarm:true,pythonDisposable:true});
