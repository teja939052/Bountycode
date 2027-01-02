import { loadRuntime } from "../shared/runtime";
import { loadWorker } from "../shared/worker-client";
import { compileCachedModule } from "../shared/bountyforge-wasm-cache";
import { createEarlyModulePreparation } from "../shared/early-modules.mjs";
import type { Event, Request } from "../shared/protocol";
import { instrumentedRuntimeTrace, instrumentSource, terminalRuntimeTrace } from "./runtime-trace.mjs";

const allowedParents: string[] = __BOUNTYFORGE_PARENTS__;
const allowedParentSuffixes: string[] = __BOUNTYFORGE_PARENT_SUFFIXES__;
const protocol = "bountyforge-v1";
const freshReactor: boolean = __BOUNTYFORGE_FRESH_REACTOR__;
const shareModules: boolean = __BOUNTYFORGE_SHARE_MODULES__;
const persistentAssetWorker: boolean = __BOUNTYFORGE_PERSISTENT_ASSETS__;
const resourceLimits: boolean = __BOUNTYFORGE_RESOURCE_LIMITS__;
const primeVm: boolean = __BOUNTYFORGE_PRIME_VM__;
const earlyModules: boolean = __BOUNTYFORGE_EARLY_MODULES__;
const executionDiagnostic: boolean = __BOUNTYFORGE_EXECUTION_DIAGNOSTIC__;
const stringCoderIntrinsics: boolean = __BOUNTYFORGE_STRING_CODER_INTRINSICS__;
const staticCompilerPath: string | null = __BOUNTYFORGE_STATIC_COMPILER__;
const immutableModules = new Map<string, WebAssembly.Module>();
const JAVA_RUNTIME_CACHE_VERSION = "ristretto-bbdaa31-config-b-java21:"+ (staticCompilerPath??"legacy");
const MAX_CLASS_CACHE_ENTRIES = 8;
const MAX_CLASS_CACHE_BYTES = 2 * 1024 * 1024;
type ClassFiles = number[][];
type ClassCacheEntry = { files: ClassFiles; bytes: number; lastUsed: number };
const classCache = new Map<string, ClassCacheEntry>();
type Assets = Awaited<ReturnType<typeof loadRuntime>>;
let busy = false;
let compiler: Worker | undefined;
let compilerRuns = 0;
let executionWorker: Worker | undefined;
// An unused execution worker may load trusted worker code while the editor
// is open. It never has student source, class files, or stdin. The opt-in
// prime-VM build additionally boots the trusted empty Java VM.
let spareExecution: Worker | undefined;
let spareUrl: string | undefined;
let spareVmReady=false;
let spareVmPrepareMs=0;
let spareModuleHits=0;
let spareModuleMisses=0;
let spareVmStarted=0;
// Waiting for an already-started empty VM can save a complete restart,
// but a failed optimization must not hold up a real Run indefinitely.
const MAX_PRIME_WAIT_MS=5000;
const MAX_PRIME_AGE_MS=15000;
let spareExpiry: ReturnType<typeof setTimeout> | undefined;
let cancelActive: (() => void) | undefined;
let activeDraft: {id:string;origin:string;cancel:()=>void} | undefined;
let nextId = 0;
let idle: ReturnType<typeof setTimeout> | undefined;
let retained: Promise<[string, Assets]> | undefined;
let earlyPreparation: ReturnType<typeof createEarlyModulePreparation> | undefined;

function isAllowed(origin: string) {
  if (allowedParents.includes(origin)) return true;
  try { return origin.startsWith("https://") && allowedParentSuffixes.some(s => new URL(origin).hostname.toLowerCase().endsWith(s)); }
  catch { return false; }
}
function discardCompiler() {
  compiler?.terminate();
  compiler = undefined;
  compilerRuns = 0;
}
function discardExecutionWorker() {
  executionWorker?.terminate();
  executionWorker = undefined;
}
function clearClassCache() { classCache.clear(); }
function cloneClassFiles(files: ClassFiles): ClassFiles { return files.map(file => file.slice()); }
function classFileBytes(files: ClassFiles) { return files.reduce((total, file) => total + file.length, 0); }
async function classCacheKey(source: string) {
  const input = new TextEncoder().encode(`${JAVA_RUNTIME_CACHE_VERSION}\u0000Main\u000021\u0000${source}`);
  const digest = await crypto.subtle.digest("SHA-256", input);
  return [...new Uint8Array(digest)].map(byte => byte.toString(16).padStart(2, "0")).join("");
}
function rememberClassFiles(key: string, files: ClassFiles) {
  const bytes = classFileBytes(files);
  if (!bytes || bytes > MAX_CLASS_CACHE_BYTES) return;
  classCache.delete(key);
  classCache.set(key, {files: cloneClassFiles(files), bytes, lastUsed: performance.now()});
  while (classCache.size > MAX_CLASS_CACHE_ENTRIES || [...classCache.values()].reduce((n, item) => n + item.bytes, 0) > MAX_CLASS_CACHE_BYTES) {
    const oldest = [...classCache.entries()].sort((a, b) => a[1].lastUsed - b[1].lastUsed)[0];
    if (!oldest) break;
    classCache.delete(oldest[0]);
  }
}
function send(origin: string, message: object) { parent.postMessage({protocol, ...message}, origin); }
function startWorker(url: string) { return new Worker(url, {type:"module"}); }
function desktopCapacity() {
  const device=navigator as Navigator & {deviceMemory?:number};
  return !document.hidden && (device.deviceMemory??0)>=8 && (device.hardwareConcurrency??0)>=4;
}
function dropSpareExecution() {
  clearTimeout(spareExpiry);
  spareExecution?.terminate();
  spareExecution=undefined;
  spareUrl=undefined;
  spareVmReady=false;spareVmPrepareMs=0;spareVmStarted=0;spareModuleHits=0;spareModuleMisses=0;
}
function primeExecution(url:string,assets:Assets) {
  if(persistentAssetWorker || document.hidden || spareExecution)return;
  // Preparing a full VM costs considerably more memory than a blank worker.
  // In this experiment, require positive evidence of desktop-class capacity.
  if(primeVm&&!desktopCapacity())return;
  try {
    const spare=startWorker(url);
    spareExecution=spare;spareUrl=url;spareVmStarted=performance.now();
    const failed=()=>{if(spareExecution===spare)dropSpareExecution();};
    spare.onerror=spare.onmessageerror=failed;
    spareExpiry=setTimeout(failed,60000);
    if(primeVm){
      spare.onmessage=({data})=>{
        if(spareExecution!==spare)return;
        if(data?.type==="prepare-ready" && Number.isFinite(data.elapsedMs) && data.elapsedMs>=0){
          spareVmReady=true;spareVmPrepareMs=data.elapsedMs;
          spareModuleHits=validModuleCount(data.moduleHits);
          spareModuleMisses=validModuleCount(data.moduleMisses);
        }else if(data?.type==="prepare-failed")failed();
      };
      // Only immutable runtime assets are sent. The worker generates the
      // internal preparation action itself; no source, classes or stdin.
      postWithAssets(spare,{prepareExecution:true},assets);
    }
  }catch{dropSpareExecution();}
}
function takeExecution(url:string) {
  // Transfer ownership even if the trusted empty-VM bootstrap is in flight.
  // Do not deliver student bytes until a ready acknowledgement is received.
  if(spareExecution&&spareUrl===url) {
    const worker=spareExecution;
    const vmPrepared=spareVmReady,vmPrepareMs=spareVmPrepareMs,moduleHits=spareModuleHits,moduleMisses=spareModuleMisses;
    const vmPending=primeVm&&!vmPrepared,vmStarted=spareVmStarted;
    clearTimeout(spareExpiry);spareExecution=undefined;spareUrl=undefined;
    spareVmReady=false;spareVmPrepareMs=0;spareVmStarted=0;spareModuleHits=0;spareModuleMisses=0;
    return {worker,primed:true,vmPrepared,vmPrepareMs,vmPending,vmStarted,moduleHits,moduleMisses};
  }
  dropSpareExecution();
  return {worker:startWorker(url),primed:false,vmPrepared:false,vmPrepareMs:0,vmPending:false,vmStarted:0,moduleHits:0,moduleMisses:0};
}
function validModuleCount(value:unknown):number {
  return typeof value==="number"&&Number.isSafeInteger(value)&&value>=0&&value<=32?value:0;
}
function postWithAssets(worker: Worker, payload: object, assets?: Assets) {
  // Do not transfer the retained original. Each worker receives its own buffers,
  // and the execution worker cannot mutate the compiler's assets or filesystem.
  const copies = assets?.map(([name, bytes]) => [name, bytes.slice()] as [string, Uint8Array<ArrayBuffer>]);
  const transfers=copies?.map(([,bytes])=>bytes.buffer) ?? [];
  if(assets && (freshReactor || shareModules || earlyModules) && immutableModules.size){
    try {worker.postMessage({...payload,assets:copies,modules:[...immutableModules]},transfers);return;}catch{
      // Never rely on the state of transfer buffers after a cloning exception.
      const retry=assets?.map(([name,bytes])=>[name,bytes.slice()] as [string,Uint8Array<ArrayBuffer>]);
      worker.postMessage({...payload,assets:retry},retry?.map(([,bytes])=>bytes.buffer)??[]);
      return;
    }
  }
  worker.postMessage({...payload, assets:copies}, transfers);
}
function post(worker: Worker, request: Request, assets?: Assets) {
  postWithAssets(worker,{request},assets);
}
function disposeRuntime() {
  cancelActive?.();cancelActive=undefined;activeDraft=undefined;busy=false;
  clearTimeout(idle);dropSpareExecution();discardCompiler();discardExecutionWorker();
  retained=undefined;earlyPreparation=undefined;immutableModules.clear();clearClassCache();
}
addEventListener("pagehide",disposeRuntime);
addEventListener("visibilitychange",()=>{if(document.hidden)dropSpareExecution();});
// Bounded projection of trusted guest method counts. This is never a learner
// execution trace, operation count, timing/qualification result or grading input.
function guestMethodRecord(raw: any) {
  if(raw.diagnosticOnly!==true||raw.qualification!==false||raw.scope!=="guest-main"||typeof raw.executionCompleted!=="boolean")return null;
  const base={diagnosticOnly:true,qualification:false,scope:"guest-main",executionCompleted:raw.executionCompleted};
  if(raw.profileError===true)return {...base,profileError:true};
  const count=(v:unknown):v is number=>typeof v==="number"&&Number.isSafeInteger(v)&&v>=0;
  if(raw.recordCap!==8192||!count(raw.recordedMethods)||raw.recordedMethods>8192||
     raw.possiblyTruncated!==(raw.recordedMethods===8192)||
     !count(raw.interpreterEntries)||!count(raw.intrinsicEntries)||!count(raw.compiledEntries)||!count(raw.entrypointEntries)||
     !Array.isArray(raw.top)||raw.top.length>Math.min(24,raw.recordedMethods))return null;
  const total=raw.interpreterEntries+raw.intrinsicEntries+raw.compiledEntries;
  if(!count(total)||raw.entrypointEntries>total)return null;
  const text=(v:unknown,max:number):v is string=>typeof v==="string"&&v.length>0&&v.length<=2*max;
  let prior=Infinity, i=0, n=0, c=0;
  const top=[];
  for(const row of raw.top){
    if(!row||!text(row.class,160)||!text(row.name,96)||!text(row.descriptor,160)||
       !count(row.interpreterEntries)||!count(row.intrinsicEntries)||!count(row.compiledEntries))return null;
    const entries=row.interpreterEntries+row.intrinsicEntries+row.compiledEntries;
    if(!count(entries)||entries===0||entries>prior)return null;
    prior=entries;i+=row.interpreterEntries;n+=row.intrinsicEntries;c+=row.compiledEntries;
    top.push({class:row.class,name:row.name,descriptor:row.descriptor,interpreterEntries:row.interpreterEntries,intrinsicEntries:row.intrinsicEntries,compiledEntries:row.compiledEntries});
  }
  if(i>raw.interpreterEntries||n>raw.intrinsicEntries||c>raw.compiledEntries||
     (total>0&&top.length===0))return null;
  return {...base,recordCap:8192,recordedMethods:raw.recordedMethods,possiblyTruncated:raw.possiblyTruncated,
    interpreterEntries:raw.interpreterEntries,intrinsicEntries:raw.intrinsicEntries,compiledEntries:raw.compiledEntries,
    entrypointEntries:raw.entrypointEntries,top};
}
const capabilities={type:"ready",javaExecutionDiagnostic:executionDiagnostic,javaStringCoderIntrinsics:stringCoderIntrinsics,javaSplitWorkers:true,javaDraftPrecompile:true,javaFreshReactor:freshReactor,javaSharedModules:shareModules,javaResourceLimits:resourceLimits,javaPrimeVm:primeVm,javaEarlyModules:earlyModules,javaStaticCompiler:staticCompilerPath!==null};
addEventListener("message", async (event: MessageEvent) => {
  const m=event.data;
  if (event.source!==parent || !isAllowed(event.origin) || m?.protocol!==protocol) return;
  const origin=event.origin;
  if(m.type==="dispose"){disposeRuntime();return;}
  if(m.type==="cancel-precompile"){
    const draft=activeDraft;
    if(draft&&typeof m.id==="string"&&draft.id===m.id&&draft.origin===origin&&m.language==="java")draft.cancel();
    return;
  }
  if (m.type==="hello" && !busy) { send(origin,capabilities); return; }
  const prefetch=m.type==="prefetch";
  const precompile=m.type==="precompile";
  if (m.language!=="java" || typeof m.id!=="string" || (!prefetch && ((!precompile&&m.type!=="run") || typeof m.code!=="string" || typeof m.stdin!=="string" || m.code.length>120000 || m.stdin.length>50000))) return;
  if(busy) { send(origin,{type:prefetch?"prefetch-failed":"unavailable",id:m.id}); return; }
  busy=true;
  clearTimeout(idle);
  let execution: Worker | undefined;
  let finished=false;
  let timer: ReturnType<typeof setTimeout>;
  let pendingPrimeTimer:ReturnType<typeof setTimeout>|undefined;
  let executionUrl:string|undefined;
  let executionAssets:Assets|undefined;
  cancelActive=()=>{finished=true;clearTimeout(timer);clearTimeout(pendingPrimeTimer);execution?.terminate();};
  let stdout="", stderr="", outputTruncated=false;
  const traceSource=!prefetch&&!precompile&&m.trace===true?instrumentSource("java",m.code):null;
  const actualSource=prefetch?"public class Main { public static void main(String[] args) {} }":traceSource?.source??m.code;
  let phase="loading";
  const started=performance.now();
  let phaseAt=started;
  const prepEnd=started+240000;
  const profile: Record<string,number>={};
  let executionProfileSent=false;
  function phaseChange(next: string, publicPhase?: string) {
    const now=performance.now();
    profile[phase+"Ms"]=(profile[phase+"Ms"]||0)+Math.round(now-phaseAt);
    phaseAt=now; phase=next;
    if(publicPhase) { send(origin,{type:"phase",id:m.id,phase:publicPhase}); send(origin,{type:"runtime-profile",id:m.id,language:"java",phases:{...profile}}); }
  }
  function finish(type: "result"|"unavailable", exit=1, diagnostic?: string, keep=false, cancelled=false) {
    if(finished)return;
    finished=true;
    cancelActive=undefined;activeDraft=undefined;
    clearTimeout(timer);clearTimeout(pendingPrimeTimer);
    if (!persistentAssetWorker || type !== "result" || exit !== 0) {
      execution?.terminate();
      if (execution === executionWorker) executionWorker = undefined;
    } else if (execution) {
      // Remove closures for the completed request before retaining the worker.
      execution.onmessage = null;
      execution.onerror = () => { if (execution === executionWorker) discardExecutionWorker(); };
      execution.onmessageerror = () => { if (execution === executionWorker) discardExecutionWorker(); };
    }
    if(shareModules||earlyModules) profile.immutableModuleCount=immutableModules.size;
    if(!keep) discardCompiler();
    if(compiler) {
      const retainedCompiler=compiler;
      compiler.onmessage=null;
      compiler.onerror=compiler.onmessageerror=()=>{if(compiler===retainedCompiler)discardCompiler();};
    }
    phaseChange("finished");
    busy=false;
    idle=setTimeout(disposeRuntime,60000);
    send(origin,{type:"runtime-profile",id:m.id,language:"java",phases:profile});
    if(prefetch) send(origin,{type:type==="result"&&exit===0?"prefetch-ready":"prefetch-failed",id:m.id});
    else if(precompile&&cancelled)send(origin,{type:"precompile-cancelled",id:m.id});
    else if(precompile&&type==="result"&&exit===0&&!diagnostic)send(origin,{type:"precompiled",id:m.id,language:"java"});
    else {
      const executionMs=performance.now()-started;
      const observedTrace=!precompile&&m.trace===true&&!diagnostic
        ? instrumentedRuntimeTrace({language:"java",stdout,stderr,exitCode:exit,executionMs,instrumented:traceSource?.instrumented===true,truncated:outputTruncated})
        : null;
      if (observedTrace) stderr=observedTrace.stderr;
      send(origin,{type,id:m.id,result:{success:type==="result"&&exit===0&&!diagnostic,stdout,stderr,exit_code:exit,...(outputTruncated?{output_truncated:true}:{}),compile_error:diagnostic,execution_time:executionMs/1000,class_cache_hit:profile.classCacheHit,class_cache_bytes:profile.classCacheBytes,
        ...(!precompile&&m.trace===true&&!diagnostic?{trace:observedTrace?.trace || terminalRuntimeTrace({language:"java",stdout,stderr,exitCode:exit,executionMs})}: {})}});
    }
    if(type==="result"&&exit===0&&m.prepareNext===true&&executionUrl&&executionAssets)primeExecution(executionUrl,executionAssets);
  }
  // An edit may terminate only its compile worker. Keep verified immutable
  // assets and exact-source cache entries, and never begin a guest.
  if(precompile)activeDraft={id:m.id,origin,cancel:()=>finish("unavailable",1,undefined,false,true)};
  function deadline(ms: number, preparation=true) {
    clearTimeout(timer);
    timer=setTimeout(()=>{
      stderr=(stderr+"\nTime Limit: Java "+phase+" deadline exceeded.").slice(0,65536);
      finish("result",124);
    },Math.max(0,preparation?Math.min(ms,prepEnd-performance.now()):ms));
  }
  function append(stream: "stdout"|"stderr", text: string) {
    if(stdout.length+stderr.length+text.length>65536) { outputTruncated=true; const message="\nOutput limit exceeded"; stdout=stdout.slice(0,65536-message.length); stderr=stderr.slice(0,65536-stdout.length-message.length)+message;finish("result",1,undefined,true);return; }
    if(stream==="stdout")stdout+=text;else stderr+=text;
  }
  function wire(worker: Worker, id: number, handle: (e: Event)=>void) {
    const failWorker=(event: ErrorEvent|MessageEvent)=>{if(!finished){stderr=(stderr+"\nJava worker failed during "+phase+("message" in event?": "+String(event.message):"")).slice(0,65536);finish("unavailable");}};
    worker.onerror=failWorker;
    worker.onmessageerror=failWorker;
    worker.onmessage=({data:raw}:MessageEvent)=>{
      const staticEvent=worker===compiler&&staticCompilerPath!==null;
      if(finished||raw?.id!==(staticEvent?String(id):id))return;
      if(staticEvent){
        try {
          if(raw.type==="phase"){
            if(raw.name==="csp-violation"){finish("unavailable");return;}
            if(typeof raw.name==="string"&&raw.name.length<=80){profile["staticStage_"+raw.name]=Math.round(performance.now()-started);}
            if(raw.name==="compile")handle({id,type:"phase",phase:"compiling"} as Event);
            return;
          }
          if(raw.type==="compile-error"){
            const diagnostic=Array.isArray(raw.diagnostics)?raw.diagnostics.slice(0,100).map((d:{severity?:unknown;line?:unknown;message?:unknown})=>String(d.severity)+": "+String(d.line)+": "+String(d.message).slice(0,2000)).join("\n").slice(0,60000):"";
            handle({id,type:"error",message:diagnostic||"Compilation failed",fatal:false,reported:false} as Event);return;
          }
          if(raw.type==="unavailable"){handle({id,type:"error",message:String(raw.message??"Static compiler unavailable").slice(0,16000),fatal:true,reported:false} as Event);return;}
          if(raw.type!=="class-files"||!Array.isArray(raw.files)||raw.files.length<1||raw.files.length>256)throw Error("Invalid static compiler response");
          const names=new Set<string>();let bytes=0;const classes:ClassFiles=[];
          for(const f of raw.files){
            if(typeof f?.name!=="string"||!/^([A-Za-z_$][\w$]*\/)*[A-Za-z_$][\w$]*\.class$/.test(f.name)||names.has(f.name)||!(f.bytes instanceof Uint8Array))throw Error("Invalid static compiler class");
            names.add(f.name);bytes+=f.bytes.length;if(bytes>262144)throw Error("Class output bound exceeded");
            classes.push(Array.from(f.bytes));
          }
          if(!names.has("Main.class"))throw Error("Main.class missing");
          if(typeof raw.elapsedMs==="number"&&Number.isFinite(raw.elapsedMs)&&raw.elapsedMs>=0)profile.staticCompileMs=raw.elapsedMs;
          profile.staticSessionReused=raw.sessionReused===true?1:0;
          handle({id,type:"class-files",classes} as Event);
          if(!finished)handle({id,type:"done",exitCode:0} as Event);
        }catch{finish("unavailable");}
        return;
      }
      if(raw.type==="wasm-module"){
        if((freshReactor||shareModules)&&worker===compiler&&typeof raw.name==="string"&&raw.name.endsWith(".wasm")&&raw.module instanceof WebAssembly.Module&&immutableModules.size<32)immutableModules.set(raw.name,raw.module);
        return;
      }
      if(raw.type==="module-handoff-profile"){
        if((shareModules||earlyModules) && Number.isSafeInteger(raw.hits) && raw.hits>=0 && raw.hits<=32 &&
           Number.isSafeInteger(raw.misses) && raw.misses>=0 && raw.misses<=32){
          const prefix=worker===compiler?"compiler":"execution";
          profile[prefix+"ModuleHits"]=raw.hits;
          profile[prefix+"ModuleMisses"]=raw.misses;
        }
        return;
      }
      if(raw.type==="worker-stage"){
        const prefix=worker===compiler?"compiler":"execution";
        if(typeof raw.stage==="string"){profile[prefix+"Stage_"+raw.stage]=Math.round(performance.now()-started);send(origin,{type:"runtime-profile",id:m.id,language:"java",phases:{...profile}});}
        return;
      }
      if(raw.type==="execution-method-profile"){
        if(executionDiagnostic&&worker===execution&&phase==="running"&&!executionProfileSent){
          const record=guestMethodRecord(raw);
          if(record&&JSON.stringify(record).length<=65536){
            executionProfileSent=true;
            send(origin,{type:"runtime-execution-profile",id:m.id,record});
          }
        }
        return;
      }
      if(raw.type==="compiler-method-profile"){
        // Only the trusted compile-only worker can emit this record. The
        // execution worker's output must never be treated as compiler evidence.
        if(worker===compiler && raw.diagnosticOnly===true && raw.qualification===false){
          const {id: _id, type: _type, ...record}=raw;
          if(JSON.stringify(record).length<=65536) send(origin,{type:"runtime-compiler-profile",id:m.id,record});
        }
        return;
      }
      const e=raw as Event;
      if(e.type==="guest-profile") {
        const prefix=worker===compiler?"compilerGuest":"executionGuest";
        for(const [key,value] of Object.entries(e.profile)) if(typeof value==="number"&&Number.isFinite(value)) profile[prefix+key[0].toUpperCase()+key.slice(1)]=value;
        send(origin,{type:"runtime-profile",id:m.id,language:"java",phases:{...profile}});
        return;
      }
      try {handle(e);}catch {finish("unavailable");}
    };
  }
  try {
    send(origin,{type:"phase",id:m.id,phase:"initializing"});
    deadline(240000);
    if(freshReactor)discardCompiler();
    const reused=Boolean(compiler);
    if(!retained) {
      const preparation=earlyModules&&desktopCapacity()?createEarlyModulePreparation(compileCachedModule):undefined;
      earlyPreparation=preparation;
      const loading=Promise.all([loadWorker(),loadRuntime(21,({loaded,total})=>{if(!finished)send(origin,{type:"runtime-progress",id:m.id,loaded,total});},"java",
        (name,bytes,sha256)=>preparation?.add(name,bytes,sha256))]);
      retained=loading;
      void loading.catch(()=>{if(retained===loading){retained=undefined;earlyPreparation=undefined;}});

    }
    // The certified compile-only AOT worker has its own pinned compiler/SDK
    // and never needs Ristretto's guest assets. Start its compilation while
    // the guest runtime is downloading, verifying and preparing. The legacy
    // interpreted javac still requires the original assets-first path.
    const runtimeLoading=retained;
    const runtimeReady=(async()=>{
      const [url,assets]=await runtimeLoading;
      if(finished)return;
      profile.assetsVerifiedMs=Math.round(performance.now()-started);
      if(earlyPreparation){
        const prepared=await earlyPreparation.finish();
        if(finished)return;
        profile.earlyModuleCount=prepared.entries.length;
        profile.earlyModulesBeforeAssets=prepared.readyBeforeWait;
        profile.earlyModuleFailed=prepared.failed;
        profile.earlyModuleWaitMs=Math.round(prepared.waitMs);
        profile.earlyModulePrepareMs=Math.round(prepared.elapsedMs);
        for(const [name,module] of prepared.entries)immutableModules.set(name,module);
        earlyPreparation=undefined;
      }
      executionUrl=url;executionAssets=assets;
      profile.immutableModuleCount=immutableModules.size;
      profile.assetsMs=Math.round(performance.now()-started);
      if(primeVm&&(prefetch||precompile||staticCompilerPath!==null)&&m.prepareNext===true){
        const previousSpare=spareExecution;
        primeExecution(url,assets);
        if(staticCompilerPath&&!prefetch&&!precompile&&!previousSpare&&spareExecution)profile.guestVmOverlap=1;
      }
    })().catch(error=>{
      if(!finished){stderr=String(error).slice(0,65536);finish("unavailable");}
    });
    const whenRuntimeReady=(action:(url:string,assets:Assets)=>void)=>{
      if(finished)return;
      if(executionUrl&&executionAssets){action(executionUrl,executionAssets);return;}
      phaseChange("runtimeAwait","initializing");deadline(240000);
      void runtimeReady.then(()=>{
        if(!finished&&executionUrl&&executionAssets)action(executionUrl,executionAssets);
      }).catch(()=>{if(!finished)finish("unavailable");});
    };
    if(!staticCompilerPath){
      await runtimeReady;
      if(finished||!executionUrl||!executionAssets)return;
    }
    const finishPreparation=()=>whenRuntimeReady(()=>finish("result",0,undefined,true));
    if(prefetch && reused && compilerRuns<20){profile.compilerReused=1;finishPreparation();return;}
    if(freshReactor&&prefetch){finish("result",0);return;}
    const cacheKey = prefetch ? "" : await classCacheKey(actualSource);
    if(finished)return;
    const cached = cacheKey ? classCache.get(cacheKey) : undefined;
    if (cached) {
      cached.lastUsed = performance.now();
      profile.classCacheHit = 1;
      profile.classCacheBytes = cached.bytes;
    } else if (!prefetch) profile.classCacheHit = 0;
    const compileId=++nextId;
    let compiled: number[][] | undefined;
    let compiling=false;
    const runExecution = (classFiles: ClassFiles) => {
      if (compiler) compiler.onmessage=null;
      if (freshReactor) discardCompiler();
      whenRuntimeReady((url,assets)=>{
        phaseChange("executionLoading","initializing"); deadline(240000);
        const launch=(worker:Worker,guestHasAssets:boolean,primed:boolean,vmPrepared:boolean,vmPrepareMs=0,moduleHits=0,moduleMisses=0)=>{
          if(finished)return;
          // The caller may only fall back BEFORE this point. Once the actual
          // program is sent, never retry it automatically in another worker.
          execution=worker;
          if(!persistentAssetWorker)profile.guestPrimed=Number(primed);
          if(primeVm){
            profile.guestVmPrepared=Number(vmPrepared);
            if(vmPrepared){
              profile.guestVmPrepareMs=Math.round(vmPrepareMs);
              if(earlyModules){profile.guestVmModuleHits=moduleHits;profile.guestVmModuleMisses=moduleMisses;}
            }
          }
          const runId=++nextId;
          let running=false;
          wire(worker,runId,r=>{
            if(r.type==="phase"&&r.phase==="running"&&!running){running=true;phaseChange("running","running");deadline(10000,false);}
            else if(r.type==="output")append(r.stream,r.text);
            else if(r.type==="error"){if(!r.reported)append("stderr",r.message);if(!finished)finish(r.fatal||!running?"unavailable":"result",1,undefined,true);}
            else if(r.type==="done"){if(!running||r.fatal)finish("unavailable");else finish("result",r.exitCode??0,undefined,true);}
          });
          try{
            post(worker,{id:runId,action:"run",language:"java",javaVersion:21,className:"Main",source:"",stdin:m.stdin,classBytes:cloneClassFiles(classFiles)},guestHasAssets ? undefined : assets);
          }catch{finish("unavailable");}
        };
        if(persistentAssetWorker){
          const hadExecutionWorker=Boolean(executionWorker);
          const worker=executionWorker??=startWorker(url);
          launch(worker,hadExecutionWorker,false,false);
          return;
        }
        const prepared=takeExecution(url);
        execution=prepared.worker;
        if(!prepared.vmPending){
          launch(prepared.worker,prepared.vmPrepared,prepared.primed,prepared.vmPrepared,prepared.vmPrepareMs,prepared.moduleHits,prepared.moduleMisses);
          return;
        }
        // Adopt the existing bootstrap without ever queueing source, classes or
        // stdin in an unready worker. Failure/timeout can safely select a cold
        // worker because no student program has been delivered.
        const pendingWorker=prepared.worker;
        let settled=false;
        const waitStarted=performance.now();
        profile.guestVmPending=1;
        const settle=()=>{
          if(finished||settled||execution!==pendingWorker)return false;
          settled=true;
          clearTimeout(pendingPrimeTimer);
          profile.guestVmWaitMs=Math.max(0,Math.round(performance.now()-waitStarted));
          return true;
        };
        const fallback=()=>{
          if(!settle())return;
          profile.guestVmFallback=1;
          pendingWorker.terminate();
          try{launch(startWorker(url),false,false,false);}catch{finish("unavailable");}
        };
        pendingWorker.onerror=pendingWorker.onmessageerror=fallback;
        pendingWorker.onmessage=({data})=>{
          if(data?.type==="prepare-failed"){fallback();return;}
          if(data?.type==="prepare-ready"&&Number.isFinite(data.elapsedMs)&&data.elapsedMs>=0&&settle()){
            launch(pendingWorker,true,true,true,data.elapsedMs,validModuleCount(data.moduleHits),validModuleCount(data.moduleMisses));
          }
        };
        const wait=Math.min(MAX_PRIME_WAIT_MS,Math.max(0,MAX_PRIME_AGE_MS-(performance.now()-prepared.vmStarted)));
        if(wait===0)fallback();else pendingPrimeTimer=setTimeout(fallback,wait);
      });
    };
    if (cached) {
      profile.compilerReused=0;
      if(precompile){finishPreparation();return;}
      runExecution(cached.files);return;
    }
    if(primeVm&&!staticCompilerPath&&!prefetch&&!precompile&&m.prepareNext===true&&executionUrl&&executionAssets){
      const previousSpare=spareExecution;
      primeExecution(executionUrl,executionAssets);
      if(!previousSpare&&spareExecution)profile.guestVmOverlap=1;
    }
    if(compilerRuns>=20)discardCompiler();
    const fresh=!compiler;
    profile.compilerReused=fresh?0:1;
    if(staticCompilerPath)profile.staticCompileBeforeRuntime=Number(!executionAssets);
    const compilerUrl=staticCompilerPath?new URL(staticCompilerPath,location.href).href:executionUrl;
    if(!compilerUrl){finish("unavailable");return;}
    compiler??=startWorker(compilerUrl);
    phaseChange("compilerLoading","initializing");
    wire(compiler,compileId,e=>{
      if(e.type==="phase"&&e.phase==="compiling"&&!compiling) {
        compiling=true;phaseChange("compiling","compiling");deadline(120000);
      } else if(e.type==="output") {
        // Compiler stdout is not student program stdout.
        append("stderr",e.text);
      } else if(e.type==="class-files") {
        const files=e.classes;
        if(!Array.isArray(files)||!files.length||files.length>256||files.some(b=>!Array.isArray(b)||b.length<10||b[0]!==202||b[1]!==254||b[2]!==186||b[3]!==190||b[4]!==0||b[5]!==0||b[6]!==0||b[7]!==65||b.some(x=>!Number.isInteger(x)||x<0||x>255))||files.reduce((n,b)=>n+b.length,0)>262144) {
          finish("unavailable");return;
        }
        compiled=files;
      } else if(e.type==="error") {
        if(!e.reported)append("stderr",e.message);
        const diagnosticFailure=!e.fatal&&compiling;
        if(!finished)finish(e.fatal||!compiling?"unavailable":"result",1,diagnosticFailure?stderr||"Compilation failed":undefined,diagnosticFailure&&staticCompilerPath!==null);
      } else if(e.type==="done") {
        if(e.fatal||e.exitCode!==undefined&&e.exitCode!==0||!compiled){finish("unavailable");return;}
        compilerRuns++;
        if (cacheKey) rememberClassFiles(cacheKey, compiled);
        if(prefetch||precompile){finishPreparation();return;}
        runExecution(compiled);
        compiled=undefined;
      }
    });
    const source=actualSource;
    if(staticCompilerPath)compiler.postMessage({id:String(compileId),source,backend:"js",reuse:true});
    else post(compiler,{id:compileId,action:"compile",language:"java",javaVersion:21,className:"Main",source,stdin:"",emitClassFiles:true},fresh?executionAssets:undefined);
  } catch(e) { if(!finished){stderr=String(e).slice(0,65536);finish("unavailable");} }
});
for(const origin of allowedParents)send(origin,capabilities);
