// Local preview; snapshot is a private, version-bound Pyodide feature.
// Never enable on a different runtime or publish without parity/isolation tests.
import {createHash} from "node:crypto";
import {execFileSync} from "node:child_process";
import {cpSync,existsSync,mkdirSync,readFileSync,writeFileSync} from "node:fs";
import {gunzipSync} from "node:zlib";
import {dirname,join,resolve,sep} from "node:path";
import assert from "node:assert/strict";
const [parentArg,bootstrapArg,outArg]=process.argv.slice(2);
assert(parentArg&&bootstrapArg&&outArg,"Usage: node repack-python-bootstrap-preview.mjs VERIFIED_PARENT PRISTINE_GZIP NEW_OUTPUT");
const parent=resolve(parentArg),out=resolve(outArg);
assert(!existsSync(out)&&!out.startsWith(parent+sep));
const hash=bytes=>createHash("sha256").update(bytes).digest("hex");
const inventory=readFileSync(join(parent,"runtime-inventory.json"));
assert.equal(hash(inventory),"a48c881dd96ef1719653a09170f754b68936eee9bab12b079138a80a2db68e6e");
const verify=dir=>execFileSync(process.execPath,[join(import.meta.dirname,"verify-package.mjs"),dir],{stdio:"inherit"});
verify(parent);
const entries=JSON.parse(inventory);
const compressed=readFileSync(bootstrapArg);
assert.equal(hash(compressed),"9021b9b4da29fb7f3e7a7dd1d4a42b3c56fe596754b2ff92c81dddafd941d3c2","Only the captured trusted image may be used");
const raw=gunzipSync(compressed,{maxOutputLength:32*1024*1024});
assert.equal(hash(raw),"c8c2794a79daf2f030fac744f72c1f2edfb52b940052bd10c8cba7b937efd5f8");
mkdirSync(out);
for(const entry of entries){
  const dest=join(out,entry.path);mkdirSync(dirname(dest),{recursive:true});
  cpSync(join(parent,entry.path),dest,{errorOnExist:true,force:false});
}
const image="python-bootstrap."+hash(compressed).slice(0,16)+".gzip-bin";
const descriptor={path:"./"+image,rawBytes:raw.length,rawSha256:hash(raw),gzipBytes:compressed.length,gzipSha256:hash(compressed)};
const worker="bountyforge/worker.mjs";
const helper="bountyforge/python-bootstrap-image.mjs";
const source=readFileSync(join(import.meta.dirname,"host",worker),"utf8");
assert.equal(source.split("const packagedPythonBootstrap = null;").length,2);
writeFileSync(join(out,worker),source.replace("const packagedPythonBootstrap = null;","const packagedPythonBootstrap = "+JSON.stringify(descriptor)+";"));
cpSync(join(import.meta.dirname,"host",helper),join(out,helper));
writeFileSync(join(out,"bountyforge",image),compressed,{flag:"wx"});
for(const path of [worker,helper,"bountyforge/"+image]){
  const bytes=readFileSync(join(out,path));
  const entry=entries.find(e=>e.path===path);
  if(entry)Object.assign(entry,{size:bytes.length,sha256:hash(bytes)});
  else entries.push({path,size:bytes.length,sha256:hash(bytes)});
}
entries.sort((a,b)=>a.path.localeCompare(b.path));
const manifest=JSON.stringify(entries,null,2)+"\n";
writeFileSync(join(out,"runtime-inventory.json"),manifest,{flag:"wx"});
verify(out);
console.log(JSON.stringify({version:hash(manifest),descriptor}));
