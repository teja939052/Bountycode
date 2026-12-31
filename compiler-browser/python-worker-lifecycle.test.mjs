import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";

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
    createProgramCache:()=>({get:()=>undefined,put:()=>{},clear:()=>{}}), validProgram:()=>true,
    terminalRuntimeTrace:()=>undefined,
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
test("execution gets 20 seconds and a timed-out worker is replaced", () => {
  const {workers, run, timers, messages, result} = setup();
  run("slow", "while True: pass", "", false);
  const worker = workers[0];
  worker.emit({type:"running"});
  const deadline = [...timers.values()].find(timer => timer.ms === 20_000);
  assert.ok(deadline, "execution deadline must be 20 seconds");
  assert.equal([...timers.values()].some(timer => timer.ms === 10_000), false);
  deadline.fn();
  assert.equal(worker.terminated, true);
  assert.equal(messages.at(-1).result.exit_code, 124);
  assert.match(messages.at(-1).result.stderr, /20 seconds/);
  run("retry", "print(42)", "", false);
  result(workers[1], "42");
  assert.equal(messages.at(-1).result.stdout, "42");
});

test("starts a clean Python spare during execution without sharing student data", () => {
  const {workers, run, result} = setup();
  run("first", "print(input())", "private input", true);
  const current = workers[0];
  current.emit({type:"running"});
  assert.equal(workers.length, 2);
  const spare = workers[1];
  assert.deepEqual(Object.keys(spare.requests[0]).sort(), ["language", "type"]);
  assert.equal(spare.requests[0].type, "prefetch");
  current.emit({type:"running"});
  assert.equal(workers.length, 2);
  result(current, "private input");
  assert.equal(current.terminated, true);
  run("second", "print(input())", "new input", false);
  assert.equal(workers.length, 2);
  assert.equal(spare.requests[1].stdin, "new input");
  result(spare, "new input");
  assert.equal(spare.terminated, true);
});
test("bounded reserve supplies two isolated Python runs and is discarded on dispose", () => {
  const {workers,send,run,result} = setup();
  send({type:"prime-python",id:"prime",language:"python",reserve:true});
  send({type:"prime-python",id:"repeat",language:"python",reserve:true});
  assert.equal(workers.length,2);
  assert.deepEqual(workers.map(w=>w.requests.length),[1,1]);
  run("first","print(input())","one",false);
  result(workers[0],"one");
  assert.equal(workers[0].terminated,true);
  run("second","print(input())","two",false);
  assert.equal(workers.length,2);
  assert.equal(workers[1].requests[1].stdin,"two");
  result(workers[1],"two");
  assert.equal(workers[1].terminated,true);
  send({type:"prime-python",id:"again",language:"python",reserve:true});
  send({type:"dispose",id:"dispose"});
  assert.equal(workers[2].terminated,true);
  assert.equal(workers[3].terminated,true);
});

test("native prewarm retains bounded empty guests and never reuses guest state", () => {
  const {workers,send,messages} = setup();
  send({type:"prefetch",id:"warm",language:"c",prepareNext:true});
  const compiler=workers[0];
  compiler.emit({type:"prefetch-ready"});
  assert.equal(workers.length,3);
  const firstGuest=workers[1], secondGuest=workers[2];
  assert.equal(firstGuest.requests.length,0);
  assert.equal(secondGuest.requests.length,0);
  send({type:"run",id:"run",language:"c",code:"int main(){}",stdin:"private",prepareNext:true});
  compiler.emit({type:"compiled-program",bytes:new Uint8Array([0,97,115,109,1,0,0,0])});
  assert.equal(firstGuest.requests[0].stdin,"private");
  firstGuest.emit({type:"running"});
  assert.equal(secondGuest.requests.length,0);
  firstGuest.emit({type:"result",result:{success:true,stdout:"ok",stderr:"",exit_code:0}});
  assert.equal(firstGuest.terminated,true);
  assert.equal(messages.at(-1).result.stdout,"ok");
  send({type:"dispose",id:"dispose"});
  assert.equal(secondGuest.terminated,true);
});
