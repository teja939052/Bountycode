import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import vm from "node:vm";
import {prepareDisposable} from "./java/prepare-disposable.mjs";

function pythonFrame() {
  const script = readFileSync(new URL("./host/bountyforge/frame.mjs",import.meta.url),"utf8")
    .replace(/^import .*$/gm,"").replaceAll("import.meta.url",JSON.stringify("https://runtime.example/frame.mjs"));
  const listeners={}, workers=[], outputs=[], timers=new Map();
  let sequence=0;
  const origin="https://app.example";
  const parent={postMessage:msg=>outputs.push(msg)};
  class Worker {
    messages=[];
    constructor(){workers.push(this);}
    postMessage(message){this.messages.push(message);}
    terminate(){this.dead=true;}
  }
  const document={hidden:false};
  const send = (data, overrides={}) => listeners.message({source:parent,origin,data:{protocol:"bountyforge-v1",...data},...overrides});
  const run = (id,prepareNext) => send({id,type:"run",language:"python",code:"print(1)",stdin:"",prepareNext});
  vm.runInNewContext(script,{
    Worker,URL,allowedParents:[origin],allowedParentSuffixes:[],parent,document,
    setTimeout(fn,ms){timers.set(++sequence,{fn,ms});return sequence;},
    clearTimeout(id){timers.delete(id);},
    addEventListener:(type,listener)=>listeners[type]=listener,
    splitCc:true,createProgramCache:()=>({clear(){}})
  });
  const done = worker => worker.onmessage({data:{type:"result",result:{success:true}}});
  return {workers,outputs,send,run,done,document,listeners,timers};
}
test("Python uses a distinct worker for each run and only primes unused workers", () => {
  const {workers,outputs,send,run,done}=pythonFrame();
  run("one",true);
  done(workers[0]);
  assert.equal(workers[0].dead,true);
  assert.equal(workers.length,2);
  assert.deepEqual(JSON.parse(JSON.stringify(workers[1].messages)),[{type:"prefetch",language:"python"}]);
  run("two",false);
  assert.equal(workers.length,2);
  assert.equal(workers[1].messages[1].code,"print(1)");
  done(workers[1]);
  assert.equal(workers[1].dead,true);
  run("three",true);
  assert.equal(workers.length,3);
  done(workers[2]);
  assert.equal(workers[2].dead,true);
  assert.equal(workers.length,4);
  send({type:"dispose"});
  assert.ok(workers.every(worker=>worker.dead));
  assert.deepEqual(outputs.filter(m=>m.type==="result").map(m=>m.id),["one","two","three"]);
});
test("Python preparation accepts only the allowed parent and never forwards source or input",()=>{
  const {workers,send,outputs,run}=pythonFrame();
  send({type:"hello"});
  assert.ok(outputs[0].pythonPrime && outputs[0].pythonSingleUse === true && outputs[0].pythonPersistent === false);
  const prime={type:"prime-python",id:"warm",language:"python",code:"unexpected",stdin:"private"};
  send(prime,{origin:"https://other.example"});
  send(prime,{source:{}});
  send({...prime,protocol:"unknown"});
  send({...prime,id:""});
  assert.equal(workers.length,0);
  send(prime);
  send(prime);
  assert.equal(workers.length,1);
  assert.deepEqual(JSON.parse(JSON.stringify(workers[0].messages)),[{type:"prefetch",language:"python"}]);
  run("one",true);
  send(prime);
  assert.equal(workers.length,1);
  assert.equal(workers[0].messages[1].code,"print(1)");
  workers[0].onmessage({data:{type:"result",result:{success:false,exit_code:1}}});
  assert.equal(workers[0].dead,true);
  assert.equal(workers.length,2);
  run("two",true);
  workers[1].onmessage({data:{type:"result",result:{success:false,exit_code:124}}});
  assert.equal(workers[1].dead,true);
  assert.equal(workers.length,2);
});
test("editing renews a single idle expiry and never expires a consumed Python worker",()=>{
  const {workers,send,timers,run}=pythonFrame();
  const prime={type:"prime-python",id:"warm",language:"python"};
  send(prime);
  const [first]=timers.keys();
  send(prime);
  assert.equal(timers.has(first),false);
  assert.equal(timers.size,1);
  const [timer]=timers.values();
  assert.equal(timer.ms,60000);
  timer.fn();
  assert.ok(workers[0].dead);
  send(prime);
  run("one",false);
  assert.equal(workers.length,2);
  assert.deepEqual([...timers.values()].map(t=>t.ms),[240000]);
});
test("hidden pages and failed preparation discard empty Python workers",()=>{
  const {workers,send,document,listeners}=pythonFrame();
  const prime={type:"prime-python",id:"warm",language:"python"};
  send(prime);
  workers[0].onmessage({data:{type:"prefetch-failed"}});
  assert.ok(workers[0].dead);
  send(prime);
  document.hidden=true;
  listeners.visibilitychange();
  send(prime);
  assert.equal(workers.length,2);
  assert.ok(workers[1].dead);
});
test("Java adapter refuses an unexpected bridge",()=>{
  assert.throws(()=>prepareDisposable("stale","runner"), /Expected values/);
});
