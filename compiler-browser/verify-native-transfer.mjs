import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {readFileSync} from "node:fs";
import {join} from "node:path";
import {readSysroot} from "./sysroot-reader.mjs";

const host = join(process.argv[2], "bountyforge");
const manifest = JSON.parse(readFileSync(join(host,"runtime-chunks.json")));
assert.equal(manifest.version,2);
const ccSource = readFileSync(join(host,"vendor/browsercc/dist/index.js"),"utf8");
const sysrootMatch = ccSource.match(/^const BOUNTYFORGE_SYSROOT = (.+);$/m);
assert.ok(sysrootMatch,"BrowserCC sysroot descriptor missing");
const sysroot = JSON.parse(sysrootMatch[1]);
let compressed;
if (Array.isArray(sysroot.chunks) && sysroot.chunks.length) {
  const pieces = sysroot.chunks.map((chunk, index) => {
    assert.match(chunk.file,/^sysroot-[a-f0-9]+-[0-9]+of[0-9]+-[a-f0-9]+\.gzip\.bin$/);
    const bytes = readFileSync(join(host,"vendor/browsercc/dist",chunk.file));
    assert.equal(bytes.length,chunk.bytes,"sysroot chunk length "+(index+1));
    assert.equal(createHash("sha256").update(bytes).digest("hex"),chunk.sha256,"sysroot chunk hash "+(index+1));
    return bytes;
  });
  compressed = Buffer.concat(pieces);
} else {
  assert.equal(typeof sysroot.file,"string");
  compressed = readFileSync(join(host,"vendor/browsercc/dist",sysroot.file));
}
assert.equal(compressed.length,sysroot.transferBytes,"sysroot transfer length");
assert.equal(createHash("sha256").update(compressed).digest("hex"),sysroot.transferSha256,"sysroot transfer hash");
const sysrootBytes = await readSysroot(new Response(compressed),sysroot);
assert.equal(sysrootBytes.byteLength,sysroot.rawBytes);
assert.equal(createHash("sha256").update(new Uint8Array(sysrootBytes)).digest("hex"),sysroot.rawSha256,"sysroot archive hash");
console.log("PASS sysroot transfer",sysroot.rawBytes,"raw bytes",compressed.length,"compressed bytes",sysroot.chunks?.length||1,"parallel pieces");
for (const name of ["clang","lld"]) {
  const asset = manifest.assets.find(a => a.asset === "vendor/browsercc/dist/"+name+".wasm");
  const digest = createHash("sha256");
  let size = 0;
  for (const chunk of asset.chunks) {
    const bytes = readFileSync(join(host,chunk.path));
    assert.equal(bytes.length,chunk.gzipSize);
    assert.equal(createHash("sha256").update(bytes).digest("hex"),chunk.gzipSha256);
    const descriptor = {rawBytes:chunk.size,rawSha256:chunk.sha256};
    const decoded = await readSysroot(new Response(bytes),descriptor);
    digest.update(new Uint8Array(decoded));
    size += decoded.byteLength;
    await assert.rejects(readSysroot(new Response(bytes.subarray(0,bytes.length-8)),descriptor));
  }
  assert.equal(size,asset.size);
  assert.equal(digest.digest("hex"),asset.sha256);
  console.log("PASS",name,size,"bytes reconstructed, truncated chunks rejected");
}
