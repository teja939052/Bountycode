import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {stripTypeScriptTypes} from "node:module";
import {webcrypto} from "node:crypto";
import vm from "node:vm";
import test from "node:test";
const bridge=stripTypeScriptTypes(readFileSync(new URL("./split-main.ts",import.meta.url),"utf8")).replace(/^import .*;\r?\n/gm,"");
const origin="https://student.example",source="public class Main{}";
const klass=new Uint8Array([202,254,186,190,0,0,0,65,0,1]);
const tick=()=>new Promise(r=>setTimeout(r,5));
function harness(staticCompiler="./compiler.mjs"){
 let resolve,reject;const gate=new Promise((r,j)=>{resolve=r;reject=j;});
 const workers=[],messages=[],events={};const parent={postMessage:m=>messages.push(m)};
 class Worker{
  constructor(url){this.url=url;this.requests=[];workers.push(this);}
  postMessage(m){this.requests.push(m);}
  terminate(){this.terminated=true;}
  emit(data){this.onmessage?.({data});}
 }
 const context={__BOUNTYFORGE_PARENTS__:[origin],__BOUNTYFORGE_PARENT_SUFFIXES__:[],
 __BOUNTYFORGE_FRESH_REACTOR__:false,__BOUNTYFORGE_SHARE_MODULES__:false,__BOUNTYFORGE_PERSISTENT_ASSETS__:false,
 __BOUNTYFORGE_RESOURCE_LIMITS__:true,__BOUNTYFORGE_STATIC_COMPILER__:staticCompiler,Worker,parent,
 location:{href:"https://runtime.example/ristretto/bountyforge/"},URL,TextEncoder,Uint8Array,WebAssembly,crypto:webcrypto,
 performance:{now:()=>Date.now()},setTimeout:()=>0,clearTimeout:()=>{},addEventListener:(name,fn)=>{events[name]=fn;},
 loadWorker:async()=>"/runtime-worker.mjs",loadRuntime:()=>gate,instrumentSource:(_l,s)=>({source:s+" // trace"}),
 instrumentedRuntimeTrace:()=>null,terminalRuntimeTrace:()=>({events:[]})};
 vm.runInNewContext(bridge,context);
 const run=(id="first",trace=false)=>events.message({source:parent,origin,data:{protocol:"bountyforge-v1",language:"java",type:"run",id,code:source,stdin:"41",trace}});
 const compiled=()=>{const w=workers[0],id=w.requests.at(-1).id;w.emit({id,type:"phase",name:"compile"});w.emit({id,type:"class-files",files:[{name:"Main.class",bytes:klass}],elapsedMs:20});};
 const finish=()=>{const w=workers.at(-1),id=w.requests.at(-1).request.id;w.emit({id,type:"phase",phase:"running"});w.emit({id,type:"output",stream:"stdout",text:"42\n"});w.emit({id,type:"done",exitCode:0});};
 const prefetch=id=>events.message({source:parent,origin,data:{protocol:"bountyforge-v1",language:"java",type:"prefetch",id}});
 return {run,prefetch,compiled,finish,workers,messages,resolve:()=>resolve([]),reject};
}
test("certified compiler launches before execution assets, execution waits for both",async()=>{
 const h=harness();await h.run();assert.equal(h.workers.length,1);
 assert.match(h.workers[0].url,/compiler\.mjs$/);
 h.compiled();await tick();assert.equal(h.workers.length,1);
 h.resolve();await tick();assert.equal(h.workers.length,2);
 assert.equal(h.workers[1].requests[0].request.action,"run");h.finish();
 const result=h.messages.find(m=>m.id==="first"&&m.type==="result");
 assert.equal(result.result.stdout,"42\n");assert.equal(result.result.success,true);
 assert.equal(h.messages.filter(m=>m.type==="runtime-profile").at(-1).phases.staticCompileBeforeRuntime,1);
});
test("runtime failure after successful compile cannot execute guest",async()=>{
 const h=harness();await h.run();h.compiled();h.reject(Error("invalid assets"));await tick();
 assert.equal(h.workers.length,1);assert.equal(h.workers[0].terminated,true);
 assert.equal(h.messages.filter(m=>m.id==="first"&&m.type==="unavailable").length,1);
});
test("legacy Java compilation does not start before verified runtime",async()=>{
 const h=harness(null);const waiting=h.run();await tick();assert.equal(h.workers.length,0);
 h.resolve();await waiting;assert.equal(h.workers.length,1);assert.equal(h.workers[0].requests[0].request.action,"compile");
});
test("trace-enabled source never uses ordinary class cache",async()=>{
 const h=harness();h.resolve();await h.run();h.compiled();await tick();h.finish();
 await h.run("trace",true);assert.equal(h.workers[0].requests.length,2);assert.match(h.workers[0].requests.at(-1).source,/trace/);
});

test("a reused compiler cannot report prefetch ready before assets finish",async()=>{
 const h=harness();await h.run();const w=h.workers[0],id=w.requests[0].id;
 w.emit({id,type:"phase",name:"compile"});w.emit({id,type:"compile-error",diagnostics:[{severity:"error",line:1,message:"invalid"}]});
 assert.equal(h.messages.find(m=>m.id==="first"&&m.type==="result").result.success,false);
 await h.prefetch("warm");await tick();assert.equal(h.messages.some(m=>m.id==="warm"&&m.type==="prefetch-ready"),false);
 h.resolve();await tick();assert.equal(h.messages.some(m=>m.id==="warm"&&m.type==="prefetch-ready"),true);
});
