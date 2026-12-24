import {test} from "node:test";
import assert from "node:assert/strict";
import {gzipSync} from "node:zlib";
import {createHash} from "node:crypto";
import {loadVerifiedBootstrap} from "./host/bountyforge/python-bootstrap-image.mjs";
const sha=b=>createHash("sha256").update(b).digest("hex");
const raw=Buffer.from("pristine Python memory fixture");
const gzip=gzipSync(raw);
const descriptor={url:"https://runtime.invalid/image",rawBytes:raw.length,gzipBytes:gzip.length,rawSha256:sha(raw),gzipSha256:sha(gzip)};
test("accepts only exact compressed and decompressed bootstrap bytes",async()=>{
  assert.deepEqual(Buffer.from(await loadVerifiedBootstrap(descriptor,async()=>new Response(gzip))),raw);
  await assert.rejects(loadVerifiedBootstrap({...descriptor,gzipSha256:"0".repeat(64)},async()=>new Response(gzip)),/transfer hash/);
  await assert.rejects(loadVerifiedBootstrap({...descriptor,rawSha256:"0".repeat(64)},async()=>new Response(gzip)),/image hash/);
  await assert.rejects(loadVerifiedBootstrap({...descriptor,rawBytes:1},async()=>new Response(gzip)),/exceeds/);
  await assert.rejects(loadVerifiedBootstrap(descriptor,async()=>new Response(gzip.subarray(0,-1))),/length mismatch/);
});
