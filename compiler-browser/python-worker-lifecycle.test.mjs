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
function setup() {
  const origin = "https://compiler-app.example";
  const workers = [];
  const messages = [];
  const listeners = new Map();
  const timers = new Map();
  let nextId = 0;
  const parent = {postMessage: (message, target) => { assert.equal(target, origin); messages.push(message); }};
  class FakeWorker {
    constructor() { this.requests = []; this.terminated = false; workers.push(this); }
    postMessage(message) { assert.equal(this.terminated, false); this.requests.push(message); }
    terminate() { this.terminated = true; }
    emit(data) { if (!this.terminated) this.onmessage?.({data}); }
  }
  const context = {
    parent, Worker: FakeWorker, URL, performance,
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
  return {workers,messages,send,run,result,timers,context,listeners};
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

test("native split bridge passes the exact supported instrumentation decision and separates normal compiled bytes",()=>{
 const {workers,send}=setup();
 const source="int main(void) {\n int x=2;\n x+=3;\n return 0;\n}";
 const bytes=new Uint8Array([0,97,115,109,1,0,0,0]);
 send({type:"run",id:"trace",language:"c",code:source,stdin:"",trace:true});
 const compiler=workers[0];
 assert.equal(compiler.requests.at(-1).trace,true);
 compiler.emit({type:"compiled-program",bytes});
 const guest=workers[1];
 assert.equal(guest.requests.at(-1).instrumented,true);assert.equal(guest.requests.at(-1).trace,true);
 guest.emit({type:"running"});guest.emit({type:"result",result:{success:true,stdout:"",stderr:"",exit_code:0}});
 send({type:"run",id:"normal",language:"c",code:source,stdin:"",trace:false});
 assert.equal(compiler.requests.length,2);
 assert.equal(compiler.requests.at(-1).trace,false);
});
test("unsupported native source compiles unchanged yet still requests terminal evidence",()=>{
 const {workers,send}=setup();
 const source="int main() {\n int x=0;\n if(0)\n x=3;\n return 0;\n}";
 send({type:"run",id:"trace",language:"c",code:source,stdin:"",trace:true});
 const compiler=workers[0];assert.equal(compiler.requests.at(-1).code,source);assert.equal(compiler.requests.at(-1).trace,false);
 compiler.emit({type:"compiled-program",bytes:new Uint8Array([0,97,115,109,1,0,0,0])});
 const guest=workers[1];assert.equal(guest.requests.at(-1).trace,true);assert.equal(guest.requests.at(-1).instrumented,false);
});
