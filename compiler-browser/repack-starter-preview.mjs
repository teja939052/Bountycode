// A local, opt-in preview only; it does not publish any assets.
import {readFileSync,writeFileSync,existsSync,mkdirSync,cpSync} from "node:fs";
import {join,dirname,resolve} from "node:path";
import {createHash} from "node:crypto";
import assert from "node:assert/strict";
import {publicCompilerStarters} from "./public-compiler-starters.mjs";
import {decodeStarterClasses} from "./host/bountyforge/starter-artifact-loader.mjs";
const [parent,artifacts,out]=process.argv.slice(2).map(x=>resolve(x));
assert(parent&&artifacts&&out&&!existsSync(out),"Usage: repack-starter-preview PARENT ARTIFACTS NEW_OUTPUT");
const hash=b=>createHash("sha256").update(b).digest("hex");
const manifest=readFileSync(join(parent,"runtime-inventory.json"));
const expectedParent="a48c881dd96ef1719653a09170f754b68936eee9bab12b079138a80a2db68e6e";
assert.equal(hash(manifest),expectedParent);
const entries=JSON.parse(manifest);
for(const e of entries){
  const bytes=readFileSync(join(parent,e.path));
  assert.equal(bytes.length,e.size,e.path);assert.equal(hash(bytes),e.sha256,e.path);
}
const catalog=JSON.parse(readFileSync(join(artifacts,"catalog.json")));
const starters=publicCompilerStarters();
assert.equal(catalog.length,starters.length);
for(const [i,s] of starters.entries()){
  const e=catalog[i];
  assert.equal(e.language,s.language);assert.equal(e.source,s.source);assert.equal(e.id,s.id);
  assert.match(e.sha256,/^[a-f0-9]{64}$/);
  assert.equal(e.file,e.sha256+(s.language==="java"?".json":".wasm"));
  const b=readFileSync(join(artifacts,e.file));
  assert.equal(b.length,e.size);assert.equal(hash(b),e.sha256);
  assert(s.language==="java"?decodeStarterClasses(b):WebAssembly.validate(b));
}
cpSync(parent,out,{recursive:true,errorOnExist:true,force:false});
const changed=[];
function put(path,bytes){
  mkdirSync(dirname(join(out,path)),{recursive:true});writeFileSync(join(out,path),bytes);
  const b=Buffer.from(bytes),e={path,size:b.length,sha256:hash(b)};
  const i=entries.findIndex(x=>x.path===path);
  if(i>=0)Object.assign(entries[i],e);else entries.push(e);
  changed.push(path);
}
function replaceOnce(code,from,to){
  assert.equal(code.split(from).length,2,"Unexpected anchor: "+from);return code.replace(from,to);
}
const frame="bountyforge/frame.mjs";
let native=readFileSync(join(parent,frame),"utf8");
native=replaceOnce(native,'const protocol = "bountyforge-v1";',
  'import {loadStarterArtifact} from "./starter-artifact-loader.mjs";\nconst starterCatalog='+JSON.stringify(catalog.filter(e=>e.language!=="java"))+';\nlet runtimeGeneration=0;\nconst protocol = "bountyforge-v1";');
native=replaceOnce(native,"function disposeRuntime(){active=false;","function disposeRuntime(){runtimeGeneration++;active=false;");
native=replaceOnce(native,'addEventListener("message", (event) => {','addEventListener("message", async (event) => {');
native=replaceOnce(native,"    const started=performance.now();","    const generation=runtimeGeneration;\n    const started=performance.now();");
native=replaceOnce(native,"if(finished)return;finished=true;clearTimeout(timer);","if(finished||generation!==runtimeGeneration){clearTimeout(timer);return;}finished=true;clearTimeout(timer);");
native=replaceOnce(native,'      ccCompiler??=new Worker(new URL("./worker.mjs",import.meta.url),{type:"module"});',
`      const artifact=await loadStarterArtifact(starterCatalog,m.language,m.code,new URL("./starter-artifacts/",import.meta.url));
      if(finished||generation!==runtimeGeneration)return;
      if(artifact&&validProgram(artifact)){
        programs.put(m.language,m.code,artifact);
        profile={programCacheHit:0,starterArtifactHit:1,runtimePreparationMs:0};
        if(precompile){end({type:"precompiled",language:m.language});return;}
        runGuest(artifact);return;
      }
      ccCompiler??=new Worker(new URL("./worker.mjs",import.meta.url),{type:"module"});`);
put(frame,native);
const bridge="ristretto/assets/index-output-recovery.js";
let java=readFileSync(join(parent,bridge),"utf8");
java='import {loadStarterArtifact,decodeStarterClasses} from "../../bountyforge/starter-artifact-loader.mjs";\nconst javaStarterCatalog='+JSON.stringify(catalog.filter(e=>e.language==="java"))+';\n'+java;
java=replaceOnce(java,'    if (cached) {\n      profile.compilerReused = 0;',
`    if(!cached && !prefetch){
      const artifact=await loadStarterArtifact(javaStarterCatalog,"java",m.code,new URL("../../bountyforge/starter-artifacts/",import.meta.url));
      if(finished)return;
      const classes=artifact?decodeStarterClasses(artifact):null;
      if(classes){
        if(cacheKey)rememberClassFiles(cacheKey,classes);
        profile.starterArtifactHit=1;
        await afterCompile(classes);return;
      }
    }
    if (cached) {
      profile.compilerReused = 0;`);
put(bridge,java);
put("bountyforge/starter-artifact-loader.mjs",readFileSync(new URL("./host/bountyforge/starter-artifact-loader.mjs",import.meta.url)));
for(const e of catalog)put("bountyforge/starter-artifacts/"+e.file,readFileSync(join(artifacts,e.file)));
const output=JSON.stringify(entries,null,2)+"\n";
writeFileSync(join(out,"runtime-inventory.json"),output);
console.log(JSON.stringify({parentVersion:expectedParent,version:hash(output),changed},null,2));
