// Join the two verified preview packages without overwriting either's changes.
import {readFileSync,writeFileSync,cpSync,existsSync,mkdirSync} from "node:fs";
import {resolve,join,dirname} from "node:path";
import {createHash} from "node:crypto";
import assert from "node:assert/strict";
const [starter,python,out]=process.argv.slice(2).map(x=>resolve(x));
assert(starter&&python&&out&&!existsSync(out)&&!out.startsWith(starter+"/")&&!out.startsWith(python+"/"));
const hash=b=>createHash("sha256").update(b).digest("hex");
function verified(root,version){
 const inventory=readFileSync(join(root,"runtime-inventory.json"));assert.equal(hash(inventory),version);
 const entries=JSON.parse(inventory);
 for(const e of entries){const b=readFileSync(join(root,e.path));assert.equal(b.length,e.size);assert.equal(hash(b),e.sha256);}
 return entries;
}
const entries=verified(starter,"d0bc5db462d82922cb236719bd86dba4a7294ffc77b61c8e205a1459cd2f8316");
const pythonEntries=verified(python,"a16da637984b750df3534cba418afaa85120fb5cc2bcc035740f660da31b049d");
cpSync(starter,out,{recursive:true,errorOnExist:true,force:false});
const pythonPaths=["bountyforge/worker.mjs","bountyforge/python-bootstrap-image.mjs",
 "bountyforge/python-bootstrap.9021b9b4da29fb7f.gzip-bin","bountyforge/python-wasm-module.mjs",
 "bountyforge/vendor/pyodide/pyodide.mjs"];
function put(path,bytes){
 mkdirSync(dirname(join(out,path)),{recursive:true});writeFileSync(join(out,path),bytes);
 const b=Buffer.from(bytes),e={path,size:b.length,sha256:hash(b)};
 const old=entries.find(x=>x.path===path);if(old)Object.assign(old,e);else entries.push(e);
}
for(const p of pythonPaths){assert(pythonEntries.some(e=>e.path===p));put(p,readFileSync(join(python,p)));}
const frame="bountyforge/frame.mjs";
let f=readFileSync(join(starter,frame),"utf8");
function once(a,b){assert.equal(f.split(a).length,2,a);f=f.replace(a,b);}
once("let pythonBootstrap;","let pythonBootstrap;\nlet pythonModule;");
once("snapshot:pythonBootstrap","snapshot:pythonBootstrap,module:pythonModule");
once("    pythonBootstrap = data.bytes;","    { pythonBootstrap = data.bytes; if(data.module instanceof WebAssembly.Module)pythonModule=data.module; }");
once("active=false;pythonBootstrap=undefined;","active=false;pythonBootstrap=undefined;pythonModule=undefined;");
once("          pythonBootstrap=undefined;","          pythonBootstrap=undefined;pythonModule=undefined;");
put(frame,f);
entries.sort((a,b)=>a.path.localeCompare(b.path));
const manifest=JSON.stringify(entries,null,2)+"\n";writeFileSync(join(out,"runtime-inventory.json"),manifest);
console.log(JSON.stringify({version:hash(manifest),changed:[frame,...pythonPaths,"runtime-inventory.json"]}));
