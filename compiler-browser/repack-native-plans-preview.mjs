// Exact controlled driver profiles only. Dynamic flags/extra files fall back to
// the real clang driver. Start clang as soon as its own inputs are ready.
import {readFileSync,writeFileSync,cpSync,existsSync} from "node:fs";
import {resolve,join} from "node:path";
import {createHash} from "node:crypto";
import assert from "node:assert/strict";
const [parentArg,planArg,outArg]=process.argv.slice(2);
assert(parentArg&&planArg&&outArg);
const parent=resolve(parentArg),out=resolve(outArg);
assert(!existsSync(out)&&!out.startsWith(parent+"/"));
const hash=b=>createHash("sha256").update(b).digest("hex");
const input=readFileSync(join(parent,"runtime-inventory.json"));
assert.equal(hash(input),"a48c881dd96ef1719653a09170f754b68936eee9bab12b079138a80a2db68e6e");
const entries=JSON.parse(input);
for(const e of entries){const b=readFileSync(join(parent,e.path));assert.equal(b.length,e.size);assert.equal(hash(b),e.sha256);}
const plans=JSON.parse(readFileSync(planArg));
assert.equal(plans.length,2);
const expected=[["main.c",["-std=c17","-O0","-Wl,--max-memory=67108864"]],["main.cpp",["-std=c++17","-O0","-fno-exceptions","-Wl,--max-memory=67108864"]]];
for(const [i,p] of plans.entries()){
 assert.deepEqual([p.fileName,p.flags],expected[i]);
 const v=p.invocation;
 assert(v.compilerArgs[0]==="-cc1"&&v.compilerArgs.includes(p.fileName)&&v.compilerArgs.includes("-emit-obj"));
 assert(v.linkerArgs.includes("--max-memory=67108864")&&v.linkerArgs.includes(v.compilerArtifact));
 assert.match(v.compilerArtifact,/^\/tmp\/main-[a-f0-9]{6}\.o$/);
 assert.equal(v.linerArtifact,"a.out");
 // Stable path is safe because each clang and LLD instance owns a new FS.
 v.compilerArgs=v.compilerArgs.map(x=>x===v.compilerArtifact?"/tmp/bountyforge.o":x);
 v.linkerArgs=v.linkerArgs.map(x=>x===v.compilerArtifact?"/tmp/bountyforge.o":x);
 v.compilerArtifact="/tmp/bountyforge.o";
}
cpSync(parent,out,{recursive:true,errorOnExist:true,force:false});
const file="bountyforge/vendor/browsercc/dist/index.js";
let s=readFileSync(join(parent,file),"utf8");
function once(a,b){assert.equal(s.split(a).length,2,a);s=s.replace(a,b);}
once("const bountyForgeDriverCache = createDriverInvocationCache();",
  "const bountyForgeDriverCache = createDriverInvocationCache();\nconst trustedDriverPlans = "+JSON.stringify(plans)+";");
once('const [sysroot, clangModule, lldModule] = await Promise.all([\n        bountyForgeRuntimeCache.sysroot,\n        bountyForgeRuntimeCache.clangModule,\n        bountyForgeRuntimeCache.lldModule,\n    ]);',
`const [sysroot, clangModule] = await Promise.all([bountyForgeRuntimeCache.sysroot,bountyForgeRuntimeCache.clangModule]);
    const lldModule = serial ? await bountyForgeRuntimeCache.lldModule : bountyForgeRuntimeCache.lldModule;
    if(!serial)void lldModule.catch(()=>{});`);
once('const makeLld = () => { stage("lld:instantiate"); return LLD(bountyForgeFactoryOptions(runtime.lldModule, "wasm-ld", data => { stderr += data + "\\n"; })).then(value => {stage("lld:ready"); return value;}); };',
'const makeLld = async () => { const module=await runtime.lldModule;stage("lld:instantiate"); return LLD(bountyForgeFactoryOptions(module, "wasm-ld", data => { stderr += data + "\\n"; })).then(value => {stage("lld:ready"); return value;}); };');
once('const {invocation, hit} = await bountyForgeDriverCache.get(fileName, flags,\n        () => getCompilerInvocation(fileName, source, flags, runtime, stage), extraFiles == null);',
`const trusted=extraFiles==null&&trustedDriverPlans.find(p=>p.fileName===fileName&&JSON.stringify(p.flags)===JSON.stringify(flags));
    const {invocation, hit}=trusted?{invocation:structuredClone(trusted.invocation),hit:true}:
      await bountyForgeDriverCache.get(fileName,flags,()=>getCompilerInvocation(fileName,source,flags,runtime,stage),extraFiles==null);
    profile.trustedDriverPlanHit=Number(Boolean(trusted));`);
writeFileSync(join(out,file),s);
Object.assign(entries.find(e=>e.path===file),{size:Buffer.byteLength(s),sha256:hash(s)});
const manifest=JSON.stringify(entries,null,2)+"\n";writeFileSync(join(out,"runtime-inventory.json"),manifest);console.log(hash(manifest));
