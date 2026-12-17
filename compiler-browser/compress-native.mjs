// Repackage a verified host without rebuilding any compiler or editing the input.
import {execFileSync} from "node:child_process";
import {createHash} from "node:crypto";
import {mkdirSync, readFileSync, writeFileSync} from "node:fs";
import {dirname, join, resolve} from "node:path";
import {gzipSync, gunzipSync} from "node:zlib";
import assert from "node:assert/strict";
const [input, output] = process.argv.slice(2);
if (!input || !output) throw Error("Usage: node compress-native.mjs INPUT NEW_OUTPUT");
const verify = dir => execFileSync(process.execPath, [join(import.meta.dirname,"verify-package.mjs"),dir], {stdio:"inherit"});
verify(input);
mkdirSync(output);
const hash = bytes => createHash("sha256").update(bytes).digest("hex");
const inventory = JSON.parse(readFileSync(join(input,"runtime-inventory.json")));
const manifestPath = "bountyforge/runtime-chunks.json";
const manifest = JSON.parse(readFileSync(join(input,manifestPath)));
assert.equal(manifest.version,1);
const workerSource=readFileSync(new URL("./host/bountyforge/worker.mjs",import.meta.url),"utf8");
for(const path of ["bountyforge/native-stream.mjs","bountyforge/vendor/browsercc/dist/bountyforge-sysroot-index.mjs"]){
  assert(inventory.some(e=>e.path===path),"Rebuild the host bridge with the current source before compression; missing "+path);
}
const chunks = new Map();
for (const asset of manifest.assets.filter(a => /\/(clang|lld)\.wasm$/.test(a.asset))) {
  const digest = createHash("sha256");
  let transferred = 0;
  for (const chunk of asset.chunks) {
    const path = "bountyforge/" + chunk.path;
    assert(inventory.some(e => e.path === path && e.sha256 === chunk.sha256 && e.size === chunk.size));
    const raw = readFileSync(join(input,path));
    digest.update(raw);
    const packed = gzipSync(raw,{level: 6});
    assert(gunzipSync(packed).equals(raw) && packed.length < raw.length);
    chunk.gzipSize = packed.length;
    chunk.gzipSha256 = hash(packed);
    chunk.path += "." + chunk.gzipSha256.slice(0,16) + ".gzip-bin";
    transferred += packed.length;
    chunks.set(path,{path:"bountyforge/"+chunk.path,packed});
  }
  assert.equal(digest.digest("hex"),asset.sha256);
  console.log(asset.asset,asset.size,"->",transferred);
}
assert(chunks.size > 0);
manifest.version = 2;
for (const entry of inventory) {
  const chunk = chunks.get(entry.path);
  let bytes;
  if (chunk) { entry.path = chunk.path; bytes = chunk.packed; }
  else if (entry.path === manifestPath) bytes = Buffer.from(JSON.stringify(manifest,null,2));
  else if (entry.path === "bountyforge/worker.mjs") bytes = Buffer.from(workerSource);
  else {
    bytes = readFileSync(join(input,entry.path));
    assert.equal(hash(bytes),entry.sha256);
  }
  const file = resolve(output,entry.path);
  mkdirSync(dirname(file),{recursive:true});
  writeFileSync(file,bytes,{flag:"wx"});
  entry.size = bytes.length;
  entry.sha256 = hash(bytes);
}
writeFileSync(join(output,"runtime-inventory.json"),JSON.stringify(inventory,null,2),{flag:"wx"});
verify(output);
