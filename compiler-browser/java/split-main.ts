import { loadRuntime } from "../shared/runtime";
import { loadWorker } from "../shared/worker-client";
import type { Event, Request } from "../shared/protocol";

const allowedParents: string[] = __BOUNTYFORGE_PARENTS__;
const allowedParentSuffixes: string[] = __BOUNTYFORGE_PARENT_SUFFIXES__;
const protocol = "bountyforge-v1";
const prepareSingleUse = false;
const cacheJdkImage = false;
const freshReactor: boolean = __BOUNTYFORGE_FRESH_REACTOR__;
const shareModules: boolean = __BOUNTYFORGE_SHARE_MODULES__;
const persistentAssetWorker: boolean = __BOUNTYFORGE_PERSISTENT_ASSETS__;
const resourceLimits: boolean = __BOUNTYFORGE_RESOURCE_LIMITS__;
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
type Spare = {worker: Worker; ready: boolean; image: boolean};
const spares: Spare[] = [];
const parallelBoot = false;
function bootLimit() {
  const memory = (navigator as Navigator & {deviceMemory?:number}).deviceMemory ?? 4;
  if (memory < 4 || document.hidden) return 0;
  return parallelBoot && memory >= 8 && navigator.hardwareConcurrency >= 8 ? 3 : 1;
}
function takeExecutor() {
  const firstReady = spares.findIndex(item=>item.ready);
  return spares.splice(Math.max(firstReady,0),1)[0];
}
function discardSpares() {
  for (const entry of spares.splice(0)) entry.worker.terminate();
}
let compilingModules: Promise<void> | undefined;
// Bind the preview cache to this exact ZIP and its decoded module image.
// Only the frame owns the clean bytes. postMessage copies them into each VM.
let moduleImage: Uint8Array<ArrayBuffer> | undefined;
let imageOwner: typeof retained;
async function prepareImage(assets: Assets) {
  if (!cacheJdkImage || !retained || imageOwner === retained ||
      ((navigator as Navigator & {deviceMemory?:number}).deviceMemory ?? 0) < 4) return;
  const archive = assets.find(([name])=>name==="jdk.zip")?.[1];
  if (!archive || !globalThis.DecompressionStream) return;
  const owner = imageOwner = retained;
  const hash = async (bytes: Uint8Array<ArrayBuffer>) =>
    Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",bytes)), b=>b.toString(16).padStart(2,"0")).join("");
  if (await hash(archive) !== "24e4e88c40d8ed42c185e425fe6291d5b65b8b50bd7f145c696fccb05c5cc8af") return;
  // Pinned lib/modules local header at 186, 30 fixed bytes + 11 name bytes.
  const reader = new Blob([archive.subarray(227,227+14450948)]).stream()
    .pipeThrough(new DecompressionStream("deflate-raw")).getReader();
  const image = new Uint8Array(48645257);
  let offset = 0;
  while (true) {
    const {done,value} = await reader.read();
    if (done) break;
    if (owner !== retained || offset+value.length>image.length) return reader.cancel();
    image.set(value,offset);
    offset += value.length;
  }
  if (offset===image.length && await hash(image)==="12e1e8c5d06d580f96873fb73e04ff1caf320c73a21df87ff8ca92113d302ddd" &&
      owner===retained) moduleImage=image;
}
// Capture only version-verified runtime bytes. Never accept executable modules
// back from an execution worker or share an instance, memory, or a WASI root.
function retainRuntimeModules(assets: Assets) {
  const owner = retained;
  compilingModules ??= Promise.all(assets.filter(([name])=>name.endsWith(".wasm"))
    .map(async ([name, bytes]) => {
      const module = await WebAssembly.compile(bytes);
      if (retained === owner) immutableModules.set(name,module);
    })).then(()=>{},()=>{ if (retained === owner) compilingModules = undefined; });
}
let nextId = 0;
let idle: ReturnType<typeof setTimeout> | undefined;
let retained: Promise<[string, Assets]> | undefined;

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
  discardSpares();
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
function scheduleExecutor(current: Promise<[string, Assets]>) {
  setTimeout(() => {
    if (current !== retained || busy) return;
    void current.then(([url, assets]) => {
      if (current === retained && !busy) prepareExecutor(url, assets);
    }, () => {});
  }, 0);
}
function prepareExecutor(url: string, assets: Assets) {
  if (!staticCompilerPath || persistentAssetWorker) return;
  // Never decompress several JDKs concurrently. Wait for the verified image
  // before filling the additional slots, and keep the first VM independent.
  const limit = moduleImage ? bootLimit() : Math.min(1,bootLimit());
  while (spares.length < limit) {
    try {
      const worker = startWorker(url);
      const spare = {worker, ready:false, image:false};
      spares.push(spare);
      const reject = () => {
        const index = spares.indexOf(spare);
        if (index < 0) return;
        spares.splice(index,1);
        worker.terminate();
      };
      worker.onerror = worker.onmessageerror = reject;
      worker.onmessage = ({data}) => {
        if (!spares.includes(spare)) return;
        if (data?.type === "executor-ready") spare.ready = true;
        if (data?.type === "error") reject();
      };
      try {
        const image = imageOwner===retained ? moduleImage : undefined;
        worker.postMessage({prepare:true,assets:image ? [...assets,["jdk.modules",image]] : assets,
          modules:[...immutableModules]});
        spare.image = Boolean(image);
      }
      catch { worker.postMessage({prepare:true,assets}); }
    } catch { discardExecutionWorker(); return; }
  }
}
function post(worker: Worker, request: Request, assets?: Assets) {
  // Do not transfer the retained original. Each worker receives its own buffers,
  // and the execution worker cannot mutate the compiler's assets or filesystem.
  const copies = assets?.map(([name, bytes]) => [name, bytes.slice()] as [string, Uint8Array<ArrayBuffer>]);
  const transfers=copies?.map(([,bytes])=>bytes.buffer) ?? [];
  if(assets && (freshReactor || shareModules) && immutableModules.size){
    try {worker.postMessage({request,assets:copies,modules:[...immutableModules]},transfers);return;}catch{
      // Never rely on the state of transfer buffers after a cloning exception.
      const retry=assets?.map(([name,bytes])=>[name,bytes.slice()] as [string,Uint8Array<ArrayBuffer>]);
      worker.postMessage({request,assets:retry},retry?.map(([,bytes])=>bytes.buffer)??[]);
      return;
    }
  }
  worker.postMessage({request, assets:copies}, transfers);
}
if (parallelBoot) document.addEventListener("visibilitychange", () => {
  if (document.hidden) discardSpares();
});
addEventListener("pagehide", () => { discardCompiler(); discardExecutionWorker(); retained=undefined;moduleImage=undefined;imageOwner=undefined; compilingModules=undefined; immutableModules.clear(); clearClassCache(); });
addEventListener("message", async (event: MessageEvent) => {
  const m=event.data;
  if (event.source!==parent || !isAllowed(event.origin) || m?.protocol!==protocol) return;
  const origin=event.origin;
  if (m.type==="hello" && !busy) { send(origin,{type:"ready",javaSplitWorkers:true,javaFreshReactor:freshReactor,javaSharedModules:shareModules,javaResourceLimits:resourceLimits,javaStaticCompiler:staticCompilerPath!==null,javaDraftCompile:staticCompilerPath!==null&&!freshReactor}); return; }
  const prefetch=m.type==="prefetch";
  const precompile=m.type==="precompile";
  if (precompile && (!staticCompilerPath || freshReactor)) return;
  if (m.language!=="java" || typeof m.id!=="string" || (!prefetch && ((m.type!=="run"&&!precompile) || typeof m.code!=="string" || typeof m.stdin!=="string" || m.code.length>120000 || m.stdin.length>50000))) return;
  if(busy) { send(origin,{type:prefetch?"prefetch-failed":"unavailable",id:m.id}); return; }
  busy=true;
  clearTimeout(idle);
  let execution: Worker | undefined;
  let finished=false;
  let timer: ReturnType<typeof setTimeout>;
  let stdout="", stderr="";
  let phase="loading";
  const started=performance.now();
  let phaseAt=started;
  const prepEnd=started+240000;
  const profile: Record<string,number>={};
  function phaseChange(next: string, publicPhase?: string) {
    const now=performance.now();
    profile[phase+"Ms"]=(profile[phase+"Ms"]||0)+Math.round(now-phaseAt);
    phaseAt=now; phase=next;
    if(publicPhase) { send(origin,{type:"phase",id:m.id,phase:publicPhase}); send(origin,{type:"runtime-profile",id:m.id,language:"java",phases:{...profile}}); }
  }
  function finish(type: "result"|"unavailable", exit=1, diagnostic?: string, keep=false) {
    if(finished)return;
    finished=true;
    clearTimeout(timer);
    if (!persistentAssetWorker || type !== "result" || exit !== 0) {
      execution?.terminate();
      if (execution === executionWorker) executionWorker = undefined;
    } else if (execution) {
      // Remove closures for the completed request before retaining the worker.
      execution.onmessage = null;
      execution.onerror = () => { if (execution === executionWorker) discardExecutionWorker(); };
      execution.onmessageerror = () => { if (execution === executionWorker) discardExecutionWorker(); };
    }
    if(shareModules) profile.immutableModuleCount=immutableModules.size;
    if(!keep) discardCompiler();
    if(compiler) {
      const retainedCompiler=compiler;
      compiler.onmessage=null;
      compiler.onerror=compiler.onmessageerror=()=>{if(compiler===retainedCompiler)discardCompiler();};
    }
    phaseChange("finished");
    busy=false;
    idle=setTimeout(()=>{discardCompiler();discardExecutionWorker();retained=undefined;moduleImage=undefined;imageOwner=undefined;compilingModules=undefined;immutableModules.clear();clearClassCache();},60000);
    if (type !== "result" || exit !== 0) discardExecutionWorker();
    if (prepareSingleUse && type === "result" && exit === 0 && retained && staticCompilerPath && !persistentAssetWorker) {
      scheduleExecutor(retained);
    }
    send(origin,{type:"runtime-profile",id:m.id,language:"java",phases:profile});
    if(prefetch) send(origin,{type:type==="result"&&exit===0?"prefetch-ready":"prefetch-failed",id:m.id});
    else if(precompile && type==="result" && exit===0) send(origin,{type:"precompiled",id:m.id,language:"java"});
    else send(origin,{type,id:m.id,result:{success:type==="result"&&exit===0&&!diagnostic,stdout,stderr,exit_code:exit,compile_error:diagnostic,execution_time:(performance.now()-started)/1000,class_cache_hit:profile.classCacheHit,class_cache_bytes:profile.classCacheBytes}});
  }
  function deadline(ms: number, preparation=true) {
    clearTimeout(timer);
    timer=setTimeout(()=>{
      stderr=(stderr+"\nTime Limit: Java "+phase+" deadline exceeded.").slice(0,65536);
      finish("result",124);
    },Math.max(0,preparation?Math.min(ms,prepEnd-performance.now()):ms));
  }
  function append(stream: "stdout"|"stderr", text: string) {
    if(stdout.length+stderr.length+text.length>65536) { const message="\nOutput limit exceeded"; stdout=stdout.slice(0,65536-message.length); stderr=stderr.slice(0,65536-stdout.length-message.length)+message;finish("result",1,undefined,true);return; }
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
            if(typeof raw.name==="string"&&/^[A-Za-z0-9_-]{1,45}$/.test(raw.name)){profile["staticStage_"+raw.name]=Math.round(performance.now()-started);}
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
        if((shareModules || prepareSingleUse) && Number.isSafeInteger(raw.hits) && raw.hits>=0 && raw.hits<=32 &&
           Number.isSafeInteger(raw.misses) && raw.misses>=0 && raw.misses<=32){
          const prefix=worker===compiler?"compiler":"execution";
          profile[prefix+"ModuleHits"]=raw.hits;
          profile[prefix+"ModuleMisses"]=raw.misses;
        }
        return;
      }
      if(raw.type==="worker-stage"){
        const prefix=worker===compiler?"compiler":"execution";
        if(typeof raw.stage==="string"&&/^[A-Za-z0-9_-]{1,45}$/.test(raw.stage)){profile[prefix+"Stage_"+raw.stage]=Math.round(performance.now()-started);send(origin,{type:"runtime-profile",id:m.id,language:"java",phases:{...profile}});}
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
    if(prefetch && reused && compilerRuns<20){profile.compilerReused=1;finish("result",0,undefined,true);return;}
    if(!retained) retained=Promise.all([loadWorker(),loadRuntime(21,({loaded,total})=>{if(!finished)send(origin,{type:"runtime-progress",id:m.id,loaded,total});},"java")]).catch(e=>{retained=undefined;moduleImage=undefined;imageOwner=undefined;throw e;});
    const assetOwner=retained;
    const assetsReady=assetOwner.then(([url,assets])=>{
      if(finished || retained!==assetOwner) return undefined;
      profile.assetsMs=Math.round(performance.now()-started);
      if (prepareSingleUse && staticCompilerPath) {
        retainRuntimeModules(assets);
        if (imageOwner !== assetOwner) void prepareImage(assets).then(()=>{
          if (parallelBoot && assetOwner===retained && moduleImage && !finished) prepareExecutor(url,assets);
        }).catch(()=>{}); // Standard verified ZIP loader remains available.
        if (cacheJdkImage || precompile) prepareExecutor(url,assets);
      }
      profile.immutableModuleCount=immutableModules.size;
      return [url,assets] as [string,Assets];
    },e=>{
      if(!finished){stderr=String(e).slice(0,65536);finish("unavailable");}
      return undefined;
    });
    // Static javac does not use the JVM archive. On sufficiently capable
    // devices load and compile it in parallel with verified execution assets.
    // Low-memory and legacy configurations preserve sequential loading.
    const overlap=Boolean(staticCompilerPath && !freshReactor &&
      ((navigator as Navigator & {deviceMemory?:number}).deviceMemory ?? 0)>=4 &&
      navigator.hardwareConcurrency>=4);
    const sequentialAssets=overlap?undefined:await assetsReady;
    if(finished || (!overlap&&!sequentialAssets))return;
    if(freshReactor&&prefetch){finish("result",0);return;}
    const cacheKey = prefetch ? "" : await classCacheKey(m.code);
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
    const runExecution = async (classFiles: ClassFiles) => {
      const loaded=await assetsReady;
      if(finished || !loaded)return;
      const [url,assets]=loaded;
      if (compiler) compiler.onmessage=null;
      if (freshReactor) discardCompiler();
      phaseChange("executionLoading","initializing"); deadline(240000);
      profile.readyBeforeClaim = spares.filter(s=>s.ready).length;
      const prepared = takeExecutor();
      profile.executorPrepared = prepared?.ready ? 1 : 0;
      profile.executionJdkImageHit = prepared?.image ? 1 : 0;
      const hadExecutionWorker = Boolean(executionWorker || prepared);
      execution = prepared?.worker ?? (persistentAssetWorker ? (executionWorker ??= startWorker(url)) : startWorker(url));
      const runId=++nextId;
      let running=false;
      wire(execution,runId,r=>{
        if(r.type==="phase"&&r.phase==="running"&&!running){running=true;phaseChange("running","running");deadline(10000,false);}
        else if(r.type==="output")append(r.stream,r.text);
        else if(r.type==="error"){if(!r.reported)append("stderr",r.message);if(!finished)finish(r.fatal||!running?"unavailable":"result",1,undefined,true);}
        else if(r.type==="done"){if(!running||r.fatal)finish("unavailable");else finish("result",r.exitCode??0,undefined,true);}
      });
      post(execution,{id:runId,action:"run",language:"java",javaVersion:21,className:"Main",source:"",stdin:m.stdin,classBytes:cloneClassFiles(classFiles)},hadExecutionWorker ? undefined : assets);
      if (prepareSingleUse && !parallelBoot && navigator.hardwareConcurrency >= 4 && ((navigator as Navigator & {deviceMemory?:number}).deviceMemory ?? 0) >= 4)
        prepareExecutor(url, assets);
    };
    const afterCompile=async (files:ClassFiles)=>{
      try {
        if(prefetch || precompile) {
          if(await assetsReady && !finished)finish("result",0,undefined,true);
        } else await runExecution(files);
      } catch(e) { if(!finished){stderr=String(e).slice(0,65536);finish("unavailable");} }
    };
    if (cached) {
      profile.compilerReused=0;
      await afterCompile(cached.files);
      return;
    }
    if(compilerRuns>=20)discardCompiler();
    const fresh=!compiler;
    profile.compilerReused=fresh?0:1;
    compiler??=startWorker(staticCompilerPath?new URL(staticCompilerPath,location.href).href:sequentialAssets![0]);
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
        void afterCompile(compiled);
        compiled=undefined;
      }
    });
    const source=prefetch?"public class Main { public static void main(String[] args) {} }":m.code;
    if(staticCompilerPath)compiler.postMessage({id:String(compileId),source,backend:"js",reuse:true});
    else post(compiler,{id:compileId,action:"compile",language:"java",javaVersion:21,className:"Main",source,stdin:"",emitClassFiles:true},fresh?sequentialAssets![1]:undefined);
  } catch(e) { if(!finished){stderr=String(e).slice(0,65536);finish("unavailable");} }
});
