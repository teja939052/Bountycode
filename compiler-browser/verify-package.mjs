import {createHash} from "node:crypto";
import {createReadStream,readFileSync,statSync,realpathSync} from "node:fs";
import {resolve,sep} from "node:path";
import assert from "node:assert/strict";
const root=realpathSync(resolve(process.argv[2]||"compiler-browser/dist"));
const skipJava=process.env.BOUNTYFORGE_SKIP_JAVA==="true";
const entries=JSON.parse(readFileSync(resolve(root,"runtime-inventory.json"),"utf8"));
assert.ok(Array.isArray(entries)&&entries.length>0);
const seen=new Set();
for(const e of entries){
  assert.ok(typeof e.path==="string"&&!seen.has(e.path));
  seen.add(e.path);
  const file=realpathSync(resolve(root,e.path));
  assert.ok(file.startsWith(root+sep));
  assert.equal(statSync(file).size,e.size,e.path);
  const hash=createHash("sha256");
  for await(const chunk of createReadStream(file))hash.update(chunk);
  assert.equal(hash.digest("hex"),e.sha256,e.path);
}
const required=["bountyforge/index.html","bountyforge/worker.mjs","host-policy.json","serve-host.mjs"];
if(!skipJava)required.push("ristretto/bountyforge/index.html");
for(const file of required)assert.ok(seen.has(file),file);
console.log("PASS",entries.length,"runtime asset hashes; oversized Pages files:",entries.filter(e=>e.size>25*1024*1024).length);
