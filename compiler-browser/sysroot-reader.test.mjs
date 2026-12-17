import test from "node:test";
import assert from "node:assert/strict";
import {gzipSync} from "node:zlib";
import {createHash} from "node:crypto";
import {readSysroot} from "./sysroot-reader.mjs";
const raw=Buffer.from("sysroot fixture\n".repeat(1000)),compressed=gzipSync(raw);
const descriptor={rawBytes:raw.length,rawSha256:createHash("sha256").update(raw).digest("hex")};
test("round-trip is byte-identical",async()=>{const stages=[];assert.deepEqual(Buffer.from(await readSysroot(new Response(compressed),descriptor,s=>stages.push(s))),raw);assert.deepEqual(stages,["sysroot:gzip-decode","sysroot:gzip-verify"]);});
test("verified compressed transfer skips the expensive raw archive hash",async()=>{
 const transferSha256=createHash("sha256").update(compressed).digest("hex"),stages=[];
 const fast={...descriptor,transferBytes:compressed.length,transferSha256,transferVerified:true};
 assert.deepEqual(Buffer.from(await readSysroot(new Response(compressed),fast,s=>stages.push(s))),raw);
 assert.deepEqual(stages,["sysroot:gzip-transfer-verified","sysroot:gzip-decode"]);
});
test("rejects decoded size overflow",async()=>{await assert.rejects(readSysroot(new Response(compressed),{...descriptor,rawBytes:raw.length-1}),/exceeds manifest/);});
test("rejects short output",async()=>{await assert.rejects(readSysroot(new Response(compressed),{...descriptor,rawBytes:raw.length+1}),/differs from manifest/);});
test("rejects wrong digest",async()=>{await assert.rejects(readSysroot(new Response(compressed),{...descriptor,rawSha256:"0".repeat(64)}),/digest mismatch/);});
test("rejects invalid gzip",async()=>{await assert.rejects(readSysroot(new Response(new Uint8Array([1,2,3])),descriptor));});
test("rejects HTTP errors",async()=>{await assert.rejects(readSysroot(new Response(compressed,{status:404}),descriptor),/unavailable/);});
