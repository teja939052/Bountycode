import assert from "node:assert/strict";
import {createModuleResolver} from "./module-handoff.mjs";
// Module exporting one mutable memory page. The module itself is immutable.
const bytes=Uint8Array.from([0,97,115,109,1,0,0,0,5,3,1,0,1,7,10,1,6,109,101,109,111,114,121,2,0]);
const module=await WebAssembly.compile(bytes);
const cloned=structuredClone(module);
let compiles=0;
const observations=[];
const resolveModule=createModuleResolver([["known.wasm",cloned]],async(_name,input)=>{
  compiles++;
  return WebAssembly.compile(input);
},counts=>observations.push(counts));
const hit=await resolveModule("known.wasm",bytes);
assert.equal(hit,cloned);
assert.equal(compiles,0);
const a=await WebAssembly.instantiate(hit), b=await WebAssembly.instantiate(hit);
new Uint8Array(a.exports.memory.buffer)[0]=42;
assert.equal(new Uint8Array(b.exports.memory.buffer)[0],0,"Instances must not share mutable memory");
const miss=await resolveModule("other.wasm",bytes);
assert.ok(miss instanceof WebAssembly.Module);
assert.equal(compiles,1);
assert.deepEqual(observations,[{hits:1,misses:0},{hits:1,misses:1}]);
await assert.rejects(()=>resolveModule("invalid.wasm",new Uint8Array([1,2,3])));
console.log("PASS immutable module hit, fresh instance memory isolation, fallback and invalid module rejection");
