// Experimental native preview only. The parent is the tested Java draft package;
// every inherited asset is preserved byte-for-byte. No upload or default change.
import {createHash} from "node:crypto";
import {execFileSync} from "node:child_process";
import {cpSync,existsSync,mkdirSync,readFileSync,writeFileSync} from "node:fs";
import {dirname,join,resolve,sep} from "node:path";
import assert from "node:assert/strict";
import {patchBrowserCc} from "./browsercc-patch.mjs";

const [parentArg,outArg]=process.argv.slice(2);
assert(parentArg&&outArg,"Usage: node repack-native-cold-preview.mjs VERIFIED_PARENT NEW_OUTPUT");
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
const path="bountyforge/vendor/browsercc/dist/index.js";
mkdirSync(out);
for(const entry of entries){
  const dest=join(out,entry.path);
  mkdirSync(dirname(dest),{recursive:true});
  cpSync(join(parent,entry.path),dest,{errorOnExist:true,force:false});
}
patchBrowserCc(join(out,path),{refreshModuleHashes:hashes,enablePch:true,lldLibOnly:true});
const entry=entries.find(e=>e.path===path);
const bytes=readFileSync(join(out,path));
entry.size=bytes.length;entry.sha256=hash(bytes);
const manifest=JSON.stringify(entries,null,2)+"\n";
assert.equal(hash(manifest),"93c6b978ba932b09f0e4466141be9896b5eb17c0b9c15790764ca0a94743ecb6");
writeFileSync(join(out,"runtime-inventory.json"),manifest,{flag:"wx"});
verify(out);
console.log(JSON.stringify({version:hash(manifest),changed:[path,"runtime-inventory.json"]}));
