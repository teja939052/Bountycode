// Compile-only optimization. Preserve exact verified Java 21 SDK class bytes.
import {readFileSync,writeFileSync,cpSync,existsSync} from "node:fs";
import {resolve,join,dirname} from "node:path";
import {createHash} from "node:crypto";
import {gunzipSync} from "node:zlib";
import assert from "node:assert/strict";
import {visitSdkArchive} from "./java/verified-sdk-stream.mjs";
const [parent,out]=process.argv.slice(2).map(x=>resolve(x));
assert(parent&&out&&!existsSync(out)&&!out.startsWith(parent+"/"));
const hash=b=>createHash("sha256").update(b).digest("hex");
const input=readFileSync(join(parent,"runtime-inventory.json"));
assert.equal(hash(input),"1ed587377da465cc0230b8ccbe5c0d91f1758f8d7d01cb7b1de925860b6c30f3");
const entries=JSON.parse(input);
for(const e of entries){const b=readFileSync(join(parent,e.path));assert.equal(b.length,e.size);assert.equal(hash(b),e.sha256);}
const worker=entries.find(e=>/^ristretto\/bountyforge\/teavm-[a-f0-9]{64}\/worker\.mjs$/.test(e.path)).path;
const base=dirname(worker),sdk=base+"/vendor/compile-classlib-teavm.bin",compiler=base+"/vendor/compiler.js";
const original=readFileSync(join(parent,sdk)),raw=gunzipSync(original,{maxOutputLength:32*1024*1024});
const desc={encodedSize:9799415,encodedHash:"166a94a31b37df93761635bba67c854e8851e27ac7553bc81419bef7c29ada56",rawSize:29630139,rawHash:"f428bb7dc32ce3866278d09f51ed8e8e27c90e827c8becd8fc8877bc0dcafe79"};
assert.equal(original.length,desc.encodedSize);assert.equal(hash(original),desc.encodedHash);assert.equal(raw.length,desc.rawSize);assert.equal(hash(raw),desc.rawHash);
visitSdkArchive(raw,7556,()=>{});
cpSync(parent,out,{recursive:true,errorOnExist:true,force:false});
function put(path,bytes){
 writeFileSync(join(out,path),bytes);const b=Buffer.from(bytes),e={path,size:b.length,sha256:hash(b)};
 const old=entries.find(x=>x.path===path);if(old)Object.assign(old,e);else entries.push(e);
}
function once(s,a,b){assert.equal(s.split(a).length,2,a);return s.replace(a,b);}
let c=readFileSync(join(parent,compiler),"utf8");
const start=c.indexOf("otj_Compiler_setSdk$exported$14 = (var$1, var$2) => {");
const end=c.indexOf("jl_IndexOutOfBoundsException = ",start);
assert(start>0&&end>start&&c.slice(start,end).includes("otj_ArchiveReader_readData"));
c=c.slice(0,start)+`otj_Compiler_setSdk$exported$14 = (compiler, bytes) => {
    if (!(bytes instanceof Int8Array)) throw Error("Invalid SDK input");
    visitSdkArchive(new Uint8Array(bytes.buffer,bytes.byteOffset,bytes.byteLength),7556,(name,data)=>{
      (otj_Compiler_addFile(compiler,compiler.$sdkFiles,$rt_str(name),$rt_wrapArray($rt_bytecls,data))).$isJavaBase=1;
    });
},
`+c.slice(end);
put(compiler,'import {visitSdkArchive} from "../verified-sdk-stream.mjs";\n'+c);
let w=readFileSync(join(parent,worker),"utf8");
w=once(w,'!["wasm","js"].includes(backend)','backend!=="js"');
const begin=w.indexOf('   stage("load-compiler");'),stop=w.indexOf('   compiler.onDiagnostic',begin);
assert(begin>=0&&stop>begin);
const block=w.slice(begin,stop);assert(block.includes('compiler.setSdk')&&block.includes('compile-classlib-teavm.bin'));
w=w.slice(0,begin)+`   stage("load-sdk");
   const sdkPromise=loadVerifiedSdk(new URL("./vendor/compile-classlib-teavm.bin",import.meta.url),${JSON.stringify(desc)});
   stage("load-compiler");
   const [compilerLib,sdk]=await Promise.all([import("./vendor/compiler.js"),sdkPromise]);
   if(typeof compilerLib.createCompiler!=="function")throw Error("Compiler export missing");
   compiler=compilerLib.createCompiler();
   loadedBackend=backend;
   stage("sdk-index");
   compiler.setSdk(new Int8Array(sdk.buffer,sdk.byteOffset,sdk.byteLength));
`+w.slice(stop);
put(worker,'import {loadVerifiedSdk} from "./verified-sdk-stream.mjs";\n'+w);
put(base+"/verified-sdk-stream.mjs",readFileSync(new URL("./java/verified-sdk-stream.mjs",import.meta.url)));
entries.sort((a,b)=>a.path.localeCompare(b.path));
const manifest=JSON.stringify(entries,null,2)+"\n";writeFileSync(join(out,"runtime-inventory.json"),manifest);
console.log(JSON.stringify({version:hash(manifest),changed:[compiler,worker,base+"/verified-sdk-stream.mjs","runtime-inventory.json"]}));
