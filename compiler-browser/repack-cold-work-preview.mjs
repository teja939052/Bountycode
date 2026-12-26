// Independent experiment: reduce linker output and defer speculative Java
// executor/module boot until the first result. Never change the default.
import {readFileSync,writeFileSync,cpSync,existsSync} from "node:fs";
import {resolve,join} from "node:path";
import {createHash} from "node:crypto";
import assert from "node:assert/strict";
const [parent,out]=process.argv.slice(2).map(x=>resolve(x));
assert(parent&&out&&!existsSync(out));
const hash=b=>createHash("sha256").update(b).digest("hex");
const input=readFileSync(join(parent,"runtime-inventory.json"));
assert.equal(hash(input),"a48c881dd96ef1719653a09170f754b68936eee9bab12b079138a80a2db68e6e");
const entries=JSON.parse(input);
for(const e of entries){const b=readFileSync(join(parent,e.path));assert.equal(b.length,e.size);assert.equal(hash(b),e.sha256);}
cpSync(parent,out,{recursive:true,errorOnExist:true,force:false});
function patch(path,fn){
  const original=readFileSync(join(parent,path),"utf8"),next=fn(original);
  assert.notEqual(original,next);writeFileSync(join(out,path),next);
  Object.assign(entries.find(e=>e.path===path),{size:Buffer.byteLength(next),sha256:hash(next)});
}
function once(s,a,b){assert.equal(s.split(a).length,2,a);return s.replace(a,b);}
patch("bountyforge/worker.mjs",s=>{
  assert.equal(s.split('"-Wl,--max-memory=67108864"').length,3);
  return s.replaceAll('"-Wl,--max-memory=67108864"','"-Wl,--max-memory=67108864", "-Wl,--strip-debug"');
});
patch("ristretto/assets/index-output-recovery.js",s=>{
  s=once(s,"let busy = false;","let busy = false;\nlet initialExecutionComplete = false;");
  s=once(s,"if (prepareSingleUse && staticCompilerPath) {","if (prepareSingleUse && staticCompilerPath && (initialExecutionComplete || prefetch || precompile)) {");
  s=once(s,"      scheduleExecutor(retained);",`      initialExecutionComplete = true;
      const owner=retained;
      void owner.then(([url,assets])=>{
        if(retained!==owner)return;
        retainRuntimeModules(assets);
        if(imageOwner!==owner)void prepareImage(assets).then(()=>{
          if(retained===owner&&!busy)prepareExecutor(url,assets);
        }).catch(()=>{});
        if(!busy)prepareExecutor(url,assets);
      }).catch(()=>{});
      scheduleExecutor(retained);`);
  return s;
});
const manifest=JSON.stringify(entries,null,2)+"\n";
writeFileSync(join(out,"runtime-inventory.json"),manifest);
console.log(hash(manifest));
