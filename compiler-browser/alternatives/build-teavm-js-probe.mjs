// Bounded, build-time-only alternate frontend experiment. No student code.
import {execFileSync} from "node:child_process";
import {existsSync,realpathSync,mkdirSync,readdirSync,lstatSync,readFileSync,writeFileSync,copyFileSync} from "node:fs";
import {join,resolve,dirname,relative,sep} from "node:path";
import {createHash} from "node:crypto";
import {gunzipSync} from "node:zlib";
import assert from "node:assert/strict";
import {projectCompileOnly,files as projectionFiles,scopeListenerPath,repairWeakReferenceDependencies,nativeSdkInflateProjection,sdkArchivePath,PIN} from "./teavm-compile-only-patch.mjs";
const [checkout,verifiedSdk,output]=process.argv.slice(2);
if(!checkout||!verifiedSdk||!output)throw Error("Usage: node build-teavm-js-probe.mjs PINNED_TEAVM_CHECKOUT VERIFIED_JAVA21_SDK NEW_OUTPUT_DIR");
if(process.platform==="win32")throw Error("Use WSL/Linux with native Java 21 and Node in the same filesystem namespace");
const root=realpathSync(checkout), sdk=realpathSync(verifiedSdk),out=resolve(output);
const ref=PIN;
const git=args=>execFileSync("git",args,{cwd:root,encoding:"utf8"}).trim();
assert.equal(git(["rev-parse","HEAD"]),ref);
assert.equal(git(["status","--porcelain","--untracked-files=no"]),"","Use an isolated checkout with no tracked edits");
assert.ok(!existsSync(out),"Output must be new");
assert.match(execFileSync("java",["--version"],{encoding:"utf8"}),/^(openjdk|java) 21([.\s]|$)/);
const sdkBytes=readFileSync(sdk);
const sdkHash=createHash("sha256").update(sdkBytes).digest("hex");
assert.match(process.env.BOUNTYFORGE_TEAVM_SDK_SHA256||"",/^[a-f0-9]{64}$/,"Supply independently verified SDK hash");
assert.equal(sdkHash,process.env.BOUNTYFORGE_TEAVM_SDK_SHA256,"SDK hash mismatch");
// The pinned JS target has no explicit process memory setting. Gradle's
// default 512 MiB heap exhausted in the first real build. Keep one JVM for
// generation and one Gradle worker; do not blindly retry a crashed JVM.
const heapMiB=Number(process.env.BOUNTYFORGE_TEAVM_BUILD_HEAP_MIB||2048);
assert.ok(Number.isInteger(heapMiB)&&heapMiB>=1024&&heapMiB<=4096,"Build heap must be 1024–4096 MiB");
if(process.platform==="linux"){
 const mem=readFileSync("/proc/meminfo","utf8");
 const available=Number(mem.match(/^MemAvailable:\s+(\d+) kB/m)?.[1])/1024;
 assert.ok(Number.isFinite(available)&&available>=heapMiB+768,
   "Insufficient available Linux memory for the selected Gradle heap plus 768 MiB headroom. Recover WSL or use a larger build machine.");
 console.log("Linux available MiB:",Math.floor(available),"Gradle heap MiB:",heapMiB);
}
const profile=process.env.BOUNTYFORGE_TEAVM_JS_PROFILE||"baseline";
assert.ok(["baseline","no-dedupe","readable","diagnostic","diagnostic-no-dedupe","scope-listener-retention","weak-reference-dependency","native-sdk-inflate","stable-0.13.0"].includes(profile),"Invalid JS build profile");
const disableLambdaDeduplication=profile==="no-dedupe"||profile==="diagnostic-no-dedupe";
const diagnostic=profile.startsWith("diagnostic");
// Retain the previous profile name as an alias for the replacement repair.
const nativeSdkInflate=profile==="native-sdk-inflate";
const scopeListenerRetention=profile==="scope-listener-retention"||profile==="weak-reference-dependency"||nativeSdkInflate;
let decodedSdk=null;
if(nativeSdkInflate){
 const decoded=gunzipSync(sdkBytes,{maxOutputLength:64*1024*1024});
 assert.ok(decoded.length>0&&sdkBytes.readUInt32LE(sdkBytes.length-4)===decoded.length,"Invalid single-member SDK length");
 decodedSdk={size:decoded.length,sha256:createHash("sha256").update(decoded).digest("hex")};
}
const readable=diagnostic||profile==="readable"||scopeListenerRetention;
const stableBackend=profile==="stable-0.13.0";
const versionPath="gradle/libs.versions.toml";
const patchedPaths=[...projectionFiles,...(scopeListenerRetention?[scopeListenerPath]:[]),...(stableBackend?[versionPath]:[]),...(nativeSdkInflate?[sdkArchivePath]:[])];
const started=Date.now();
const jvmArgs="-Xmx"+heapMiB+"m -XX:MaxMetaspaceSize=512m -Dfile.encoding=UTF-8";
const gradleArgs=[":compiler:generateJavaScript","-Pteavm.js.moduleType=ES2015","-Pteavm.js.targetFileName=compiler.js",
 "-Dorg.gradle.jvmargs="+jvmArgs,"--max-workers=1","--no-parallel","--no-daemon","--console=plain","--stacktrace","--rerun-tasks"];
// Readable preserves baseline optimization and runtime checks; diagnostic
// additionally changes optimization and strictness. Do not conflate them.
if(readable)gradleArgs.push("-Pteavm.js.obfuscated=false","-Pteavm.js.sourceMap=true","-Pteavm.debugInformation=true");
if(diagnostic)gradleArgs.push("-Pteavm.js.optimization=NONE","-Pteavm.js.strict=true");
console.log("JavaScript build profile:",profile,"Gradle JS build arguments:",JSON.stringify(gradleArgs));
// Patch only the clean pinned research checkout and restore the exact bytes,
// even after an ordinary Gradle failure. Never change an existing user edit.
// A machine-level crash can interrupt finally; preserve the patch evidence.
const snapshots=Object.fromEntries(patchedPaths.map(path=>[path,readFileSync(join(root,path))]));
for(const path of patchedPaths){
 const expected=git(["rev-parse",ref+":"+path]);
 const actual=git(["hash-object",path]);
 assert.equal(actual,expected,"Pinned source differs: "+path);
}
const projected=projectCompileOnly(Object.fromEntries(projectionFiles.map(path=>[path,snapshots[path].toString("utf8").replace(/\r\n/g,"\n")])),{disableLambdaDeduplication});
if(scopeListenerRetention)projected[scopeListenerPath]=repairWeakReferenceDependencies(snapshots[scopeListenerPath].toString("utf8").replace(/\r\n/g,"\n"));
if(nativeSdkInflate)Object.assign(projected,nativeSdkInflateProjection(projected[projectionFiles[0]],snapshots[sdkArchivePath].toString("utf8").replace(/\r\n/g,"\n")));
if(stableBackend){
 const original=snapshots[versionPath].toString("utf8");
 const anchor='teavm = "0.13.0-dev-2"';
 assert.equal(original.split(anchor).length,2,"Pinned version catalog changed");
 projected[versionPath]=original.replace(anchor,'teavm = "0.13.0"');
 console.log("Stable TeaVM 0.13.0 backend; upstream WeakReference fix included; OpenJDK 21 revision unchanged");
}
const projectionEvidence=Object.fromEntries(patchedPaths.map(path=>[path,{
 originalSha256:createHash("sha256").update(snapshots[path]).digest("hex"),
 modifiedSha256:createHash("sha256").update(projected[path]).digest("hex")
}]));
const patchPath=out+".compile-only.patch";
assert.ok(!existsSync(patchPath),"Projection evidence already exists; use a new output directory");
mkdirSync(dirname(out),{recursive:true});
try{
 for(const path of patchedPaths)writeFileSync(join(root,path),projected[path]);
 writeFileSync(patchPath,execFileSync("git",["diff","--",...patchedPaths],{cwd:root,encoding:"utf8"}));
 console.log("Compiling Java-to-class-file-only projection; nested WASM generator removed.");
 execFileSync("./gradlew",gradleArgs,{cwd:root,stdio:"inherit",timeout:1800000});
}finally{
 for(const path of patchedPaths)writeFileSync(join(root,path),snapshots[path]);
}
assert.equal(git(["status","--porcelain","--untracked-files=no"]),"","Research source restoration failed");
const matches=[];
function find(dir){
 for(const e of readdirSync(dir,{withFileTypes:true})){
   const p=join(dir,e.name);
   if(e.isDirectory())find(p);
   else if(e.isFile()&&e.name==="compiler.js"&&lstatSync(p).mtimeMs>=started-2000)matches.push(p);
 }
}
find(join(root,"compiler","build"));
assert.equal(matches.length,1,"Expected exactly one newly generated compiler.js");
const sourceDir=dirname(matches[0]);
mkdirSync(out,{recursive:true});
const assets=[];
function record(path){
 const b=readFileSync(join(out,path));
 assets.push({path,size:b.length,sha256:createHash("sha256").update(b).digest("hex")});
}
function copy(dir){
 for(const e of readdirSync(dir,{withFileTypes:true})){
   const p=join(dir,e.name);
   if(e.isDirectory())copy(p);
   else if(e.isFile()){
     const rel=relative(sourceDir,p);
     if(rel==="compile-classlib-teavm.bin"||rel==="probe-inventory.json")continue;
     if(!/\.(js|mjs|wasm|json|bin|map)$/.test(rel))continue;
     const dest=join(out,rel);mkdirSync(dirname(dest),{recursive:true});copyFileSync(p,dest);record(rel.split(sep).join("/"));
   }else throw Error("Unexpected generated entry: "+p);
 }
}
copy(sourceDir);
copyFileSync(sdk,join(out,"compile-classlib-teavm.bin"));record("compile-classlib-teavm.bin");
writeFileSync(join(out,"probe-inventory.json"),JSON.stringify({scope:"research-only",backend:"js",ref,sdkHash,projection:"javac-class-files-only-v1",profile,teavmVersion:stableBackend?"0.13.0":"0.13.0-dev-2",disableLambdaDeduplication,diagnostic,readable,scopeListenerRetention,weakReferenceDependencyRepair:scopeListenerRetention?"referent-edge-v1":null,projectionEvidence,decodedSdk,assets},null,2));
console.log("Built candidate assets only. Strict-CSP native parity probe is still required:",out);
