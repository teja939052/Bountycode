// Offline comparison only. It never changes a runtime package or its manifest.
import {readFileSync,writeFileSync} from "node:fs";
import {createHash} from "node:crypto";
import {gzipSync,gunzipSync,brotliCompressSync,brotliDecompressSync,constants} from "node:zlib";
import {performance} from "node:perf_hooks";
import assert from "node:assert/strict";
const [input, expectedRawSha256, output] = process.argv.slice(2);
if (!input || !/^[a-f0-9]{64}$/.test(expectedRawSha256 || "")) throw Error("Usage: node sysroot-compression-report.mjs VERIFIED_SYSROOT_GZIP RAW_SHA256 [NEW_BROTLI_OUTPUT]");
const gzip=readFileSync(input);
const raw=gunzipSync(gzip,{maxOutputLength:256*1024*1024});
const sha=bytes=>createHash("sha256").update(bytes).digest("hex");
assert.equal(sha(raw),expectedRawSha256,"Decoded sysroot digest mismatch");
const measurements=[];
for(const [format,quality] of [["gzip",6],["gzip",9],["brotli",5],["brotli",9]]){
  const start=performance.now();
  const bytes=format === "gzip" ? gzipSync(raw,{level:quality}) : brotliCompressSync(raw,{params:{[constants.BROTLI_PARAM_QUALITY]:quality}});
  const compressionMs=performance.now()-start;
  const decodeStart=performance.now();
  const decoded=format === "gzip" ? gunzipSync(bytes) : brotliDecompressSync(bytes);
  const decompressionMs=performance.now()-decodeStart;
  assert.ok(decoded.equals(raw),`${format} ${quality} roundtrip mismatch`);
  measurements.push({format,quality,bytes:bytes.length,sha256:sha(bytes),compressionMs:Math.round(compressionMs),decompressionMs:Math.round(decompressionMs)});
  if(output && format === "brotli" && quality === 9) writeFileSync(output,bytes,{flag:"wx"});
}
console.log(JSON.stringify({rawBytes:raw.length,rawSha256:expectedRawSha256,inputGzipBytes:gzip.length,measurements},null,2));
