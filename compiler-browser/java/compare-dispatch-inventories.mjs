// This compares two verified package inventories from the same CI build.
// Compiler, SDK and JDK bytes must be identical; the actual runner WASM must
// differ. A different inventory alone is not evidence of a runtime change.
import {readFileSync} from "node:fs";
import {createHash} from "node:crypto";
import assert from "node:assert/strict";
import {resolve} from "node:path";
import {fileURLToPath} from "node:url";
const read=bytes=>{
 const entries=JSON.parse(bytes);
 assert.ok(Array.isArray(entries)&&entries.length>0);
 const map=new Map();
 for(const e of entries){
   assert.ok(typeof e.path==="string"&&!map.has(e.path)&&Number.isSafeInteger(e.size)&&e.size>=0&&/^[a-f0-9]{64}$/.test(e.sha256));
   map.set(e.path,e);
 }
 return {hash:createHash("sha256").update(bytes).digest("hex"),entries};
};
export function compareDispatchInventories(baselineBytes,fastBytes){
const baseline=read(baselineBytes),fast=read(fastBytes);
const select=(v,p)=>v.entries.filter(e=>p.test(e.path)).sort((a,b)=>a.path.localeCompare(b.path));
const jdk=/^ristretto\/runtime\/[^/]+-jdk-21\.zip$/;
const sdk=/^ristretto\/bountyforge\/teavm-[a-f0-9]+\//;
const runner=/^ristretto\/runtime\/[^/]+-runner\.core\.wasm$/;
const aJdk=select(baseline,jdk),bJdk=select(fast,jdk),aSdk=select(baseline,sdk),bSdk=select(fast,sdk),aRunner=select(baseline,runner),bRunner=select(fast,runner);
assert.equal(aJdk.length,1);assert.deepEqual(aJdk,bJdk,"JDK bytes changed");
assert.ok(aSdk.some(e=>e.path.endsWith("/compiler.js"))&&aSdk.some(e=>e.path.endsWith("/compile-classlib-teavm.bin")));
assert.deepEqual(aSdk,bSdk,"Certified compiler or SDK bytes changed");
assert.equal(aRunner.length,1);assert.equal(bRunner.length,1);
assert.notEqual(aRunner[0].sha256,bRunner[0].sha256,"Runner WASM did not change");
return {baselineInventory:baseline.hash,fastInventory:fast.hash,jdkSha256:aJdk[0].sha256,staticCompilerEntries:aSdk.length,baselineRunner:aRunner[0],fastRunner:bRunner[0]};
}
if(process.argv[1]&&resolve(process.argv[1])===fileURLToPath(import.meta.url)){
 const [baselinePath,fastPath]=process.argv.slice(2);
 if(!baselinePath||!fastPath)throw Error("Two verified package inventories required");
 console.log(JSON.stringify(compareDispatchInventories(readFileSync(baselinePath),readFileSync(fastPath)),null,2));
}
