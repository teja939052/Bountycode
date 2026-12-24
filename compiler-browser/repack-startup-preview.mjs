// Create a cold-start experiment from the exact Java draft preview. Native
// link-only sysroot and asynchronous cache persistence; Java SDK overlap.
// No runtime executable or compiler binary changes and no publication.
import {createHash} from "node:crypto";
import {execFileSync} from "node:child_process";
import {cpSync,existsSync,mkdirSync,readFileSync,writeFileSync} from "node:fs";
import {dirname,join,resolve,sep} from "node:path";
import assert from "node:assert/strict";
import {patchStartupBrowserCc} from "./browsercc-startup-patch.mjs";
const [parentArg,outArg]=process.argv.slice(2);
assert(parentArg&&outArg,"Usage: node repack-startup-preview.mjs VERIFIED_PARENT NEW_OUTPUT");
const parent=resolve(parentArg),out=resolve(outArg);
assert(!existsSync(out)&&!out.startsWith(parent+sep),"Output must be a new directory outside parent");
const hash=bytes=>createHash("sha256").update(bytes).digest("hex");
const inventory=readFileSync(join(parent,"runtime-inventory.json"));
assert.equal(hash(inventory),"a48c881dd96ef1719653a09170f754b68936eee9bab12b079138a80a2db68e6e");
const verify=dir=>execFileSync(process.execPath,[join(import.meta.dirname,"verify-package.mjs"),dir],{stdio:"inherit"});
verify(parent);
const entries=JSON.parse(inventory);
const chunkManifest=JSON.parse(readFileSync(join(parent,"bountyforge/runtime-chunks.json")));
const hashes=Object.fromEntries(chunkManifest.assets.filter(a=>/\/(clang|lld)\.wasm$/.test(a.asset)).map(a=>[a.asset.split("/").pop(),a.sha256]));
const native="bountyforge/vendor/browsercc/dist/index.js";
const java=entries.find(e=>/^ristretto\/bountyforge\/teavm-[a-f0-9]{64}\/worker\.mjs$/.test(e.path))?.path;
assert(java);
mkdirSync(out);
for(const entry of entries){
  const dest=join(out,entry.path);
  mkdirSync(dirname(dest),{recursive:true});
  cpSync(join(parent,entry.path),dest,{errorOnExist:true,force:false});
}
// No dynamic PCH build on the critical cold-start path.
patchStartupBrowserCc(join(out,native),{refreshModuleHashes:hashes,enablePch:false,lldLibOnly:true});
cpSync(join(import.meta.dirname,"alternatives/teavm-compile-worker.mjs"),join(out,java));
for(const path of [native,java]){
  const entry=entries.find(e=>e.path===path);
  const bytes=readFileSync(join(out,path));
  entry.size=bytes.length;entry.sha256=hash(bytes);
}
const manifest=JSON.stringify(entries,null,2)+"\n";
writeFileSync(join(out,"runtime-inventory.json"),manifest,{flag:"wx"});
verify(out);
console.log(JSON.stringify({version:hash(manifest),changed:[native,java,"runtime-inventory.json"]}));
