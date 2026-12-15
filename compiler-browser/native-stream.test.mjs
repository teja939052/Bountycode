import {test} from "node:test";
import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {verifiedNativeResponse} from "./host/bountyforge/native-stream.mjs";
import {createSysrootInstaller} from "./sysroot-index.mjs";
const hash=async b=>createHash("sha256").update(b).digest("hex");
const wasm=new Uint8Array([0,97,115,109,1,0,0,0]);
const chunks=[wasm.slice(0,4),wasm.slice(4)];
const asset={size:wasm.length,sha256:await hash(wasm),chunks:await Promise.all(chunks.map(async b=>({size:b.length,sha256:await hash(b)})))};
test("verified ordered chunks compile even when second arrives first",async()=>{
 let finishFirst;
 const first=new Promise(r=>finishFirst=r);
 const response=verifiedNativeResponse({asset,digest:hash,loadChunk:async(_,i)=>i===0?first:chunks[1]});
 const compiled=WebAssembly.compileStreaming(response);
 finishFirst(chunks[0]);
 assert.ok(await compiled instanceof WebAssembly.Module);
});
test("bad chunk and bad full digest reject streaming compilation",async()=>{
 await assert.rejects(WebAssembly.compileStreaming(verifiedNativeResponse({asset,digest:hash,loadChunk:async(_,i)=>i===0?new Uint8Array(4):chunks[i]})));
 await assert.rejects(WebAssembly.compileStreaming(verifiedNativeResponse({asset:{...asset,sha256:"0".repeat(64)},digest:hash,loadChunk:async(_,i)=>chunks[i]})));
});
test("full verification precedes cache publication",async()=>{
 let writes=0;
 const response=verifiedNativeResponse({asset,digest:hash,loadChunk:async(_,i)=>chunks[i],onVerified:()=>writes++});
 assert.deepEqual(new Uint8Array(await response.arrayBuffer()),wasm);
 assert.equal(writes,1);
});
function tar(){
 const a=new Uint8Array(2048),encode=new TextEncoder();
 a.set(encode.encode("include/test.h"),0);
 a.set(encode.encode("00000000003"),124);
 a.set([7,8,9],512);
 return a.buffer;
}
test("fresh sysroots preserve archive bytes and never share file buffers",()=>{
 const install=createSysrootInstaller(()=>assert.fail("fallback"));
 const archive=tar(),received=[];
 const make=()=>({FS:{analyzePath:()=>({exists:false}),mkdirTree:()=>{},writeFile:(n,b)=>{assert.equal(n,"include/test.h");received.push(b);}}});
 install(make(),archive);received[0][0]=99;install(make(),archive);
 assert.deepEqual(received[1],new Uint8Array([7,8,9]));
 assert.equal(new Uint8Array(archive)[512],7);
});
test("extra files retain upstream installer path",()=>{
 let calls=0;const install=createSysrootInstaller(()=>calls++);
 install({},tar(),{"file.h":"test"});assert.equal(calls,1);
});
