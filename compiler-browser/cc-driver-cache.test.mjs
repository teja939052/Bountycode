import {test} from "node:test";
import assert from "node:assert/strict";
import {createDriverInvocationCache} from "./host/bountyforge/cc-driver-cache.mjs";
const c=["-std=c17","-O0","-Wl,--max-memory=67108864"];
const cpp=["-std=c++17","-O0","-fno-exceptions","-Wl,--max-memory=67108864"];
const plan=()=>({compilerArgs:["-cc1","main.c"],linkerArgs:["main.o"],compilerArtifact:"main.o",linerArtifact:"a.wasm"});
test("fixed C and C++ driver profiles cache independently",async()=>{
 const cache=createDriverInvocationCache();let calls=0;
 const load=async()=>{calls++;return plan()};
 assert.equal((await cache.get("main.c",c,load)).hit,false);
 assert.equal((await cache.get("main.c",c,load)).hit,true);
 assert.equal((await cache.get("main.cpp",cpp,load)).hit,false);
 assert.equal((await cache.get("main.cpp",cpp,load)).hit,true);
 assert.equal(calls,2);
});
test("returned argument arrays cannot mutate cached plans",async()=>{
 const cache=createDriverInvocationCache();
 const first=await cache.get("main.c",c,plan);
 first.invocation.compilerArgs[0]="changed";
 assert.deepEqual((await cache.get("main.c",c,plan)).invocation,plan());
});
test("custom flags, file names and extra files bypass caching",async()=>{
 const cache=createDriverInvocationCache();
 for(const [file,flags,allowed] of [["other.c",c,true],["main.c",["-O2"],true],["main.c",c,false]]) {
   assert.equal((await cache.get(file,flags,plan,allowed)).hit,false);
   assert.equal((await cache.get(file,flags,plan,allowed)).hit,false);
 }
});
test("driver failure or invalid invocation cannot poison later requests",async()=>{
 const cache=createDriverInvocationCache();
 await assert.rejects(cache.get("main.c",c,()=>{throw Error("failed")}),/failed/);
 await assert.rejects(cache.get("main.c",c,()=>({})),/Invalid/);
 assert.equal((await cache.get("main.c",c,plan)).hit,false);
 assert.equal((await cache.get("main.c",c,plan)).hit,true);
});
