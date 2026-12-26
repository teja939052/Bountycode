// New isolated preview; overlap verified Wasm compile with pristine snapshot
// decoding, then share only pre-guest compiled immutable modules.
import {readFileSync,writeFileSync,cpSync,existsSync} from "node:fs";
import {resolve,join} from "node:path";
import {createHash} from "node:crypto";
import assert from "node:assert/strict";
const [parent,out]=process.argv.slice(2).map(x=>resolve(x));
assert(parent&&out&&!existsSync(out)&&!out.startsWith(parent+"/"));
const hash=b=>createHash("sha256").update(b).digest("hex");
const input=readFileSync(join(parent,"runtime-inventory.json"));
assert.equal(hash(input),"5acd30ccfe7ca9e580245d84cebb9b20890b28801ade10c14f2add25f769d01c");
const entries=JSON.parse(input);
for(const e of entries){const b=readFileSync(join(parent,e.path));assert.equal(b.length,e.size);assert.equal(hash(b),e.sha256);}
cpSync(parent,out,{recursive:true,errorOnExist:true,force:false});
function put(path,bytes){
  writeFileSync(join(out,path),bytes);
  const b=Buffer.from(bytes),e={path,size:b.length,sha256:hash(b)};
  const old=entries.find(x=>x.path===path);if(old)Object.assign(old,e);else entries.push(e);
}
function once(s,a,b){assert.equal(s.split(a).length,2,a);return s.replace(a,b);}
const worker="bountyforge/worker.mjs",frame="bountyforge/frame.mjs",loader="bountyforge/vendor/pyodide/pyodide.mjs";
const wasm=entries.find(e=>e.path==="bountyforge/vendor/pyodide/pyodide.asm.wasm");
let w=readFileSync(join(parent,worker),"utf8");
w=once(w,"let verifiedPackagedImage;",`let verifiedPackagedImage;
let verifiedModule;
let reusedPythonModule=false;
const pythonWasmDescriptor=${JSON.stringify({size:wasm.size,sha256:wasm.sha256})};`);
w=once(w,"function preparePython(snapshot, capture = false) {","function preparePython(snapshot, capture = false, module) {");
w=once(w,"    const {loadPyodide}=await import",`    // Compilation begins before parsing glue and decoding the snapshot.
    reusedPythonModule=module instanceof WebAssembly.Module;
    const modulePromise=reusedPythonModule?Promise.resolve(module):
      import("./python-wasm-module.mjs").then(({compileVerifiedPythonWasm})=>
        compileVerifiedPythonWasm(new URL("./vendor/pyodide/pyodide.asm.wasm",import.meta.url),pythonWasmDescriptor));
    void modulePromise.catch(()=>{});
    const {loadPyodide}=await import`);
w=once(w,"const py=await loadPyodide({indexURL,_loadSnapshot:pristine});","const failure=modulePromise.then(()=>new Promise(()=>{}));\n        const py=await Promise.race([loadPyodide({indexURL,_loadSnapshot:pristine,_bountyforgeModule:modulePromise}),failure]);\n        verifiedModule=await modulePromise;");
w=once(w,"    return loadPyodide({indexURL,...(capture?{_makeSnapshot:true}:{})});","    // Do not fall back to an unverified Wasm download if its digest failed.\n    await modulePromise;\n    return loadPyodide({indexURL,_bountyforgeModule:modulePromise,...(capture?{_makeSnapshot:true}:{})});");
w=once(w,"self.onmessage = async ({data:{type,language,code,stdin,snapshot,capture}})","self.onmessage = async ({data:{type,language,code,stdin,snapshot,capture,module}})");
w=once(w,"const py = await preparePython(snapshot,capture);","const py = await preparePython(snapshot,capture,module);");
w=once(w,'send({type:"python-bootstrap",bytes}, [bytes.buffer]);','send({type:"python-bootstrap",bytes,module:verifiedModule}, [bytes.buffer]);');
w=once(w,"profile.phases.pythonSnapshotRestored = Number(restoredPython);","profile.phases.pythonSnapshotRestored = Number(restoredPython);\n      profile.phases.pythonModuleReused = Number(reusedPythonModule && restoredPython);");
put(worker,w);
let f=readFileSync(join(parent,frame),"utf8");
f=once(f,"let pythonBootstrap;","let pythonBootstrap;\nlet pythonModule;");
f=once(f,"snapshot:pythonBootstrap","snapshot:pythonBootstrap,module:pythonModule");
f=once(f,"    pythonBootstrap = data.bytes;","    { pythonBootstrap = data.bytes; if(data.module instanceof WebAssembly.Module)pythonModule=data.module; }");
f=once(f,"function disposeRuntime(){active=false;pythonBootstrap=undefined;","function disposeRuntime(){active=false;pythonBootstrap=undefined;pythonModule=undefined;");
f=once(f,"          pythonBootstrap=undefined;","          pythonBootstrap=undefined;pythonModule=undefined;");
put(frame,f);
let l=readFileSync(join(parent,loader),"utf8");
// Keep upstream fallback if no promised module is supplied.
assert(l.includes("instantiateWasm:ye(e.indexURL)"));
l=once(l,"instantiateWasm:ye(e.indexURL)",`instantiateWasm:e._bountyforgeModule ?
  (imports,receive)=>{void (async()=>{try{
    const module=await e._bountyforgeModule;
    const instance=await WebAssembly.instantiate(module,imports);receive(instance,module);
  }catch(error){console.warn("Verified Python module failed",error);}})();return {};} :
  ye(e.indexURL)`);
put(loader,l);
put("bountyforge/python-wasm-module.mjs",readFileSync(new URL("./host/bountyforge/python-wasm-module.mjs",import.meta.url)));
put("bountyforge/python-bootstrap-image.mjs",readFileSync(new URL("./host/bountyforge/python-bootstrap-stream.mjs",import.meta.url)));
entries.sort((a,b)=>a.path.localeCompare(b.path));
const manifest=JSON.stringify(entries,null,2)+"\n";
writeFileSync(join(out,"runtime-inventory.json"),manifest);
console.log(hash(manifest));
