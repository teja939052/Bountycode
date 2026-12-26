// Separate experiment: pre-decode the verified JDK image and compile the
// immutable runtime modules once, before starting the first disposable VM.
import {readFileSync,writeFileSync,cpSync,existsSync} from "node:fs";
import {resolve,join} from "node:path";
import {createHash} from "node:crypto";
import assert from "node:assert/strict";
const [parent,out]=process.argv.slice(2).map(x=>resolve(x));assert(parent&&out&&!existsSync(out)&&!out.startsWith(parent+"/"));
const hash=b=>createHash("sha256").update(b).digest("hex");
const input=readFileSync(join(parent,"runtime-inventory.json"));
assert.equal(hash(input),"3e578b894f0f083f9f0f13bf4ca490047ea198c8a7673fb7f41f74f46cb468ee");
const entries=JSON.parse(input);
for(const e of entries){const b=readFileSync(join(parent,e.path));assert.equal(b.length,e.size);assert.equal(hash(b),e.sha256);}
cpSync(parent,out,{recursive:true,errorOnExist:true,force:false});
const file="ristretto/assets/index-output-recovery.js";let s=readFileSync(join(parent,file),"utf8");
function once(a,b){assert.equal(s.split(a).length,2,a);s=s.replace(a,b);}
once("function prepareExecutor(url, assets) {","function prepareExecutor(url, assets, cap = Infinity) {");
once("const limit = moduleImage ? bootLimit() : Math.min(1, bootLimit());","const limit = Math.min(cap,moduleImage ? bootLimit() : Math.min(1, bootLimit()));");
once("const assetsReady = assetOwner.then(([url, assets]) => {","const assetsReady = assetOwner.then(async ([url, assets]) => {");
once(`        retainRuntimeModules(assets);
        if (imageOwner !== assetOwner) void prepareImage(assets).then(() => {
          if (parallelBoot && assetOwner === retained && moduleImage && !finished) prepareExecutor(url, assets);
        }).catch(() => {
        });
        if (cacheJdkImage || precompile) prepareExecutor(url, assets);`,
`        const early = !moduleImage && imageOwner !== assetOwner && !spares.length && bootLimit()>0;
        retainRuntimeModules(assets);
        if(early){
          const t=performance.now();
          // Avoid initializing a second copy of the 16MB Wasm reactor or
          // inflating the 48MB JDK image inside the first execution worker.
          await Promise.all([compilingModules,prepareImage(assets).catch(()=>{})]);
          if(finished || retained !== assetOwner)return void 0;
          profile.earlyImmutableAssetsMs=Math.round(performance.now()-t);
          prepareExecutor(url,assets,1);
        }else{
          if(imageOwner!==assetOwner)void prepareImage(assets).then(()=>{
            if(parallelBoot&&assetOwner===retained&&moduleImage&&!finished)prepareExecutor(url,assets);
          }).catch(()=>{});
          if(cacheJdkImage || precompile)prepareExecutor(url,assets);
        }`);
writeFileSync(join(out,file),s);Object.assign(entries.find(e=>e.path===file),{size:Buffer.byteLength(s),sha256:hash(s)});
const manifest=JSON.stringify(entries,null,2)+"\n";writeFileSync(join(out,"runtime-inventory.json"),manifest);console.log(hash(manifest));
