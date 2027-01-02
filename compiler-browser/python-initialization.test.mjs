import assert from "node:assert/strict";
import test from "node:test";
import {createPythonInitialization} from "./host/bountyforge/python-initialization.mjs";
const indexURL="https://runtime.example/bountyforge/vendor/pyodide/";
const deferred=()=>{let resolve,reject;const promise=new Promise((r,j)=>{resolve=r;reject=j;});return {promise,resolve,reject};};
test("one actual initialization promise separates pending readiness and observed loader timings",async()=>{
 let ticks=10,imports=0,loads=0;
 const glue=deferred(),runtime=deferred();
 const py={sentinel:"runtime"};
 const i=createPythonInitialization({indexURL,clock:{now:()=>ticks},importLoader:()=>{imports++;return glue.promise;},
  resourceEntries:url=>{
   const m={entryType:"resource",name:url,startTime:16,responseEnd:35,duration:19,transferSize:0};
   if(url.endsWith("pyodide.asm.wasm"))return [m];
   if(url.endsWith("python_stdlib.zip"))return [{...m,startTime:1}]; // before this invocation
   if(url.endsWith("pyodide-lock.json"))return [m,m]; // ambiguous requests
   if(url.endsWith("pyodide.mjs"))return [{...m,responseEnd:99}]; // after initialization
   return [];
  }});
 assert.equal(i.state,"absent");assert.equal(i.measurements,undefined);
 const first=i.initialize();assert.equal(i.state,"pending");
 assert.equal(i.initialize(),first);
 await Promise.resolve();assert.equal(imports,1);
 ticks=20;glue.resolve({loadPyodide:options=>{loads++;assert.deepEqual(options,{indexURL});return runtime.promise;}});
 await new Promise(resolve=>setImmediate(resolve));assert.equal(loads,1);
 assert.equal(i.state,"pending");assert.equal(i.measurements,undefined);
 ticks=40;runtime.resolve(py);
 assert.equal(await first,py);assert.equal(i.state,"ready");assert.equal(await i.initialize(),py);
 assert.deepEqual(i.measurements,{pythonLoaderImportMs:10,pythonLoadPyodideMs:20,pythonInitializationTotalMs:30,
  pyodideWasmResourceMs:19,pyodideWasmResourceStartMs:6,pyodideWasmResourceEndMs:25});
 assert.equal(imports,1);assert.equal(loads,1);
});
test("failed trusted initialization remains failed; no retry or fake ready metric",async()=>{
 const i=createPythonInitialization({indexURL,importLoader:async()=>({loadPyodide:async()=>{throw Error("load failure");}}),clock:{now:()=>1}});
 const p=i.initialize();await assert.rejects(p,/load failure/);assert.equal(i.state,"failed");assert.equal(i.measurements,undefined);assert.equal(i.initialize(),p);
});
test("unsupported Resource Timing omits optional fields without changing runtime initialization",async()=>{
 const py={};let ticks=0;
 const i=createPythonInitialization({indexURL,clock:{now:()=>++ticks},importLoader:async()=>({loadPyodide:async()=>py}),resourceEntries(){throw Error("blocked");}});
 assert.equal(await i.initialize(),py);assert.equal(i.state,"ready");assert.deepEqual(i.measurements,{pythonLoaderImportMs:1,pythonLoadPyodideMs:1,pythonInitializationTotalMs:2});
});
