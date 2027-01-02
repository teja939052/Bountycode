import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";
import {createProgramCache,validProgram} from "./host/bountyforge/cc-program-cache.mjs";
import {instrumentSource,terminalRuntimeTrace} from "./host/bountyforge/runtime-trace.mjs";

// The production bridge imports generated configuration. Evaluate the actual
// bridge body with a deterministic parent, worker and timer harness rather than
// duplicating its protocol implementation or downloading a runtime package.
const url = new URL("./host/bountyforge/frame.mjs", import.meta.url);
const bridge = readFileSync(url, "utf8")
  .replace(/^import .*;\r?\n/gm, "")
  .replaceAll("import.meta.url", JSON.stringify(url.href));
function setup({compile=(bytes)=>WebAssembly.compile(bytes),rejectModuleClone=false}={}) {
  const origin = "https://compiler-app.example";
  const workers = [];
  const messages = [];
  const listeners = new Map();
  const timers = new Map();
  let nextId = 0;
  let compileCalls = 0;
  const parent = {postMessage: (message, target) => { assert.equal(target, origin); messages.push(message); }};
  class FakeWorker {
    constructor(url) { this.url=url.href;this.requests = []; this.terminated = false; workers.push(this); }
    postMessage(message) {
      assert.equal(this.terminated, false);
      if(rejectModuleClone&&message.module)throw new Error("Module clone unsupported");
      this.requests.push(message);
    }
    terminate() { this.terminated = true; }
    emit(data) { if (!this.terminated) this.onmessage?.({data}); }
  }
  const context = {
    parent, Worker: FakeWorker, URL, performance,
    WebAssembly:{compile:bytes=>{compileCalls++;return compile(bytes);}},
    document:{hidden:false}, location:{ancestorOrigins:[origin]},
    allowedParents:[origin], allowedParentSuffixes:[], splitCc:true,
    createProgramCache,validProgram,instrumentSource,terminalRuntimeTrace,
    addEventListener:(type,fn)=>listeners.set(type,fn),
    setTimeout:(fn,ms)=>{const id=++nextId;timers.set(id,{fn,ms});return id;},
    clearTimeout:id=>timers.delete(id),
  };
  vm.runInNewContext(bridge,context,{filename:url.pathname});
  const send = (message, source=parent, senderOrigin=origin) => listeners.get("message")({
    source, origin:senderOrigin, data:{protocol:"bountyforge-v1",...message},
  });
  const run = (id,code,stdin,prepareNext=true) => send({type:"run",id,language:"python",code,stdin,prepareNext});
  const result = (worker, stdout) => worker.emit({type:"result",result:{success:true,stdout,stderr:"",exit_code:0}});
  return {workers,messages,send,run,result,timers,context,listeners,compileCalls:()=>compileCalls};
}
test("advertises single-use Python and primes only an empty interpreter", () => {
  const {messages,workers,send} = setup();
  assert.equal(messages[0].pythonSingleUse,true);
  assert.equal(messages[0].pythonPersistent,false);
  send({type:"prime-python",id:"prime",language:"python"});
  send({type:"prime-python",id:"repeat",language:"python"});
  assert.equal(workers.length,1);
  assert.equal(workers[0].requests.length,1);
  assert.equal(workers[0].requests[0].type,"prefetch");
  assert.equal("code" in workers[0].requests[0],false);
});
test("consumes a spare once; next run uses a new prewarmed worker with its own source and stdin", () => {
  const {workers,messages,send,run,result} = setup();
  send({type:"prime-python",id:"prime",language:"python"});
  const first=workers[0];
  run("one","print(input())","A");
  assert.equal(workers.length,1);
  assert.equal(first.requests[1].stdin,"A");
  result(first,"A");
  assert.equal(first.terminated,true);
  assert.equal(workers.length,2);
  const second=workers[1];
  assert.equal(second.requests.length,1);
  assert.equal(second.requests[0].type,"prefetch");
  run("two","print(input().lower())","B",false);
  assert.equal(second.requests[1].stdin,"B");
  assert.equal(second.requests[1].code,"print(input().lower())");
  result(second,"b");
  assert.equal(second.terminated,true);
  assert.equal(workers.length,2);
  assert.deepEqual(messages.filter(m=>m.type==="result").map(m=>[m.id,m.result.stdout]),[["one","A"],["two","b"]]);
});
test("faults terminate guest state and never keep a poisoned worker", () => {
  const {workers,run,result,messages} = setup();
  run("fault","raise Exception()", "", true);
  workers[0].onerror();
  assert.equal(workers[0].terminated,true);
  assert.equal(messages.at(-1).type,"unavailable");
  run("retry","print(42)","",false);
  assert.equal(workers.length,2);
  result(workers[1],"42");
  assert.equal(workers[1].terminated,true);
  assert.equal(messages.at(-1).result.stdout,"42");
});
test("dispose and visibility changes discard unused spares", () => {
  const {workers,send,context,listeners} = setup();
  send({type:"prime-python",id:"first",language:"python"});
  context.document.hidden=true;
  listeners.get("visibilitychange")();
  assert.equal(workers[0].terminated,true);
  send({type:"prime-python",id:"hidden",language:"python"});
  assert.equal(workers.length,1);
  context.document.hidden=false;
  send({type:"prime-python",id:"second",language:"python"});
  send({type:"dispose",id:"dispose"});
  assert.equal(workers[1].terminated,true);
});

test("native split bridge passes the exact supported instrumentation decision and separates normal compiled bytes",async()=>{
 const {workers,send}=setup();
 const source="int main(void) {\n int x=2;\n x+=3;\n return 0;\n}";
 const bytes=new Uint8Array([0,97,115,109,1,0,0,0]);
 send({type:"run",id:"trace",language:"c",code:source,stdin:"",trace:true});
 const compiler=workers[0];
 assert.equal(compiler.requests.at(-1).trace,true);
 compiler.emit({type:"compiled-program",bytes});
 const guest=workers[1];await until(()=>guest.requests.length);
 assert.equal(guest.requests.at(-1).instrumented,true);assert.equal(guest.requests.at(-1).trace,true);
 guest.emit({type:"running"});guest.emit({type:"result",result:{success:true,stdout:"",stderr:"",exit_code:0}});
 send({type:"run",id:"normal",language:"c",code:source,stdin:"",trace:false});
 assert.equal(compiler.requests.length,2);
 assert.equal(compiler.requests.at(-1).trace,false);
});
test("unsupported native source compiles unchanged yet still requests terminal evidence",async()=>{
 const {workers,send}=setup();
 const source="int main() {\n int x=0;\n if(0)\n x=3;\n return 0;\n}";
 send({type:"run",id:"trace",language:"c",code:source,stdin:"",trace:true});
 const compiler=workers[0];assert.equal(compiler.requests.at(-1).code,source);assert.equal(compiler.requests.at(-1).trace,false);
 compiler.emit({type:"compiled-program",bytes:new Uint8Array([0,97,115,109,1,0,0,0])});
 const guest=workers[1];await until(()=>guest.requests.length);assert.equal(guest.requests.at(-1).trace,true);assert.equal(guest.requests.at(-1).instrumented,false);
});


const wasmBytes=()=>new Uint8Array([0,97,115,109,1,0,0,0]);
async function until(predicate) {
  for(let i=0;i<200&&!predicate();i++)await new Promise(resolve=>setTimeout(resolve,5));
  assert.ok(predicate(),"asynchronous operation settled");
}
function nativeRequest(send,id,code="int main(){return 0;}",stdin="",extra={}){
  send({type:"run",id,language:"c",code,stdin,...extra});
}
function guestDone(guest,stdout=""){
  guest.emit({type:"running"});guest.emit({type:"result",result:{success:true,stdout,stderr:"",exit_code:0}});
}
test("draft precompile waits for one real Wasm module; repeat Run changes stdin but never recompiles or reuses a guest",async()=>{
  const h=setup();
  const code="int main(){return 0;}";
  nativeRequest(h.send,"draft",code,"",{type:"precompile"});
  const compiler=h.workers[0];compiler.emit({type:"compiled-program",bytes:wasmBytes()});
  const spare=h.workers[1];
  assert.match(spare.url,/cc-guest.mjs$/);
  assert.equal(spare.requests.length,0,"preparation never executes student source");
  await until(()=>h.messages.some(m=>m.id==="draft"&&m.type==="precompiled"));
  assert.equal(h.compileCalls(),1);
  nativeRequest(h.send,"one",code,"A",{prepareNext:true});
  await until(()=>spare.requests.length);
  const first=spare.requests[0];
  assert.ok(first.module instanceof WebAssembly.Module);
  assert.equal(first.stdin,"A");assert.equal(first.bytes,undefined);
  assert.ok(new WebAssembly.Instance(structuredClone(first.module)));
  guestDone(spare,"A");
  assert.equal(spare.terminated,true);
  const next=h.workers[2];assert.equal(next.requests.length,0);
  nativeRequest(h.send,"two",code,"B");
  await until(()=>next.requests.length);
  assert.equal(next.requests[0].stdin,"B");assert.equal(next.requests[0].module,first.module);
  guestDone(next,"B");
  assert.equal(next.terminated,true);
  assert.equal(compiler.requests.length,1);
  assert.equal(h.compileCalls(),1);
  const profiles=h.messages.filter(m=>m.type==="runtime-profile"&&["one","two"].includes(m.id));
  assert.ok(profiles.every(m=>m.phases.guestModuleCacheHit===1&&m.phases.guestPrimed===1));
  assert.deepEqual(h.messages.filter(m=>m.type==="result").map(m=>[m.id,m.result.stdout]),[["one","A"],["two","B"]]);
});
test("uncached Run compiles exactly once and transfers the immutable module; unsupported cloning falls back to bytes",async()=>{
  for(const rejectModuleClone of [false,true]){
    const h=setup({rejectModuleClone});
    nativeRequest(h.send,"one");h.workers[0].emit({type:"compiled-program",bytes:wasmBytes()});
    const guest=h.workers[1];await until(()=>guest.requests.length);
    assert.equal(h.compileCalls(),1);
    if(rejectModuleClone)assert.deepEqual(guest.requests[0].bytes,wasmBytes());
    else assert.ok(guest.requests[0].module instanceof WebAssembly.Module);
    guestDone(guest);
    assert.equal(guest.terminated,true);
  }
});
test("native prefetch and hidden/expired spares never hold student data",()=>{
  const h=setup();
  h.send({type:"prefetch",id:"warm",language:"c"});
  h.workers[0].emit({type:"prefetch-ready"});
  const spare=h.workers[1];assert.equal(spare.requests.length,0);
  h.context.document.hidden=true;h.listeners.get("visibilitychange")();
  assert.equal(spare.terminated,true);
  h.context.document.hidden=false;
  h.send({type:"prefetch",id:"warm2",language:"c"});
  h.workers[0].emit({type:"prefetch-ready"});
  assert.equal(h.workers[2].requests.length,0);
  const expiry=[...h.timers.values()].find(t=>t.ms===60000);assert.ok(expiry);
  expiry.fn();assert.equal(h.workers[2].terminated,true);
});
test("disposing in-flight module preparation cancels callbacks and prevents stale reuse",async()=>{
  let resolveCompile;
  const pending=new Promise(resolve=>{resolveCompile=resolve;});
  const h=setup({compile:()=>pending});
  nativeRequest(h.send,"old");
  h.workers[0].emit({type:"compiled-program",bytes:wasmBytes()});
  await until(()=>h.compileCalls()===1);
  const abandoned=h.workers[1];assert.equal(abandoned.requests.length,0);
  h.send({type:"dispose",id:"dispose"});
  assert.equal(abandoned.terminated,true);assert.equal(h.timers.size,0);
  resolveCompile(new WebAssembly.Module(wasmBytes()));
  await new Promise(setImmediate);
  assert.equal(abandoned.requests.length,0);
  assert.ok(!h.messages.some(m=>m.id==="old"&&m.type==="result"));
  nativeRequest(h.send,"new");
  const freshCompiler=h.workers[2];freshCompiler.emit({type:"compiled-program",bytes:wasmBytes()});
  const freshGuest=h.workers[3];await until(()=>freshGuest.requests.length);
  assert.equal(h.compileCalls(),2);
  guestDone(freshGuest);
  assert.equal(h.messages.at(-1).id,"new");
});
test("a failed module precompile does not claim draft ready and same source can retry",async()=>{
  let attempts=0;
  const h=setup({compile:bytes=>++attempts===1?Promise.reject(new Error("compile failed")):WebAssembly.compile(bytes)});
  nativeRequest(h.send,"draft",undefined,"",{type:"precompile"});
  h.workers[0].emit({type:"compiled-program",bytes:wasmBytes()});
  await until(()=>h.messages.some(m=>m.id==="draft"&&m.type==="unavailable"));
  assert.ok(!h.messages.some(m=>m.id==="draft"&&m.type==="precompiled"));
  nativeRequest(h.send,"retry");await until(()=>h.workers[1].requests.length);
  assert.equal(h.compileCalls(),2);
  guestDone(h.workers[1]);
});
