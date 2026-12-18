import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import vm from "node:vm";
import {prepareDisposable} from "./java/prepare-disposable.mjs";

test("Python spare is empty, used once, and destroyed on result or disposal", () => {
  const script = readFileSync(new URL("./host/bountyforge/frame.mjs",import.meta.url),"utf8")
    .replace(/^import .*$/gm,"").replaceAll("import.meta.url",JSON.stringify("https://runtime.example/frame.mjs"));
  const listeners={}, workers=[], outputs=[];
  const origin="https://app.example";
  const parent={postMessage:msg=>outputs.push(msg)};
  class Worker {
    messages=[];
    constructor(){workers.push(this);}
    postMessage(message){this.messages.push(message);}
    terminate(){this.dead=true;}
  }
  const send = data => listeners.message({source:parent,origin,data:{protocol:"bountyforge-v1",...data}});
  const run = (id,prepareNext) => send({id,type:"run",language:"python",code:"print(1)",stdin:"",prepareNext});
  vm.runInNewContext(script,{
    Worker,URL,allowedParents:[origin],allowedParentSuffixes:[],parent,document:{hidden:false},
    setTimeout:()=>1,clearTimeout(){},addEventListener:(type,listener)=>listeners[type]=listener,
    splitCc:true,createProgramCache:()=>({clear(){}})
  });
  const done = worker => worker.onmessage({data:{type:"result",result:{success:true}}});
  run("one",true);
  done(workers[0]);
  assert.equal(workers[0].dead,true);
  assert.equal(JSON.stringify(workers[1].messages),JSON.stringify([{type:"prefetch",language:"python"}]));
  run("two",false);
  assert.equal(workers.length,2);
  done(workers[1]);
  assert.equal(workers[1].dead,true);
  assert.equal(workers.length,2);
  run("three",true);
  done(workers[2]);
  send({type:"dispose"});
  assert.ok(workers.every(worker=>worker.dead));
  assert.deepEqual(outputs.filter(m=>m.type==="result").map(m=>m.id),["one","two","three"]);
});
test("Java adapter refuses an unexpected bridge",()=>{
  assert.throws(()=>prepareDisposable("stale","runner"), /Expected values/);
});
