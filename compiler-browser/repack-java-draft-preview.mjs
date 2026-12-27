// Build a local sparse overlay of the verified Scanner-warmup preview.
// Only the bridge is replaced. The parent inventory authenticates inherited
// assets; this directory is NOT a standalone runtime or deployment approval.
import {readFileSync,writeFileSync,mkdirSync,existsSync} from "node:fs";
import {join,resolve,dirname} from "node:path";
import {createHash} from "node:crypto";
import assert from "node:assert/strict";
import {transformSync} from "../frontend/node_modules/esbuild/lib/main.js";
import {PARENTS} from "./runtime-worker/src/index.mjs";

const [inventoryPath,bridgePath,outputPath] = process.argv.slice(2);
assert(inventoryPath && bridgePath && outputPath && !existsSync(outputPath),
  "Usage: node repack-java-draft-preview.mjs PARENT_INVENTORY PARENT_BRIDGE NEW_OUTPUT_DIR");
const parentVersion="7726fdb3a929e0135a82f957851153f50e9f5a8f3a6e7db33a18d931d259d702";
const path="ristretto/assets/index-output-recovery.js";
const hash=bytes=>createHash("sha256").update(bytes).digest("hex");
const inventory=readFileSync(inventoryPath);
assert.equal(hash(inventory),parentVersion,"Unexpected parent inventory");
const entries=JSON.parse(inventory);
const bridge=readFileSync(bridgePath);
const entry=entries.find(e=>e.path===path);
assert(entry && entry.sha256===hash(bridge) && entry.size===bridge.length,"Parent bridge integrity mismatch");
const staticCompiler=bridge.toString().match(/\.\/teavm-[a-f0-9]{64}\/worker\.mjs/)?.[0];
assert(staticCompiler && entries.some(e=>e.path==="ristretto/bountyforge/"+staticCompiler.slice(2)));
const flags={PARENTS,PARENT_SUFFIXES:[],FRESH_REACTOR:false,SHARE_MODULES:false,
  PERSISTENT_ASSETS:false,RESOURCE_LIMITS:true,STATIC_COMPILER:staticCompiler};
const source=readFileSync(new URL("./java/split-main.ts",import.meta.url),"utf8")
  .replaceAll("\r\n","\n")
  .replace('import { loadRuntime } from "../shared/runtime";','import {t as loadRuntime,n as loadWorker} from "./runtime-DA37AFVc.js";')
  .replace('import { loadWorker } from "../shared/worker-client";',"")
  .replace("const parallelBoot = false;","const parallelBoot = true;")
  .replace("const prepareSingleUse = false;","const prepareSingleUse = true;")
  .replace("const cacheJdkImage = false;","const cacheJdkImage = true;");
const compiled=transformSync(source,{loader:"ts",format:"esm",
  define:Object.fromEntries(Object.entries(flags).map(([name,value])=>["__BOUNTYFORGE_"+name+"__",JSON.stringify(value)]))}).code;
assert(compiled.includes("javaDraftCompile") && compiled.includes("precompiled"));
entry.size=Buffer.byteLength(compiled);entry.sha256=hash(compiled);
const manifest=JSON.stringify(entries,null,2)+"\n";
const version=hash(manifest);
const output=resolve(outputPath);
mkdirSync(dirname(join(output,path)),{recursive:true});
writeFileSync(join(output,path),compiled,{flag:"wx"});
writeFileSync(join(output,"runtime-inventory.json"),manifest,{flag:"wx"});
console.log(JSON.stringify({parentVersion,version,changed:[path,"runtime-inventory.json"],inheritedAssets:entries.length-1},null,2));
