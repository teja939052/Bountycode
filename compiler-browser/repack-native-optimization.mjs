// Refresh only the JavaScript native bridge of a verified, compressed package.
// Never rebuild or change the original compiled Clang, LLD or Java assets.
import {execFileSync} from "node:child_process";
import {createHash} from "node:crypto";
import {cpSync,existsSync,lstatSync,mkdirSync,readFileSync,readdirSync,realpathSync,writeFileSync} from "node:fs";
import {dirname,join,resolve,sep} from "node:path";
import assert from "node:assert/strict";
import {patchBrowserCc} from "./browsercc-patch.mjs";
const [sourceArg,outArg]=process.argv.slice(2);
if(!sourceArg||!outArg)throw Error("Usage: node repack-native-optimization.mjs VERIFIED_COMPRESSED_PACKAGE NEW_OUTPUT");
const root=import.meta.dirname,source=realpathSync(sourceArg),out=resolve(outArg);
assert.ok(!existsSync(out),"Output must not exist");
const parent=realpathSync(dirname(out));
assert.ok(parent!==source&&!parent.startsWith(source+sep),"Output cannot be inside input");
const verify=(name,dir)=>execFileSync(process.execPath,[join(root,name),dir],{stdio:"inherit"});
verify("verify-package.mjs",source);
verify("verify-native-transfer.mjs",source);
const manifest=JSON.parse(readFileSync(join(source,"bountyforge/runtime-chunks.json"),"utf8"));
assert.equal(manifest.version,2);
const hashes={};
for(const name of ["clang.wasm","lld.wasm"]){
 const matches=manifest.assets.filter(a=>a.asset==="vendor/browsercc/dist/"+name);
 assert.equal(matches.length,1);
 assert.match(matches[0].sha256,/^[a-f0-9]{64}$/);
 hashes[name]=matches[0].sha256;
}
const original=JSON.parse(readFileSync(join(source,"runtime-inventory.json"),"utf8"));
const javaBridgeAsset=original.find(entry=>entry.path.startsWith("ristretto/assets/")&&entry.path.endsWith(".js")&&readFileSync(join(source,entry.path),"utf8").includes("javaSplitWorkers"));
assert.ok(javaBridgeAsset,"Could not locate the generated Java bridge bundle");
const allowed=new Set(["bountyforge/frame.mjs","bountyforge/worker.mjs","bountyforge/native-stream.mjs",
 "bountyforge/vendor/browsercc/dist/index.js","bountyforge/vendor/browsercc/dist/bountyforge-sysroot-index.mjs",
 "bountyforge/vendor/browsercc/dist/bountyforge-sysroot.mjs",javaBridgeAsset.path]);
mkdirSync(out);
for(const entry of original){
 const path=join(out,entry.path);mkdirSync(dirname(path),{recursive:true});
 cpSync(join(source,entry.path),path,{errorOnExist:true,force:false});
}
const cc=join(out,"bountyforge/vendor/browsercc/dist/index.js");
patchBrowserCc(cc,{refreshModuleHashes:hashes,enablePch:process.env.BOUNTYFORGE_BROWSERCC_PCH==="true"});
// The Ristretto bridge used to broadcast its initial `ready` message to every
// historical staging origin. That is incorrect when an iframe is embedded by
// only one parent and produces cross-origin postMessage errors for the others.
// The bridge already answers an authenticated `hello` with the same payload;
// remove only the eager broadcast and retain the request/response handshake.
const javaBridgePath=join(out,javaBridgeAsset.path);
const javaBridgeSource=readFileSync(javaBridgePath,"utf8");
const readyBroadcast=/for\(let [A-Za-z_$][\w$]* of [A-Za-z_$][\w$]*\)[A-Za-z_$][\w$]*\([A-Za-z_$][\w$]*,\{type:`ready`,javaSplitWorkers:!0,javaFreshReactor:[A-Za-z_$][\w$]*,javaSharedModules:[A-Za-z_$][\w$]*,javaResourceLimits:[A-Za-z_$][\w$]*,javaStaticCompiler:!0\}\);/g;
const readyBroadcastMatches=javaBridgeSource.match(readyBroadcast)||[];
if (readyBroadcastMatches.length === 1) {
  writeFileSync(javaBridgePath,javaBridgeSource.replace(readyBroadcast,"void 0;"));
} else {
  assert.equal(readyBroadcastMatches.length,0,"Expected an unpatched or already-patched Java bridge in "+javaBridgeAsset.path);
  assert.match(javaBridgeSource,/void 0;/,"Java bridge is neither recognized source state");
}
for(const [from,to] of [
 ["host/bountyforge/frame.mjs","bountyforge/frame.mjs"],
 ["host/bountyforge/worker.mjs","bountyforge/worker.mjs"],
 ["host/bountyforge/native-stream.mjs","bountyforge/native-stream.mjs"],
 ["sysroot-index.mjs","bountyforge/vendor/browsercc/dist/bountyforge-sysroot-index.mjs"],
 ["sysroot-reader.mjs","bountyforge/vendor/browsercc/dist/bountyforge-sysroot.mjs"]
])cpSync(join(root,from),join(out,to));
const hash=b=>createHash("sha256").update(b).digest("hex");
const inventory=[];
function scan(dir){
 for(const name of readdirSync(dir).sort()){
  const file=join(dir,name),stat=lstatSync(file);
  if(stat.isDirectory())scan(file);
  else {assert.ok(stat.isFile());const bytes=readFileSync(file);inventory.push({path:file.slice(out.length+1).replaceAll("\\","/"),size:bytes.length,sha256:hash(bytes)});}
 }
}
scan(out);
const after=new Map(inventory.map(x=>[x.path,x]));
for(const entry of original){
 const next=after.get(entry.path);assert.ok(next,"Missing previous asset");
 if(!allowed.has(entry.path))assert.deepEqual(next,entry,"Unexpected runtime change: "+entry.path);
}
const originalPaths=new Set(original.map(x=>x.path));
for(const entry of inventory)if(!originalPaths.has(entry.path))assert.ok(allowed.has(entry.path),"Unexpected new asset");
writeFileSync(join(out,"runtime-inventory.json"),JSON.stringify(inventory,null,2),{flag:"wx"});
verify("verify-package.mjs",out);
verify("verify-native-transfer.mjs",out);
console.log("PASS: native bridge refresh only; compiled toolchains, Java, Python and policy unchanged");
