import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {stripTypeScriptTypes} from "node:module";
import vm from "node:vm";
import test from "node:test";
import {createModuleResolver} from "./module-handoff.mjs";

const code=stripTypeScriptTypes(readFileSync(new URL("./primed-execution-worker.ts",import.meta.url),"utf8")).replace(/^import .*;\r?\n/gm,"");
function harness({failPrime=false, pending=false, assetsToCompile=[]}={}) {
  const requests=[],events=[],resolved=[];
  let engines=0,closed=0,resolvePrime;
  const self={postMessage:event=>events.push(event),close:()=>closed++};
  const createEngine=async (_assets,emit,getModule)=>{
    engines++;
    for(const [name,bytes] of assetsToCompile)resolved.push(await getModule(name,bytes));
    return {execute:async request=>{
      requests.push(request);
      if(request.action==="prepare-execution"){
        emit({id:0,type:"output",stream:"stdout",text:"internal bootstrap"});
        if(pending)await new Promise(resolve=>{resolvePrime=resolve;});
        if(failPrime){emit({id:0,type:"error",message:"bootstrap failure"});return false;}
        emit({id:0,type:"done",exitCode:0});return true;
      }
      emit({id:request.id,type:"phase",phase:request.action==="compile"?"compiling":"running"});
      emit({id:request.id,type:"done",exitCode:0});return true;
    }};
  };
  vm.runInNewContext(code,{self,createEngine,createModuleResolver,compileCachedModule:(_n,b)=>WebAssembly.compile(b),performance:{now:()=>123}});
  const dispatch=data=>self.onmessage({data});
  return {events,requests,resolved,dispatch,engines:()=>engines,closed:()=>closed,resolvePrime:()=>resolvePrime()};
}
const assets=[["jdk",new Uint8Array([1,2])]];
const run={id:7,action:"run",language:"java",javaVersion:21,className:"Main",source:"",stdin:"41",classBytes:[[1,2,3]]};
test("trusted bootstrap output is hidden and a ready execution VM runs one guest only",async()=>{
  const h=harness();
  await h.dispatch({prepareExecution:true,assets});
  assert.deepEqual({...h.requests[0]},{id:0,action:"prepare-execution",javaVersion:21,language:"java",className:"Main",source:"",stdin:""});
  assert.deepEqual(h.events.map(e=>e.type),["prepare-ready"]);
  await h.dispatch({request:run});
  assert.deepEqual(h.requests[1],run);
  assert.equal(h.engines(),1);
  assert.equal(h.closed(),1);
  await h.dispatch({request:{...run,id:8}});
  assert.equal(h.requests.length,2);
  assert.equal(h.events.at(-1).type,"error");
});
test("private preparation rejects injected requests and failed bootstrap closes worker",async()=>{
  const privateAction=harness();
  await privateAction.dispatch({request:{...run,id:0,action:"prepare-execution"},assets});
  assert.equal(privateAction.engines(),0);
  assert.equal(privateAction.events[0].type,"error");
  const injected=harness();
  await injected.dispatch({prepareExecution:true,assets,request:run});
  assert.equal(injected.requests.length,0);
  assert.equal(injected.closed(),1);
  assert.equal(injected.events[0].type,"prepare-failed");
  const failed=harness({failPrime:true});
  await failed.dispatch({prepareExecution:true,assets});
  assert.deepEqual(failed.events.map(e=>e.type),["prepare-failed"]);
  assert.equal(failed.closed(),1);
  await failed.dispatch({request:run});
  assert.equal(failed.requests.length,1);
});
test("not-ready worker cannot consume student data and compile worker still preserves its session",async()=>{
  const h=harness({pending:true});
  const preparing=h.dispatch({prepareExecution:true,assets});
  await Promise.resolve();
  await h.dispatch({request:run});
  assert.equal(h.requests.length,1);
  h.resolvePrime();
  await preparing;
  assert.equal(h.events.at(-1).type,"prepare-ready");
  await h.dispatch({request:{...run,action:"compile"}});
  assert.equal(h.closed(),1);
  assert.equal(h.requests.length,1);
  const c=harness();
  const request={...run,action:"compile",source:"class Main {}",classBytes:undefined};
  await c.dispatch({request,assets});
  await c.dispatch({request:{...request,id:8}});
  assert.equal(c.engines(),1);
  assert.equal(c.closed(),0);
  assert.equal(c.requests.length,2);
});

test("prime VM uses immutable module handoff while preserving single-use guest boundary",async()=>{
  const bytes=Uint8Array.from([0,97,115,109,1,0,0,0]);
  const module=await WebAssembly.compile(bytes);
  const h=harness({assetsToCompile:[["a.wasm",bytes],["b.wasm",bytes]]});
  await h.dispatch({prepareExecution:true,assets,modules:[["a.wasm",module]]});
  assert.equal(h.resolved[0],module);assert.ok(h.resolved[1] instanceof WebAssembly.Module);
  assert.deepEqual({...h.events.at(-1)},{type:"prepare-ready",elapsedMs:0,moduleHits:1,moduleMisses:1});
  await h.dispatch({request:run});
  assert.equal(h.closed(),1);assert.equal(h.engines(),1);
  await h.dispatch({request:{...run,id:8}});assert.equal(h.requests.length,2);
});
