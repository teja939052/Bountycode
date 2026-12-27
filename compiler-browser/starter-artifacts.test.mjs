import {test} from "node:test";
import assert from "node:assert/strict";
import {createHash,webcrypto} from "node:crypto";
import {loadStarterArtifact,decodeStarterClasses} from "./host/bountyforge/starter-artifact-loader.mjs";
import {stripWasmDebug} from "./strip-wasm-debug.mjs";
globalThis.crypto??=webcrypto;
const wasm=Uint8Array.from([0,97,115,109,1,0,0,0]);
const sha256=createHash("sha256").update(wasm).digest("hex");
const catalog=[{language:"c",source:"int main(){}",file:sha256+".wasm",size:8,sha256}];
const base=new URL("https://example.invalid/artifacts/");
test("exact match loads verified bytes, edits and other languages never fetch",async()=>{
  let calls=0;
  const fetcher=async url=>{calls++;assert.equal(url.href,base.href+catalog[0].file);return new Response(wasm);};
  assert.deepEqual(await loadStarterArtifact(catalog,"c",catalog[0].source,base,fetcher),wasm);
  assert.equal(await loadStarterArtifact(catalog,"c",catalog[0].source+" ",base,fetcher),null);
  assert.equal(await loadStarterArtifact(catalog,"cpp",catalog[0].source,base,fetcher),null);
  assert.equal(calls,1);
});
test("reject mismatched bytes, overlong response, invalid path, unavailable response",async()=>{
  for(const response of [new Response(new Uint8Array(8)),new Response(new Uint8Array(9)),new Response(new Uint8Array(7)),new Response(null,{status:404})]){
    assert.equal(await loadStarterArtifact(catalog,"c",catalog[0].source,base,async()=>response),null);
  }
  assert.equal(await loadStarterArtifact([{...catalog[0],file:"../bad.wasm"}],"c",catalog[0].source,base,async()=>assert.fail()),null);
  assert.equal(await loadStarterArtifact(catalog,"c",catalog[0].source,base,async()=>{throw Error("offline");}),null);
});
test("class files require bounded valid Java 21 headers and byte values",()=>{
  const valid=[[202,254,186,190,0,0,0,65,0,0]];
  const encode=x=>new TextEncoder().encode(JSON.stringify(x));
  assert.deepEqual(decodeStarterClasses(encode(valid)),valid);
  for(const invalid of [[],[[202,254,186,190,0,0,0,64,0,0]],[[...valid[0],256]],[...Array(257)].map(()=>valid[0])])assert.equal(decodeStarterClasses(encode(invalid)),null);
});
test("strip only named debug sections and retain other custom sections",()=>{
  const custom=name=>{const b=Buffer.from(name);return Buffer.concat([Buffer.from([0,b.length+2,b.length]),b,Buffer.from([42])]);};
  const keep=custom("target_features"),drop=custom(".debug_info");
  const program=Buffer.concat([wasm,keep,drop]);
  assert.deepEqual(stripWasmDebug(program),Buffer.concat([wasm,keep]));
});
