import {createHash} from "node:crypto";
import {createReadStream,readFileSync,statSync,realpathSync,readdirSync,lstatSync} from "node:fs";
import {resolve,sep} from "node:path";
import assert from "node:assert/strict";
const root=realpathSync(resolve(process.argv[2]||"compiler-browser/dist"));
const skipJava=process.env.BOUNTYFORGE_SKIP_JAVA==="true";
const entries=JSON.parse(readFileSync(resolve(root,"runtime-inventory.json"),"utf8"));
assert.ok(Array.isArray(entries)&&entries.length>0);
const seen=new Set();
for(const e of entries){
  assert.ok(typeof e.path==="string"&&!seen.has(e.path)&&!e.path.includes("\\")&&!e.path.split("/").some(s=>!s||s==="."||s===".."));
  assert.ok(Number.isSafeInteger(e.size)&&e.size>=0&&e.size<=25*1024*1024,"Invalid or oversized asset: "+e.path);
  assert.match(e.sha256,/^[a-f0-9]{64}$/);
  seen.add(e.path);
  assert.ok(lstatSync(resolve(root,e.path)).isFile(),"Inventory must contain regular files: "+e.path);
  const file=realpathSync(resolve(root,e.path));
  assert.ok(file.startsWith(root+sep));
  assert.equal(statSync(file).size,e.size,e.path);
  const hash=createHash("sha256");
  for await(const chunk of createReadStream(file))hash.update(chunk);
  assert.equal(hash.digest("hex"),e.sha256,e.path);
}
function scan(dir,prefix=""){
  for(const name of readdirSync(dir)){
    const path=prefix+name,absolute=resolve(dir,name),stat=lstatSync(absolute);
    if(stat.isDirectory())scan(absolute,path+"/");
    else {
      assert.ok(stat.isFile(),"Unexpected non-regular package entry: "+path);
      assert.ok(path==="runtime-inventory.json"||seen.has(path),"Unlisted package file: "+path);
    }
  }
}
scan(root);
const required=["bountyforge/index.html","bountyforge/worker.mjs","host-policy.json","serve-host.mjs"];
if(!skipJava)required.push("ristretto/bountyforge/index.html");
for(const file of required)assert.ok(seen.has(file),file);
console.log("PASS",entries.length,"runtime asset hashes; oversized Pages files:",entries.filter(e=>e.size>25*1024*1024).length);
