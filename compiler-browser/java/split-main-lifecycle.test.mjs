import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {stripTypeScriptTypes} from "node:module";
import {webcrypto} from "node:crypto";
import vm from "node:vm";
import test from "node:test";
import {createEarlyModulePreparation} from "./early-modules.mjs";

// Exercise the actual bridge with deterministic workers and timers. This
// validates protocol/lifecycle, not the packaged JVM's execution speed.
const code=stripTypeScriptTypes(readFileSync(new URL("./split-main.ts",import.meta.url),"utf8"))
  .replace(/^import .*;\r?\n/gm,"");
const origin="https://student.example";
const source="public class Main { public static void main(String[] args) { System.out.println(42); } }";
const changed=source.replace("42","43");
const classBytes=[202,254,186,190,0,0,0,65,0,1];
function setup({hidden=false,staticCompiler=null,primeVm=false,earlyModules=false,executionDiagnostic=false,rejectModuleClone=false,compileCachedModule=(_name,bytes)=>WebAssembly.compile(bytes),deviceMemory=8,hardwareConcurrency=8,loadRuntime}={}) {
  const events=[],workers=[],messages=[],timers=new Map();
  let timerId=0,clock=0,loads=0;
  const parent={postMessage(message,target){messages.push({message,target});}};
  class Worker {
    constructor(url) {this.url=url;this.requests=[];workers.push(this);}
    postMessage(data){if(rejectModuleClone&&data.modules)throw Error("clone failed");this.requests.push(data);}
    terminate(){this.terminated=true;}
    emit(data){this.onmessage?.({data});}
    last(){return this.requests.at(-1)?.request??this.requests.at(-1);}
  }
  const document={hidden};
  const context={
    __BOUNTYFORGE_PARENTS__:[origin],__BOUNTYFORGE_PARENT_SUFFIXES__:[],
    __BOUNTYFORGE_FRESH_REACTOR__:false,__BOUNTYFORGE_SHARE_MODULES__:false,
    __BOUNTYFORGE_PERSISTENT_ASSETS__:false,__BOUNTYFORGE_RESOURCE_LIMITS__:false,
    __BOUNTYFORGE_STATIC_COMPILER__:staticCompiler,__BOUNTYFORGE_PRIME_VM__:primeVm,__BOUNTYFORGE_EARLY_MODULES__:earlyModules,__BOUNTYFORGE_EXECUTION_DIAGNOSTIC__:executionDiagnostic,__BOUNTYFORGE_STRING_CODER_INTRINSICS__:false,
    navigator:{deviceMemory,hardwareConcurrency},
    Worker,parent,document,location:{href:"https://runtime.example/ristretto/bountyforge/"},
    URL,TextEncoder,Uint8Array,crypto:webcrypto,WebAssembly,
    addEventListener(name,fn){events.push([name,fn]);},
    setTimeout(fn,ms){const id=++timerId;timers.set(id,{fn,ms});return id;},
    clearTimeout(id){timers.delete(id);},
    performance:{now:()=>++clock},
    loadWorker:async()=>"/trusted-worker.js",
    loadRuntime:async(_v,_p,_t,onVerifiedAsset)=>{loads++;return loadRuntime?loadRuntime(onVerifiedAsset):[];},
    createEarlyModulePreparation,compileCachedModule,
    instrumentSource:(_language,s)=>({source:s+"\n// instrumented",instrumented:true}),
    instrumentedRuntimeTrace:()=>null,terminalRuntimeTrace:()=>({events:[]}),
  };
  vm.runInNewContext(code,context);
  const dispatch=(data,sender=origin,owner=parent)=>events.find(([n])=>n==="message")[1]({data:{protocol:"bountyforge-v1",language:"java",...data},origin:sender,source:owner});
  const received=(id,type)=>messages.filter(({message})=>message.id===id&&message.type===type).map(({message})=>message);
  const request=(type,id,code=source,extra={})=>dispatch({type,id,code,stdin:"",prepareNext:true,...extra});
  const compile=(worker,bytes=classBytes)=>{
    const id=worker.last().id;
    worker.emit({id,type:"phase",phase:"compiling"});
    worker.emit({id,type:"class-files",classes:[[...bytes]]});
    worker.emit({id,type:"done",exitCode:0});
  };
  const run=(worker,text)=>{
    const id=worker.last().id;
    worker.emit({id,type:"phase",phase:"running"});
    worker.emit({id,type:"output",stream:"stdout",text});
    worker.emit({id,type:"done",exitCode:0});
  };
  const event=name=>events.find(([n])=>n===name)[1]();
  return {dispatch,request,received,compile,run,workers,messages,timers,document,event,loads:()=>loads};
}

test("Java warmup and idle draft never execute; exact cached classes go to fresh prewarmed guests with changed stdin",async()=>{
  const h=setup();
  assert.equal(h.messages[0].message.javaDraftPrecompile,true);
  await h.request("prefetch","warm");
  const compiler=h.workers[0];
  assert.equal(compiler.last().action,"compile");
  assert.notEqual(compiler.last().source,source);
  h.compile(compiler);
  assert.equal(h.received("warm","prefetch-ready").length,1);
  assert.equal(h.workers.length,2);
  const spare=h.workers[1];
  assert.equal(spare.requests.length,0);
  await h.request("precompile","draft",source,{trace:true,stdin:"not sent"});
  assert.equal(compiler.last().action,"compile");
  assert.equal(compiler.last().source,source);
  assert.equal(compiler.last().stdin,"");
  h.compile(compiler);
  assert.equal(h.received("draft","precompiled").length,1);
  assert.equal(spare.requests.length,0);
  const compiledCount=compiler.requests.length;
  await h.request("precompile","same-draft");
  assert.equal(h.received("same-draft","precompiled").length,1);
  assert.equal(compiler.requests.length,compiledCount);
  await h.request("run","first",source,{stdin:"41"});
  assert.equal(spare.last().action,"run");
  assert.equal(spare.last().stdin,"41");
  assert.deepEqual([...spare.last().classBytes[0]],classBytes);
  spare.last().classBytes[0][0]=0; // guest cannot mutate the retained cache
  h.run(spare,"42");
  assert.equal(spare.terminated,true);
  assert.equal(h.received("first","result")[0].result.stdout,"42");
  const profile=h.received("first","runtime-profile").at(-1).phases;
  assert.equal(profile.classCacheHit,1);
  assert.equal(profile.guestPrimed,1);
  await h.request("run","repeat",source,{stdin:"99"});
  const second=h.workers[2];
  assert.notEqual(second,spare);
  assert.equal(second.last().stdin,"99");
  assert.deepEqual([...second.last().classBytes[0]],classBytes);
  h.run(second,"100");
  assert.equal(second.terminated,true);
  assert.equal(compiler.requests.length,compiledCount);
  assert.equal(h.loads(),1);
});

test("obsolete Java draft cancellation preserves verified assets and rejects foreign/stale replies",async()=>{
  const h=setup();
  await h.dispatch({type:"cancel-precompile"});
  await h.dispatch({type:"cancel-precompile",id:"not-active"});
  assert.equal(h.workers.length,0);
  await h.request("precompile","obsolete");
  const old=h.workers[0], id=old.last().id, stale=old.onmessage;
  await h.dispatch({type:"cancel-precompile",id:"obsolete"},"https://foreign.example");
  await h.dispatch({type:"cancel-precompile",id:"wrong"});
  await h.dispatch({type:"cancel-precompile"});
  await h.dispatch({type:"cancel-precompile",id:"obsolete",language:"python"});
  assert.equal(old.terminated,undefined);
  await h.dispatch({type:"cancel-precompile",id:"obsolete"});
  assert.equal(old.terminated,true);
  assert.equal(h.received("obsolete","precompile-cancelled").length,1);
  await h.dispatch({type:"cancel-precompile"});
  await h.dispatch({type:"cancel-precompile",id:"obsolete"});
  assert.equal(h.received("obsolete","precompile-cancelled").length,1);
  stale({data:{id,type:"class-files",classes:[[...classBytes]]}});
  stale({data:{id,type:"done",exitCode:0}});
  assert.equal(h.received("obsolete","precompiled").length,0);
  await h.request("precompile","new",changed);
  const fresh=h.workers[1];
  assert.equal(fresh.last().source,changed);
  h.compile(fresh);
  assert.equal(h.received("new","precompiled").length,1);
  assert.equal(h.loads(),1);
  await h.request("run","old-source",source);
  assert.equal(fresh.last().action,"compile");
  assert.equal(fresh.last().source,source);
});

test("hidden/disposed spare and running timeout cannot retain student state",async()=>{
  const h=setup({hidden:true});
  await h.request("precompile","draft");
  h.compile(h.workers[0]);
  assert.equal(h.workers.length,1);
  h.document.hidden=false;
  await h.request("precompile","cached");
  const spare=h.workers[1];
  assert.equal(spare.requests.length,0);
  h.document.hidden=true;h.event("visibilitychange");
  assert.equal(spare.terminated,true);
  h.document.hidden=false;
  await h.request("run","loop");
  const guest=h.workers[2];
  const id=guest.last().id;
  guest.emit({id,type:"phase",phase:"running"});
  const deadline=[...h.timers.values()].find(t=>t.ms===10000);
  assert.ok(deadline); deadline.fn();
  assert.equal(guest.terminated,true);
  assert.equal(h.received("loop","result")[0].result.exit_code,124);
  await h.request("precompile","next",changed);
  const next=h.workers.at(-1);
  h.compile(next);
  const unused=h.workers.at(-1);
  assert.equal(unused.requests.length,0);
  await h.dispatch({type:"dispose",id:"dispose"});
  assert.equal(unused.terminated,true);
});

test("disposed loading cannot revive a worker or replace the current immutable assets",async()=>{
  let rejectOld;
  let calls=0;
  const old=new Promise((_resolve,reject)=>{rejectOld=reject;});
  const h=setup({loadRuntime:()=>++calls===1?old:[]});
  const pending=h.request("precompile","old-load");
  await h.dispatch({type:"dispose",id:"dispose"});
  await h.request("precompile","current",changed);
  const current=h.workers[0];
  rejectOld(Error("old load failed"));
  await pending;
  assert.equal(h.workers.length,1);
  assert.equal(h.received("old-load","unavailable").length,0);
  h.compile(current);
  await h.request("precompile","cached",changed);
  assert.equal(h.loads(),2);
});

test("certified static compiler draft produces class-cache hits, not a second compile or a speculative guest",async()=>{
  const h=setup({staticCompiler:"/trusted-static-compiler.js"});
  await h.request("precompile","static-draft");
  const compiler=h.workers[0], id=compiler.last().id;
  assert.equal(typeof id,"string");
  assert.equal(compiler.last().source,source);
  assert.equal(compiler.last().reuse,true);
  compiler.emit({id,type:"phase",name:"compile"});
  compiler.emit({id,type:"class-files",files:[{name:"Main.class",bytes:Uint8Array.from(classBytes)}],elapsedMs:12,sessionReused:false});
  assert.equal(h.received("static-draft","precompiled").length,1);
  const spare=h.workers[1];
  assert.equal(spare.requests.length,0);
  await h.request("run","cache-hit",source,{stdin:"19"});
  assert.equal(spare.last().action,"run");
  assert.deepEqual([...spare.last().classBytes[0]],classBytes);
  h.run(spare,"42");
  assert.equal(compiler.requests.length,1);
  assert.equal(h.received("cache-hit","runtime-profile").at(-1).phases.classCacheHit,1);
  await h.request("run","trace",source,{trace:true});
  assert.equal(compiler.requests.length,2);
  assert.equal(compiler.last().source,source+"\n// instrumented");
});

test("opt-in empty VM warms with assets only, then accepts exactly one cached guest without resending assets",async()=>{
  const h=setup({primeVm:true,loadRuntime:()=>[["jdk.zip",new Uint8Array([1,2,3])]]});
  assert.equal(h.messages[0].message.javaPrimeVm,true);
  await h.request("precompile","draft",source,{stdin:"secret input"});
  const [spare,compiler]=h.workers;
  assert.equal(spare.requests.length,1);
  assert.equal(spare.requests[0].prepareExecution,true);
  assert.equal(spare.requests[0].request,undefined);
  assert.deepEqual([...spare.requests[0].assets[0][1]],[1,2,3]);
  assert.equal(compiler.last().action,"compile");
  assert.equal(compiler.last().stdin,"");
  spare.emit({type:"prepare-ready",elapsedMs:1234});
  h.compile(compiler);
  await h.request("run","first",source,{stdin:"41"});
  assert.equal(spare.last().action,"run");
  assert.equal(spare.last().stdin,"41");
  assert.equal(spare.requests.at(-1).assets,undefined);
  h.run(spare,"42");
  assert.equal(spare.terminated,true);
  const profile=h.received("first","runtime-profile").at(-1).phases;
  assert.equal(profile.classCacheHit,1);
  assert.equal(profile.guestVmPrepared,1);
  assert.equal(profile.guestVmPrepareMs,1234);
  const next=h.workers.at(-1);
  assert.notEqual(next,spare);
  assert.equal(next.requests[0].prepareExecution,true);
  assert.equal(next.requests[0].request,undefined);
  next.emit({type:"prepare-ready",elapsedMs:900});
  await h.request("run","second",source,{stdin:"99"});
  assert.equal(next.last().stdin,"99");
  h.run(next,"100");
  assert.equal(next.terminated,true);
  assert.equal(compiler.requests.length,1);
});

test("a Run adopts a pending empty VM and withholds classes and stdin until ready",async()=>{
  const h=setup({primeVm:true,loadRuntime:()=>[["jdk.zip",new Uint8Array([1])]]});
  await h.request("precompile","draft");
  const [spare,compiler]=h.workers;
  h.compile(compiler);
  await h.request("run","waiting",source,{stdin:"88"});
  assert.equal(h.workers.length,2);
  assert.equal(spare.requests.length,1);
  assert.equal(spare.terminated,undefined);
  spare.emit({type:"prepare-ready",elapsedMs:3500});
  assert.equal(spare.requests.length,2);
  assert.equal(spare.last().action,"run");
  assert.equal(spare.last().stdin,"88");
  assert.equal(spare.requests.at(-1).assets,undefined);
  h.run(spare,"89");
  const profile=h.received("waiting","runtime-profile").at(-1).phases;
  assert.equal(profile.guestVmPending,1);
  assert.ok(Number.isFinite(profile.guestVmWaitMs));
  assert.equal(profile.guestVmPrepared,1);
  assert.equal(profile.guestVmFallback,undefined);
  assert.equal(spare.terminated,true);
});

test("failed, timed-out or previously failed empty preparation chooses a single cold guest",async()=>{
  for(const reason of ["before-run","during-run","timeout"]){
    const h=setup({primeVm:true,loadRuntime:()=>[["jdk.zip",new Uint8Array([1])]]});
    await h.request("precompile","draft");
    const [spare,compiler]=h.workers;
    h.compile(compiler);
    if(reason==="before-run")spare.emit({type:"prepare-failed"});
    await h.request("run","fallback",source,{stdin:"41"});
    const stale=spare.onmessage;
    if(reason==="during-run")spare.emit({type:"prepare-failed"});
    if(reason==="timeout"){
      const timer=[...h.timers.values()].find(t=>t.ms===5000);
      assert.ok(timer);timer.fn();
    }
    assert.equal(spare.terminated,true);
    assert.equal(spare.requests.length,1);
    stale?.({data:{type:"prepare-ready",elapsedMs:10}});
    assert.equal(spare.requests.length,1);
    const cold=h.workers.at(-1);
    assert.notEqual(cold,spare);
    assert.equal(cold.last().action,"run");
    assert.equal(cold.requests[0].assets.length,1);
    h.run(cold,"42");
    const p=h.received("fallback","runtime-profile").at(-1).phases;
    assert.equal(p.guestVmPrepared,0);
    if(reason!=="before-run")assert.equal(p.guestVmFallback,1);
    assert.equal(h.received("fallback","result").length,1);
  }
});

test("eligible cache miss overlaps JVM preparation and compiler work; dispose suppresses pending guest",async()=>{
  const h=setup({primeVm:true,loadRuntime:()=>[["jdk.zip",new Uint8Array([1])]]});
  await h.request("run","cold",source,{stdin:"5"});
  const [spare,compiler]=h.workers;
  assert.equal(spare.last().prepareExecution,true);
  assert.equal(spare.last().request,undefined);
  assert.equal(compiler.last().action,"compile");
  assert.equal(compiler.last().source,source);
  assert.equal(compiler.last().stdin,"");
  // While javac works, the VM may finish independently.
  spare.emit({type:"prepare-ready",elapsedMs:120});
  assert.equal(spare.requests.length,1);
  h.compile(compiler);
  assert.equal(spare.last().action,"run");
  assert.equal(spare.last().stdin,"5");
  h.run(spare,"6");
  assert.equal(h.received("cold","runtime-profile").at(-1).phases.guestVmOverlap,1);
  const second=h.workers.at(-1);
  await h.request("run","pending-dispose",source);
  const stale=second.onmessage;
  const pending=[...h.timers.values()].find(t=>t.ms===5000);
  assert.ok(pending);
  await h.dispatch({type:"dispose",id:"dispose"});
  assert.equal(second.terminated,true);
  stale({data:{type:"prepare-ready",elapsedMs:10}});
  pending.fn();
  assert.equal(second.requests.length,1);
  assert.equal(h.received("pending-dispose","result").length,0);
  assert.equal(h.workers.length,3);
});

test("guest failure after readiness must not replay the student program",async()=>{
  const h=setup({primeVm:true});
  await h.request("precompile","draft");
  const [spare,compiler]=h.workers;
  h.compile(compiler);
  await h.request("run","ready-failure");
  spare.emit({type:"prepare-ready",elapsedMs:100});
  const request=spare.last();
  assert.equal(request.action,"run");
  spare.emit({id:request.id,type:"error",message:"execution failed",fatal:true});
  assert.equal(spare.terminated,true);
  assert.equal(h.workers.length,2);
  assert.equal(h.received("ready-failure","unavailable").length,1);
});

test("empty VM preparation is not attempted without known memory and CPU capacity",async()=>{
  for(const platform of [{deviceMemory:4},{hardwareConcurrency:2},{deviceMemory:0}]){
    const h=setup({primeVm:true,...platform});
    await h.request("precompile","draft");
    assert.equal(h.workers.length,1);
    h.compile(h.workers[0]);
    assert.equal(h.workers.length,1);
  }
});

const wasm=Uint8Array.from([0,97,115,109,1,0,0,0]);
const hash="93a44bbb96c751218e4c00d479e4c14358122a389acca16205b1e4d0dc5f9476";
const loadWithWasm=onVerified=>{onVerified("runner.wasm",wasm,hash);return [["runner.wasm",wasm],["jdk.zip",new Uint8Array([1,2])]];};
test("first Java compile and pristine bootstrap share verified compiled code, never student state",async()=>{
  let release,compiles=0;
  const gate=new Promise(r=>release=r);
  const h=setup({primeVm:true,earlyModules:true,compileCachedModule:async(_name,bytes)=>{compiles++;return WebAssembly.compile(bytes);},
    loadRuntime:async report=>{const assets=loadWithWasm(report);await gate;return assets;}});
  const run=h.request("run","first-cold");
  await new Promise(r=>setImmediate(r));assert.equal(compiles,1,"WASM compile should begin before JDK load resolves");
  assert.equal(h.workers.length,0);
  release();await run;
  const [spare,compiler]=h.workers;
  assert.equal(spare.last().prepareExecution,true);
  assert.equal(spare.last().request,undefined);
  assert.equal(compiler.last().action,"compile");
  assert.equal(spare.requests[0].modules[0][1],compiler.requests[0].modules[0][1]);
  assert.ok(spare.requests[0].modules[0][1] instanceof WebAssembly.Module);
  assert.notEqual(spare.requests[0].assets[0][1],compiler.requests[0].assets[0][1]);
  spare.emit({type:"prepare-ready",elapsedMs:20,moduleHits:1,moduleMisses:0});
  h.compile(compiler);
  assert.equal(spare.last().action,"run");
  assert.equal(spare.requests.at(-1).modules,undefined);
  h.run(spare,"42");
  const profile=h.received("first-cold","runtime-profile").at(-1).phases;
  assert.equal(profile.earlyModuleCount,1);
  assert.equal(profile.guestVmModuleHits,1);
  assert.equal(profile.guestVmPrepared,1);
  assert.equal(spare.terminated,true);
  assert.equal(compiles,1);
});
test("module clone failure falls back to fresh byte copies, capacity guard disables optimization",async()=>{
  for(const settings of [{rejectModuleClone:true},{deviceMemory:4}]){
    const h=setup({primeVm:true,earlyModules:true,loadRuntime:loadWithWasm,...settings});
    await h.request("run","clone");
    assert.ok(h.workers.length);
    for(const worker of h.workers) {
      assert.equal(worker.requests[0].modules,undefined);
      assert.equal(worker.requests[0].assets[0][1][1],97);
    }
  }
});
test("disposed asset generation cannot inject old modules into a new request",async()=>{
  let release,loads=0;
  const gate=new Promise(r=>release=r);
  const h=setup({primeVm:true,earlyModules:true,loadRuntime:async report=>{
    if(++loads===1){const a=loadWithWasm(report);await gate;return a;}
    return [];
  }});
  const old=h.request("run","old");
  await Promise.resolve();
  await h.dispatch({type:"dispose"});
  await h.request("run","new");
  release();await old;
  assert.ok(h.workers.length);
  for(const worker of h.workers)assert.equal(worker.requests[0].modules,undefined);
});

function finishStaticCompile(worker) {
  const id=worker.last().id;
  worker.emit({id,type:"phase",name:"compile"});
  worker.emit({id,type:"class-files",files:[{name:"Main.class",bytes:Uint8Array.from(classBytes)}],elapsedMs:15,sessionReused:false});
}
test("certified AOT Java compile starts before guest assets and never executes until verified runtime is ready",async()=>{
  let release;
  const gate=new Promise(r=>release=r);
  const h=setup({staticCompiler:"/trusted-static-compiler.js",primeVm:true,earlyModules:true,loadRuntime:async report=>{
    const a=loadWithWasm(report);await gate;return a;
  }});
  await h.request("run","static-cold",source,{stdin:"41"});
  assert.equal(h.workers.length,1);
  const compiler=h.workers[0];
  assert.match(compiler.url,/trusted-static-compiler/);
  assert.equal(compiler.last().source,source);
  assert.equal(compiler.last().stdin,undefined);
  assert.equal(compiler.requests[0].assets,undefined);
  finishStaticCompile(compiler);
  assert.equal(h.workers.length,1,"No guest can exist without verified runtime");
  assert.equal(h.received("static-cold","result").length,0);
  release();await new Promise(r=>setImmediate(r));
  const spare=h.workers[1];
  assert.ok(spare);
  assert.equal(spare.last().prepareExecution,true);
  assert.equal(spare.last().request,undefined);
  spare.emit({type:"prepare-ready",elapsedMs:10,moduleHits:1,moduleMisses:0});
  assert.equal(spare.last().action,"run");
  assert.equal(spare.last().stdin,"41");
  h.run(spare,"42");
  const profile=h.received("static-cold","runtime-profile").at(-1).phases;
  assert.equal(profile.staticCompileBeforeRuntime,1);
  assert.equal(profile.staticCompileMs,15);
  assert.equal(profile.guestVmPrepared,1);
});
test("AOT draft waits for verified runtime before readiness, and cancellation suppresses late work",async()=>{
  for(const cancel of [false,true]){
    let release;
    const gate=new Promise(r=>release=r);
    const h=setup({staticCompiler:"/trusted-static-compiler.js",loadRuntime:async()=>{await gate;return [];}});
    await h.request("precompile","static-draft");
    assert.equal(h.workers.length,1);
    finishStaticCompile(h.workers[0]);
    assert.equal(h.received("static-draft","precompiled").length,0);
    if(cancel)await h.request("cancel-precompile","static-draft");
    release();await new Promise(r=>setImmediate(r));
    if(cancel){
      assert.equal(h.received("static-draft","precompiled").length,0);
      assert.equal(h.received("static-draft","precompile-cancelled").length,1);
      assert.equal(h.workers.length,1);
    } else {
      assert.equal(h.received("static-draft","precompiled").length,1);
      assert.ok(h.workers.every(w=>w.requests.every(q=>q.request?.action!=="run")));
    }
  }
});
test("verified runtime failure after AOT compile reports unavailable without guest retry",async()=>{
  let reject;
  const gate=new Promise((_r,j)=>reject=j);
  const h=setup({staticCompiler:"/trusted-static-compiler.js",primeVm:true,loadRuntime:()=>gate});
  await h.request("run","static-runtime-error");
  finishStaticCompile(h.workers[0]);
  reject(Error("runtime asset integrity mismatch"));await new Promise(r=>setImmediate(r));
  assert.equal(h.workers.length,1);
  assert.equal(h.received("static-runtime-error","unavailable").length,1);
  assert.equal(h.received("static-runtime-error","result").length,0);
});

// These deterministic workers test only bridge isolation and record validation;
// real method counts must come from the packaged diagnostic browser workflow.
test("guest profiling is default-off, bound to one actual guest ID and running phase, and rejects malformed records",async()=>{
  const profile={
    type:"execution-method-profile",diagnosticOnly:true,qualification:false,scope:"guest-main",executionCompleted:true,
    recordCap:8192,recordedMethods:20,possiblyTruncated:false,interpreterEntries:12,intrinsicEntries:3,compiledEntries:0,entrypointEntries:1,
    top:[{class:"Main",name:"f",descriptor:"(I)I",interpreterEntries:5,intrinsicEntries:0,compiledEntries:0},
      {class:"Main",name:"main",descriptor:"([Ljava/lang/String;)V",interpreterEntries:1,intrinsicEntries:0,compiledEntries:0}],
  };
  for(const executionDiagnostic of [false,true]){
    const h=setup({executionDiagnostic});
    assert.equal(h.messages[0].message.javaExecutionDiagnostic,executionDiagnostic);
    await h.request("run","profile");
    const compiler=h.workers[0];
    compiler.emit({...profile,id:compiler.last().id});
    assert.equal(h.received("profile","runtime-execution-profile").length,0);
    h.compile(compiler);
    await new Promise(resolve=>setImmediate(resolve));
    const guest=h.workers.find(w=>w.last()?.action==="run");
    assert.ok(guest,"Expected actual split run request");
    const id=guest.last().id;
    guest.emit({...profile,id});
    assert.equal(h.received("profile","runtime-execution-profile").length,0,"No before-running record");
    guest.emit({type:"phase",id,phase:"running"});
    for(const bad of [
      {...profile,id:id+1},{...profile,id,scope:"compiler"},{...profile,id,qualification:true},
      {...profile,id,recordedMethods:8193},{...profile,id,possiblyTruncated:true},{...profile,id,entrypointEntries:16},
      {...profile,id,top:[{...profile.top[0],interpreterEntries:13}]},
      {...profile,id,top:[...profile.top].reverse()},
      {...profile,id,top:[{...profile.top[0],descriptor:"x".repeat(321)}]},
    ])guest.emit(bad);
    assert.equal(h.received("profile","runtime-execution-profile").length,0);
    guest.emit({...profile,id,untrustedExtra:"not forwarded",top:profile.top.map(row=>({...row,rawAddress:42}))});
    guest.emit({...profile,id});
    const forwarded=h.received("profile","runtime-execution-profile");
    assert.equal(forwarded.length,executionDiagnostic?1:0);
    if(executionDiagnostic){
      const {type,...expected}=profile;
      assert.deepEqual(JSON.parse(JSON.stringify(forwarded[0].record)),expected);
    }
    guest.emit({type:"output",id,stream:"stdout",text:"42"});
    guest.emit({type:"done",id,exitCode:0});
    assert.equal(h.received("profile","result")[0].result.stdout,"42");
    guest.emit({...profile,id});
    assert.equal(h.received("profile","runtime-execution-profile").length,executionDiagnostic?1:0);
  }
});
