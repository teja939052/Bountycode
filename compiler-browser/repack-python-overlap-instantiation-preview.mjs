// Opt-in: instantiate the checked Pyodide module concurrently with the
// pristine image decode, then restore only after its full verification.
import {readFileSync,writeFileSync,cpSync,existsSync} from "node:fs";
import {resolve,join} from "node:path";
import {createHash} from "node:crypto";
import assert from "node:assert/strict";
const [parent,out]=process.argv.slice(2).map(x=>resolve(x));
assert(parent&&out&&!existsSync(out)&&!out.startsWith(parent+"/"));
const hash=b=>createHash("sha256").update(b).digest("hex");
const input=readFileSync(join(parent,"runtime-inventory.json"));
assert.equal(hash(input),"3e578b894f0f083f9f0f13bf4ca490047ea198c8a7673fb7f41f74f46cb468ee");
const entries=JSON.parse(input);
for(const e of entries){const bytes=readFileSync(join(parent,e.path));assert.equal(bytes.length,e.size);assert.equal(hash(bytes),e.sha256);}
cpSync(parent,out,{recursive:true,errorOnExist:true,force:false});
function put(path,s){writeFileSync(join(out,path),s);const e=entries.find(e=>e.path===path);Object.assign(e,{size:Buffer.byteLength(s),sha256:hash(s)});}
function once(s,a,b){assert.equal(s.split(a).length,2,a);return s.replace(a,b);}
const loader="bountyforge/vendor/pyodide/pyodide.mjs",worker="bountyforge/worker.mjs";
const original=readFileSync(join(parent,loader),"utf8");
const old="let i;if(e._loadSnapshot){let f=await e._loadSnapshot;ArrayBuffer.isView(f)?i=f:i=new Uint8Array(f),a.noInitialRun=!0,a.INITIAL_MEMORY=i.length}let c=await _createPyodideModule(a);";
const replacement=`let i,pendingSnapshot;
if(e._loadSnapshot){
  if(e._bountyforgeSnapshotSize===20971664){
    pendingSnapshot=Promise.resolve(e._loadSnapshot);void pendingSnapshot.catch(()=>{});
    a.noInitialRun=!0;a.INITIAL_MEMORY=e._bountyforgeSnapshotSize;
  }else{
    let f=await e._loadSnapshot;ArrayBuffer.isView(f)?i=f:i=new Uint8Array(f),a.noInitialRun=!0,a.INITIAL_MEMORY=i.length
  }
}
let c=await _createPyodideModule(a);
if(pendingSnapshot){let f=await pendingSnapshot;i=ArrayBuffer.isView(f)?f:new Uint8Array(f);if(i.byteLength!==e._bountyforgeSnapshotSize)throw Error("Pristine snapshot size mismatch");}`;
put(loader,once(original,old,replacement));
let w=readFileSync(join(parent,worker),"utf8");
w=once(w,"_loadSnapshot:pristine,_bountyforgeModule:modulePromise","_loadSnapshot:pristine,_bountyforgeSnapshotSize:packagedPythonBootstrap.rawBytes,_bountyforgeModule:modulePromise");
put(worker,w);
const manifest=JSON.stringify(entries,null,2)+"\n";writeFileSync(join(out,"runtime-inventory.json"),manifest);console.log(hash(manifest));
