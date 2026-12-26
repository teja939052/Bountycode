import {readFileSync} from "node:fs";
import {runInNewContext} from "node:vm";
import {test} from "node:test";
import assert from "node:assert/strict";

function frame(memory = 8) {
  const workers = [], parent = {postMessage(){}};
  let receive;
  class Worker {
    messages = [];
    constructor(){ workers.push(this); }
    postMessage(data){ this.messages.push(structuredClone(data)); }
    terminate(){ this.terminated = true; }
    emit(data){ this.onmessage({data}); }
  }
  const origin = "https://preview.example";
  const source = readFileSync(new URL("./host/bountyforge/frame.mjs",import.meta.url),"utf8")
    .replace(/^import .*$/gm,"").replaceAll("import.meta.url",JSON.stringify(import.meta.url));
  runInNewContext(source, {URL,Worker,parent,Uint8Array,ArrayBuffer,navigator:{deviceMemory:memory},
    createProgramCache:()=>new Map(),splitCc:true,allowedParents:[origin],allowedParentSuffixes:[],
    setTimeout:()=>0,clearTimeout(){},addEventListener(name,fn){if(name==="message") receive=fn;}});
  return (type="run") => {
    receive({origin,source:parent,data:{protocol:"bountyforge-v1",language:"python",type,id:"id",code:"print(1)",stdin:"42"}});
    return workers.at(-1);
  };
}
test("a guest cannot replace a pristine snapshot or contaminate the next worker",()=>{
  const run = frame();
  const first = run();
  assert.equal(first.messages[0].capture,true);
  assert.equal(first.messages[0].code,undefined);
  first.emit({type:"python-bootstrap",bytes:new Uint8Array([1])});
  first.emit({type:"prefetch-ready"});
  assert.equal(first.messages[1].stdin,"42");
  first.emit({type:"python-bootstrap",bytes:new Uint8Array([2])});
  first.emit({type:"result"});
  assert.ok(first.terminated);
  const second = run("prefetch");
  assert.notEqual(first,second);
  assert.deepEqual(second.messages[0].snapshot,new Uint8Array([1]));
  second.messages[0].snapshot[0] = 3;
  second.emit({type:"prefetch-ready"});
  assert.equal(run(),second);
  second.emit({type:"result"});
  assert.deepEqual(run().messages[0].snapshot,new Uint8Array([1]));
});
test("no image is accepted after guest handoff or on limited memory",()=>{
  for (const memory of [2,8]) {
    const run = frame(memory);
    const first = run();
    assert.equal(first.messages[0].capture,memory===8);
    first.emit({type:"prefetch-ready"});
    first.emit({type:"python-bootstrap",bytes:new Uint8Array([1])});
    first.emit({type:"result"});
    assert.equal(run().messages[0].snapshot,undefined);
  }
});
