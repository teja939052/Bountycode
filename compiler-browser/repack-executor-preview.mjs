// Repackage only the audited static compiler bridge and disposable workers.
// Run verify-package.mjs on both input and output before publishing the delta.
import {readFileSync, writeFileSync, cpSync, existsSync, renameSync} from "node:fs";
import {join, resolve} from "node:path";
import {createHash} from "node:crypto";
import assert from "node:assert/strict";
import {transformSync} from "../frontend/node_modules/esbuild/lib/main.js";
import {PARENTS, RUNTIME_VERSION} from "./runtime-worker/src/index.mjs";
import {prepareVm} from "./java/prepare-vm.mjs";

const [src, dest, vmDir] = process.argv.slice(2);
const warmStandardLibrary = process.argv[5] === "--jdk-warmup";
assert(process.argv.length <= 5 || (process.argv.length === 6 && vmDir && warmStandardLibrary));
assert(src && dest && !existsSync(dest));
const sha = bytes => createHash("sha256").update(bytes).digest("hex");
const inventory = readFileSync(join(src,"runtime-inventory.json"));
assert.equal(sha(inventory), RUNTIME_VERSION);
const files = JSON.parse(inventory);
for (const file of files) assert.equal(sha(readFileSync(join(src,file.path))), file.sha256);
const runner = "ristretto/assets/runner.worker-obtgtqwn.js";
const main = "ristretto/assets/index-output-recovery.js";
const original = readFileSync(join(src,runner));
// These identifiers belong only to this exact pinned bundle. Retain the
// component loader and exports byte-for-byte, replacing the message handler.
assert.equal(sha(original),"82a0209462b92b10bf19aa7d9513aa6975346c0c74a24404a9817a6586b6d875");
const start = original.toString().indexOf("const xf=self;let Sf,Cf;");
assert(start > 0);
const staticPath = readFileSync(join(src,main),"utf8").match(/\.\/teavm-[a-f0-9]{64}\/worker\.mjs/)[0];
assert(files.some(f=>f.path === "ristretto/bountyforge/"+staticPath.slice(2)));
const flags = {PARENTS,PARENT_SUFFIXES:[],FRESH_REACTOR:false,SHARE_MODULES:false,
  PERSISTENT_ASSETS:false,RESOURCE_LIMITS:true,STATIC_COMPILER:staticPath};
const compile = source => transformSync(source,{loader:"ts",format:"esm",
  define:Object.fromEntries(Object.entries(flags).map(([name,value])=>["__BOUNTYFORGE_"+name+"__",JSON.stringify(value)]))}).code;
const read = path => readFileSync(new URL(path,import.meta.url),"utf8").replaceAll("\r\n","\n");
const bridge = compile(read("java/split-main.ts")
  .replace("const parallelBoot = false;", "const parallelBoot = "+warmStandardLibrary+";")
  .replace('import { loadRuntime } from "../shared/runtime";','import {t as loadRuntime,n as loadWorker} from "./runtime-DA37AFVc.js";')
  .replace('import { loadWorker } from "../shared/worker-client";',"")
  .replace("const prepareSingleUse = false;", "const prepareSingleUse = true;")
  .replace("const cacheJdkImage = false;", "const cacheJdkImage = true;"));
const handler = compile(read("java/single-use-worker.ts")
  .replace("const prepareJvm = false;", "const prepareJvm = "+Boolean(vmDir)+";")
  .replace('import { createEngine } from "./engine";','const createEngine = bf;'));
const engine = original.toString().slice(0,start)
  // Only the verified JDK can supply this entry. Keep archive path checks,
  // WASI roots and language archives independent on every execution.
  .replace("function lf(e,t)", "function lf(e,t,image)")
  .replace("Object.entries(sf(t))", 'Object.entries(image ? {...sf(t,{filter:x=>x.name!=="lib/modules"}),"lib/modules":image} : sf(t))')
  .replace("jdk:uf([h])", 'jdk:lf({dir:Object.create(null)},h,m.get("jdk.modules"))')
  .replace("function bf(e,t){","function bf(e,t,getModule){")
  .replace("return dr(e,t)","return getModule ? getModule(e,t) : dr(e,t)");
assert(engine.includes("getModule(e,t)") && engine.includes("function bf(e,t,getModule)"));
assert(engine.includes('m.get("jdk.modules")') && engine.includes('"lib/modules":image') && engine.includes("function lf(e,t,image)"));
const updates = new Map([
  [main,bridge],
  [runner,engine+"\n"+handler+"\nexport{o as t};\n"],
  ...["frame.mjs","worker.mjs"].map(file=>["bountyforge/"+file,read("host/bountyforge/"+file)])
]);
assert(!resolve(dest).startsWith(resolve(src)));
cpSync(src,dest,{recursive:true,force:false,errorOnExist:true});
if (vmDir) {
  const rs = "ristretto/BOUNTYFORGE-modified-runner.rs";
  prepareVm(join(dest,rs),{warmStandardLibrary});
  if (warmStandardLibrary) {
    const dispatch = readFileSync(join(vmDir,"invokedynamic.rs"),"utf8").replaceAll("\r\n","\n");
    assert.equal(sha(dispatch),"f25500ef94e1e11fd6ede64fb1e97000e17d2370ec483507c171583da8bee2b9",
      "Expected the pinned VM with java/integer-concat.patch");
    const path = "ristretto/BOUNTYFORGE-integer-concat.patch";
    assert(!files.some(file=>file.path===path));
    files.push({path});
    updates.set(path,read("java/integer-concat.patch"));
  }
  const source = readFileSync(join(dest,rs),"utf8").replaceAll("\r\n","\n");
  assert.equal(sha(source),sha(readFileSync(join(vmDir,"lib.rs"),"utf8").replaceAll("\r\n","\n")));
  updates.set(rs,source);
  const old = files.find(f => f.path==="ristretto/runtime/5f65038c03163469-runner.core.wasm");
  const bytes = readFileSync(join(vmDir,"runner.core.wasm"));
  assert(WebAssembly.validate(bytes) && bytes.length <= 25*1024*1024);
  const newPath = "ristretto/runtime/"+sha(bytes).slice(0,16)+"-runner.core.wasm";
  const loader = "ristretto/assets/runtime-DA37AFVc.js";
  const manifest = readFileSync(join(src,loader),"utf8");
  const descriptor = (path, hash, length) => "{file:`"+path.split("/").pop()+"`,sha256:`"+hash+"`,size:"+length+"}";
  const oldEntry = descriptor(old.path,old.sha256,old.size);
  assert.equal(manifest.split(oldEntry).length,2);
  updates.set(loader,manifest.replace(oldEntry,descriptor(newPath,sha(bytes),bytes.length)));
  renameSync(join(dest,old.path),join(dest,newPath));
  old.path = newPath;
  updates.set(newPath,bytes);
}
for (const [path,body] of updates) {
  const file = files.find(f=>f.path===path);
  assert(file);
  writeFileSync(join(dest,path),body);
  file.size = Buffer.byteLength(body);
  file.sha256 = sha(body);
}
const manifest = JSON.stringify(files,null,2)+"\n";
writeFileSync(join(dest,"runtime-inventory.json"),manifest);
console.log(sha(manifest),[...updates.keys()]);
