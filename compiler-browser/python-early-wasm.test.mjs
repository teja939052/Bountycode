import {test} from "node:test";
import assert from "node:assert/strict";
import {createHash,webcrypto} from "node:crypto";
import {gzipSync} from "node:zlib";
import {compileVerifiedPythonWasm} from "./host/bountyforge/python-wasm-module.mjs";
import {loadVerifiedBootstrap} from "./host/bountyforge/python-bootstrap-stream.mjs";
globalThis.crypto??=webcrypto;
const hash=b=>createHash("sha256").update(b).digest("hex");
const wasm=new Uint8Array([0,97,115,109,1,0,0,0]);
test("compile a bounded module and retain only matching verified artifact",async()=>{
  const descriptor={size:wasm.length,sha256:hash(wasm)};
  const module=await compileVerifiedPythonWasm("test",descriptor,async()=>new Response(wasm));
  assert(module instanceof WebAssembly.Module);
  assert(await WebAssembly.instantiate(module) instanceof WebAssembly.Instance);
  for(const bytes of [new Uint8Array(9),new Uint8Array(7),new Uint8Array(8)])
    await assert.rejects(compileVerifiedPythonWasm("test",descriptor,async()=>new Response(bytes)));
  await assert.rejects(compileVerifiedPythonWasm("test",{...descriptor,sha256:"0".repeat(64)},async()=>new Response(wasm)),/integrity/);
});
test("snapshot streaming validates both compressed and decoded bytes",async()=>{
  const raw=Buffer.from("pristine data".repeat(1000)),gzip=gzipSync(raw);
  const descriptor={url:"test",rawBytes:raw.length,gzipBytes:gzip.length,rawSha256:hash(raw),gzipSha256:hash(gzip)};
  const load=d=>loadVerifiedBootstrap(d,async()=>new Response(gzip));
  assert.deepEqual(Buffer.from(await load(descriptor)),raw);
  await assert.rejects(load({...descriptor,gzipSha256:"0".repeat(64)}),/transfer hash/);
  await assert.rejects(load({...descriptor,rawSha256:"0".repeat(64)}),/image hash/);
  await assert.rejects(load({...descriptor,rawBytes:raw.length-1}),/exceeds/);
  await assert.rejects(load({...descriptor,gzipBytes:gzip.length-1}),/exceeds/);
});
