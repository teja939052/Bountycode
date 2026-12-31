import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";

// Exercise the actual generated compile/retry section with deterministic
// compiler doubles. The browser smoke also checks corrupted PCH with Clang.
const source=readFileSync(new URL("./browsercc-patch.mjs",import.meta.url),"utf8");
const start=source.indexOf('    const beforeCompilerDiagnostics = stderr;');
const end=source.indexOf('    stage("clang:compiled");',start);
assert.ok(start>=0 && end>start);
const block=source.slice(start,end+'    stage("clang:compiled");'.length);
const AsyncFunction=Object.getPrototypeOf(async function(){}).constructor;
const execute=new AsyncFunction("state", `
  let {clang,pch,stderr,compilerArgs,invocation,bountyForgePchCache,
       bountyForgePchBytes,stage,profile,makeClang,fileName,source,
       bountyForgeInstallSysroot,runtime,extraFiles}=state;
  ${block}
  return {exitCode,stderr,profile,bountyForgePchBytes,clang};
`);
function setup({first=1,retry=0,pch=true}={}) {
  const calls=[],cache=new Map([["key",{bytes:42}]]),profile={};
  const fresh={FS:{writeFile:(...args)=>calls.push(["write",...args])},callMain:args=>{calls.push(["retry",args]);return retry;}};
  const state={clang:{callMain:args=>{calls.push(["initial",args]);if(first instanceof Error)throw first;return first;}},
    pch:pch?{cacheKey:"key"}:null,stderr:"original diagnostic",compilerArgs:["pch-args"],invocation:{compilerArgs:["normal-args"]},
    bountyForgePchCache:cache,bountyForgePchBytes:42,stage:name=>calls.push(["stage",name]),profile,
    makeClang:async()=>fresh,fileName:"main.cpp",source:"int main(){}",bountyForgeInstallSysroot:()=>calls.push(["sysroot"]),runtime:{sysroot:{}},extraFiles:undefined};
  return {state,calls,cache,fresh};
}
for(const first of [1,new Error("invalid PCH")]) test(`bad PCH (${typeof first}) retries with a fresh compiler`,async()=>{
  const {state,calls,cache,fresh}=setup({first});const out=await execute(state);
  assert.equal(out.exitCode,0);assert.equal(out.clang,fresh);assert.equal(out.stderr,"original diagnostic");
  assert.equal(out.profile.pchFallback,1);assert.equal(out.bountyForgePchBytes,0);assert.equal(cache.size,0);
  assert.deepEqual(calls.find(x=>x[0]==="retry"),["retry",["normal-args"]]);
  assert.ok(calls.some(x=>x[0]==="sysroot"));
});
test("successful PCH compile does not retry or evict",async()=>{
  const {state,calls,cache}=setup({first:0});const out=await execute(state);
  assert.equal(out.exitCode,0);assert.equal(cache.size,1);assert.equal(out.profile.pchFallback,undefined);
  assert.equal(calls.some(x=>x[0]==="retry"),false);
});
test("compiler error without a PCH remains an error",async()=>{
  const {state,calls}=setup({first:1,pch:false});const out=await execute(state);
  assert.equal(out.exitCode,1);assert.equal(calls.some(x=>x[0]==="retry"),false);
});
