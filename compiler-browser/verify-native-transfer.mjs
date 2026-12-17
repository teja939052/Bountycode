import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {readFileSync} from "node:fs";
import {join} from "node:path";
import {readSysroot} from "./sysroot-reader.mjs";

const host = join(process.argv[2], "bountyforge");
const manifest = JSON.parse(readFileSync(join(host,"runtime-chunks.json")));
assert.equal(manifest.version,2);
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
