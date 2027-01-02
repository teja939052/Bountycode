import assert from "node:assert/strict";
import test from "node:test";
import {createEarlyModulePreparation} from "./early-modules.mjs";
import {createHash} from "node:crypto";
const bytes=Uint8Array.from([0,97,115,109,1,0,0,0,5,3,1,0,1,7,10,1,6,109,101,109,111,114,121,2,0]);
const digest=createHash("sha256").update(bytes).digest("hex");
const tick=()=>new Promise(resolve=>setImmediate(resolve));
test("compiles each verified WASM asset while other runtime assets are still arriving",async()=>{
  let finish, started=0, now=0;
  const done=new Promise(resolve=>finish=resolve);
  const module=await WebAssembly.compile(bytes);
  const prep=createEarlyModulePreparation(async(name,input,d)=>{started++;assert.equal(name,"runner.wasm");assert.equal(input,bytes);assert.equal(d,digest);await done;return module;},()=>now);
  prep.add("runner.wasm",bytes,digest);
  prep.add("jdk.zip",bytes,digest);
  prep.add("bad.wasm",bytes,"invalid");
  prep.add("runner.wasm",bytes,digest);
  await tick();assert.equal(started,1);
  finish();await tick();now=100;
  const result=await prep.finish();
  assert.equal(result.readyBeforeWait,1);
  assert.equal(result.entries.length,1);
  assert.deepEqual(result.entries[0],["runner.wasm",module]);
  assert.equal(result.waitMs,0);assert.equal(result.failed,0);
  // A shared compiled module creates independent memories, never shared guests.
  const a=await WebAssembly.instantiate(module),b=await WebAssembly.instantiate(structuredClone(module));
  new Uint8Array(a.exports.memory.buffer)[0]=42;
  assert.equal(new Uint8Array(b.exports.memory.buffer)[0],0);
  prep.add("late.wasm",bytes,digest);await tick();assert.equal(started,1);
});
test("compile rejection/malformed result is optional; retains no failed module",async()=>{
  const prep=createEarlyModulePreparation(async(name)=>{if(name==="bad.wasm")throw Error("compile failure");return null;});
  prep.add("bad.wasm",bytes,digest);prep.add("wrong.wasm",bytes,digest);
  const result=await prep.finish();
  assert.equal(result.failed,2);assert.deepEqual(result.entries,[]);
});
test("bounds retained modules and waits for in-flight work",async()=>{
  const module=await WebAssembly.compile(bytes);
  let resolve, count=0;
  const deferred=new Promise(r=>resolve=r);
  const prep=createEarlyModulePreparation(async()=>{count++;await deferred;return module;});
  for(let i=0;i<50;i++)prep.add(i+".wasm",bytes,digest);
  const task=prep.finish();
  let complete=false;task.then(()=>complete=true);
  await tick();assert.equal(count,32);assert.equal(complete,false);
  resolve();const r=await task;assert.equal(r.entries.length,32);assert.equal(r.readyBeforeWait,0);
});
