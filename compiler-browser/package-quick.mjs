// Append only the small quick tier to a verified runtime. The deployed full
// engines, CSP, exact parent list and existing manifest entries stay intact.
import {readFileSync,writeFileSync,cpSync,existsSync} from "node:fs";
import {createHash} from "node:crypto";
import {join,resolve,sep} from "node:path";
import {execFileSync} from "node:child_process";
import assert from "node:assert/strict";

const [baseDir,destDir,expected] = process.argv.slice(2);
assert(baseDir && destDir && expected,"Usage: node package-quick.mjs BASE NEW_OUTPUT BASE_INVENTORY_SHA256");
const base = resolve(baseDir), dest=resolve(destDir);
assert(!existsSync(dest) && !dest.startsWith(base+sep));
const verify = root=>execFileSync(process.execPath,[join(import.meta.dirname,"verify-package.mjs"),root],{stdio:"inherit"});
const hash = data=>createHash("sha256").update(data).digest("hex");
const raw = readFileSync(join(base,"runtime-inventory.json"));
assert.equal(hash(raw),expected);
verify(base);
const entries=JSON.parse(raw);
assert(!entries.some(e=>e.path.startsWith("bountyforge/quick/")));
cpSync(base,dest,{recursive:true,errorOnExist:true,force:false});
for (const name of ["index.html","bridge.mjs","compiler.mjs"]) {
  const path = "bountyforge/quick/"+name;
  const src = join(import.meta.dirname,"host",path);
  const bytes=readFileSync(src);
  cpSync(src,join(dest,path));
  entries.push({path,size:bytes.length,sha256:hash(bytes)});
}
const inventory=JSON.stringify(entries,null,2);
writeFileSync(join(dest,"runtime-inventory.json"),inventory);
verify(dest);
console.log("New inventory",hash(inventory));
