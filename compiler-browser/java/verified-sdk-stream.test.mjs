import {test} from "node:test";
import assert from "node:assert/strict";
import {createHash,webcrypto} from "node:crypto";
import {gzipSync} from "node:zlib";
import {loadVerifiedSdk,visitSdkArchive} from "./verified-sdk-stream.mjs";
globalThis.crypto??=webcrypto;
const hash=b=>createHash("sha256").update(b).digest("hex");
function record(name,bytes=Buffer.from([0xca,0xfe,0xba,0xbe,0,0,0,65,1,2,3])){
 const n=Buffer.from(name),head=Buffer.alloc(2),size=Buffer.alloc(4);head.writeUInt16BE(n.length);size.writeUInt32BE(bytes.length);
 return Buffer.concat([head,n,size,bytes]);
}
test("SDK parser preserves exact class names, order, bytes and independent arrays",()=>{
 const raw=Buffer.concat([record("module-info.class"),record("java/lang/Object.class")]);
 const saved=Buffer.from(raw),found=[];
 visitSdkArchive(raw,2,(name,data)=>{found.push([name,Array.from(data)]);data.fill(0);});
 assert.deepEqual(raw,saved);
 assert.deepEqual(found.map(x=>x[0]),["module-info.class","java/lang/Object.class"]);
 assert.deepEqual(found[0][1],[-54,-2,-70,-66,0,0,0,65,1,2,3]);
});
test("reject malformed name, duplicate, truncated, wrong bytecode version and count",()=>{
 const good=record("A.class"),bad=record("A.class",Buffer.from([0xca,0xfe,0xba,0xbe,0,0,0,64]));
 for(const raw of [good.subarray(0,-1),record("../A.class"),bad,Buffer.concat([good,good])]) assert.throws(()=>visitSdkArchive(raw,2,()=>{}));
 assert.throws(()=>visitSdkArchive(good,2,()=>{}),/count/);
});
test("verify both archive digests and strict byte limits before use",async()=>{
 const bytes=record("A.class"),gzip=gzipSync(bytes);
 const desc={encodedSize:gzip.length,encodedHash:hash(gzip),rawSize:bytes.length,rawHash:hash(bytes)};
 const fetcher=async()=>new Response(gzip);
 assert.deepEqual(Buffer.from(await loadVerifiedSdk("sdk",desc,fetcher)),bytes);
 for(const d of [{...desc,rawHash:"0".repeat(64)},{...desc,encodedHash:"0".repeat(64)},{...desc,rawSize:bytes.length-1},{...desc,encodedSize:gzip.length-1}])
  await assert.rejects(loadVerifiedSdk("sdk",d,fetcher));
});
