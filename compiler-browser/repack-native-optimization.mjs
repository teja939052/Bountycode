// Refresh only the JavaScript native bridge of a verified, compressed package.
// Never rebuild or change the original compiled Clang, LLD or Java assets.
import {execFileSync} from "node:child_process";
import {createHash} from "node:crypto";
import {cpSync,existsSync,lstatSync,mkdirSync,readFileSync,readdirSync,realpathSync,writeFileSync} from "node:fs";
import {dirname,join,resolve,sep} from "node:path";
import assert from "node:assert/strict";
import {patchBrowserCc} from "./browsercc-patch.mjs";
import {splitSysrootTransfer} from "./sysroot-pack.mjs";
import {prepareDisposable} from "./java/prepare-disposable.mjs";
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
const repackParents=(process.env.BOUNTYFORGE_REPACK_PARENTS||"").split(",").map(value=>value.trim()).filter(Boolean);
for(const value of repackParents){const url=new URL(value);assert.equal(url.protocol,"https:");assert.equal(url.href,url.origin+"/");}
const javaHtml=readFileSync(join(source,"ristretto/bountyforge/index.html"),"utf8");
const javaBridgeAsset=original.find(entry=>entry.path.startsWith("ristretto/assets/")&&entry.path.endsWith(".js")&&javaHtml.includes('"/'+entry.path+'"')&&readFileSync(join(source,entry.path),"utf8").includes("javaSplitWorkers"));
assert.ok(javaBridgeAsset,"Could not locate the generated Java bridge bundle");
const allowed=new Set(["bountyforge/frame.mjs","bountyforge/worker.mjs","bountyforge/cc-guest.mjs","bountyforge/native-stream.mjs",
 "bountyforge/vendor/browsercc/dist/index.js","bountyforge/vendor/browsercc/dist/bountyforge-sysroot-index.mjs",
 "bountyforge/vendor/browsercc/dist/bountyforge-sysroot.mjs",javaBridgeAsset.path,
 "bountyforge/config.mjs","host-policy.json","_headers"]);
const sourceCc=join(source,"bountyforge/vendor/browsercc/dist/index.js");
const sysrootMatch=readFileSync(sourceCc,"utf8").match(/^const BOUNTYFORGE_SYSROOT = (.+);$/m);
assert.ok(sysrootMatch,"Certified BrowserCC package is missing its sysroot descriptor");
const existingSysroot=JSON.parse(sysrootMatch[1]);
for (const file of [existingSysroot.file,...(existingSysroot.chunks||[]).map(chunk=>chunk.file)])
  if (file) allowed.add("bountyforge/vendor/browsercc/dist/"+file);
mkdirSync(out);
for(const entry of original){
 const path=join(out,entry.path);mkdirSync(dirname(path),{recursive:true});
 cpSync(join(source,entry.path),path,{errorOnExist:true,force:false});
}
const cc=join(out,"bountyforge/vendor/browsercc/dist/index.js");
const sysrootDescriptor=existingSysroot.chunks?.length
  ? existingSysroot
  : splitSysrootTransfer(dirname(cc),existingSysroot);
for (const file of (sysrootDescriptor.chunks||[]).map(chunk=>chunk.file))
  if (file) allowed.add("bountyforge/vendor/browsercc/dist/"+file);
patchBrowserCc(cc,{refreshModuleHashes:hashes,sysrootDescriptor,enablePch:process.env.BOUNTYFORGE_BROWSERCC_PCH==="true",lldLibOnly:process.env.BOUNTYFORGE_BROWSERCC_LLD_LIB_ONLY==="true"});
// The Ristretto bridge used to broadcast its initial `ready` message to every
// historical staging origin. That is incorrect when an iframe is embedded by
// only one parent and produces cross-origin postMessage errors for the others.
// The bridge already answers an authenticated `hello` with the same payload;
// remove only the eager broadcast and retain the request/response handshake.
const javaBridgePath=join(out,javaBridgeAsset.path);
let javaBridgeSource=readFileSync(javaBridgePath,"utf8");
if(process.env.BOUNTYFORGE_JAVA_PREPARE_EMPTY==="true"){
 const runner="ristretto/assets/runner.worker-obtgtqwn.js";
 const prepared=prepareDisposable(javaBridgeSource,readFileSync(join(out,runner),"utf8"));
 allowed.add(runner);
 javaBridgeSource=prepared.bridge;
 writeFileSync(join(out,runner),prepared.runner);
}
if(repackParents.length){
 const parentPattern=/var ([A-Za-z_$][\w$]*)=\[((?:`[^`]*`,?)*)\],r=\[\]/;
 const match=javaBridgeSource.match(parentPattern);
 assert.ok(match,"Could not locate generated Java parent allowlist");
 const existing=[...match[2].matchAll(/`([^`]*)`/g)].map(item=>item[1]);
 const parents=[...new Set([...existing,...repackParents])];
 const encoded=parents.map(value=>"`"+value+"`").join(",");
 javaBridgeSource=javaBridgeSource.replace(parentPattern,`var ${match[1]}=[${encoded}],r=[]`);
}
const readyBroadcast=/for\(let [A-Za-z_$][\w$]* of [A-Za-z_$][\w$]*\)[A-Za-z_$][\w$]*\([A-Za-z_$][\w$]*,\{type:`ready`,javaSplitWorkers:!0,javaFreshReactor:[A-Za-z_$][\w$]*,javaSharedModules:[A-Za-z_$][\w$]*,javaResourceLimits:[A-Za-z_$][\w$]*,javaStaticCompiler:!0\}\);/g;
const readyBroadcastMatches=javaBridgeSource.match(readyBroadcast)||[];
if (readyBroadcastMatches.length === 1) {
  javaBridgeSource=javaBridgeSource.replace(readyBroadcast,"void 0;");
} else {
  assert.equal(readyBroadcastMatches.length,0,"Expected an unpatched or already-patched Java bridge in "+javaBridgeAsset.path);
  assert.match(javaBridgeSource,/void 0;/,"Java bridge is neither recognized source state");
}
writeFileSync(javaBridgePath,javaBridgeSource);
for(const [from,to] of [
 ["host/bountyforge/frame.mjs","bountyforge/frame.mjs"],
 ["host/bountyforge/worker.mjs","bountyforge/worker.mjs"],
 ["host/bountyforge/cc-guest.mjs","bountyforge/cc-guest.mjs"],
 ["host/bountyforge/native-stream.mjs","bountyforge/native-stream.mjs"],
 ["sysroot-index.mjs","bountyforge/vendor/browsercc/dist/bountyforge-sysroot-index.mjs"],
 ["sysroot-reader.mjs","bountyforge/vendor/browsercc/dist/bountyforge-sysroot.mjs"]
])cpSync(join(root,from),join(out,to));
// The runtime is deployed below /bountyforge and /ristretto on Pages. Keep
// immutable caching aligned with the actual public URL paths; the old
// root-relative rules silently fell back to max-age=0 for every toolchain
// asset, defeating the browser cache after a cold run.
const headersPath=join(out,"_headers");
let headersSource=readFileSync(headersPath,"utf8");
headersSource=headersSource
  .replace(/^\/vendor\/\*/gm,"/bountyforge/vendor/*")
  .replace(/^\/runtime\/\*/gm,"/bountyforge/runtime/*")
  .replace(/\/bountyforge\/runtime\/\*\n  Cache-Control: public, max-age=31536000, immutable\n\n\/bountyforge\/\n/g,
    "/bountyforge/runtime/*\n  Cache-Control: public, max-age=31536000, immutable\n\n/ristretto/runtime/*\n  Cache-Control: public, max-age=31536000, immutable\n\n/ristretto/assets/*\n  Cache-Control: public, max-age=31536000, immutable\n\n/ristretto/bountyforge/*.js\n  Cache-Control: public, max-age=31536000, immutable\n\n/ristretto/bountyforge/*.wasm\n  Cache-Control: public, max-age=31536000, immutable\n\n/bountyforge/\n");
writeFileSync(headersPath,headersSource);
if(repackParents.length){
 const configPath=join(out,"bountyforge/config.mjs");
 const config=readFileSync(configPath,"utf8");
 const existing=JSON.parse(config.match(/allowedParents = (\[[^\n]+\])/)[1]);
 const parents=[...new Set([...existing,...repackParents])];
 writeFileSync(configPath,config.replace(/allowedParents = \[[^\n]+\]/,`allowedParents = ${JSON.stringify(parents)}`));
 const policyPath=join(out,"host-policy.json");
 const policy=JSON.parse(readFileSync(policyPath,"utf8"));
 policy.parents=[...new Set([...(policy.parents||[]),...repackParents])];
 const cspParents=[...new Set([...(policy.csp?.match(/frame-ancestors ([^;]+)/)?.[1].split(/\s+/)||[]),...policy.parents])];
 if(policy.csp) policy.csp=policy.csp.replace(/frame-ancestors [^;]+/,`frame-ancestors ${cspParents.join(" ")}`);
 writeFileSync(policyPath,JSON.stringify(policy,null,2));
 const headers=readFileSync(headersPath,"utf8");
 const marker=/frame-ancestors ([^;]+);/;
 const headerMatch=headers.match(marker);
 assert.ok(headerMatch,"Runtime headers missing frame-ancestors policy");
 const headerParents=[...new Set([...headerMatch[1].split(/\s+/),...repackParents])];
 writeFileSync(headersPath,headers.replace(marker,`frame-ancestors ${headerParents.join(" ")};`));
}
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
 const next=after.get(entry.path);
 if(!next){assert.ok(allowed.has(entry.path),"Missing previous asset: "+entry.path);continue;}
 if(!allowed.has(entry.path))assert.deepEqual(next,entry,"Unexpected runtime change: "+entry.path);
}
const originalPaths=new Set(original.map(x=>x.path));
for(const entry of inventory)if(!originalPaths.has(entry.path))assert.ok(allowed.has(entry.path),"Unexpected new asset");
writeFileSync(join(out,"runtime-inventory.json"),JSON.stringify(inventory,null,2),{flag:"wx"});
verify("verify-package.mjs",out);
verify("verify-native-transfer.mjs",out);
console.log("PASS: verified bridge refresh, compiled toolchain binaries unchanged");
