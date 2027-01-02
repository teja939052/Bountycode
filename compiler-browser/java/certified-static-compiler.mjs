// Accept only the exact, locally certified compile-only artifact. No network.
import {readFileSync,realpathSync,lstatSync,mkdirSync,writeFileSync} from "node:fs";
import {join,resolve,sep,dirname} from "node:path";
import {createHash} from "node:crypto";
import {gunzipSync} from "node:zlib";
import assert from "node:assert/strict";
import {validateOracle} from "./java-parity-fixtures.mjs";
import {lambdaCases} from "../alternatives/lambda-fixtures.mjs";
const sha=b=>createHash("sha256").update(b).digest("hex");
const readJson=p=>JSON.parse(readFileSync(p,"utf8"));
export function loadCertifiedCompiler(certDir,oracleFile,sdkHash){
 const cert=realpathSync(certDir),root=realpathSync(join(cert,"candidate"));
 const manifestBytes=readFileSync(join(root,"probe-inventory.json"));
 const manifest=JSON.parse(manifestBytes),inventorySha256=sha(manifestBytes);
 assert.equal(manifest.ref,"87a3a42e47e593bf8f2e8dd5aea341df157a04df");
 assert.equal(manifest.backend,"js");
 assert.equal(manifest.projection,"javac-class-files-only-v1");
 assert.ok(manifest.weakReferenceDependencyRepair==="referent-edge-v1"||manifest.teavmVersion==="0.13.0","Require repaired candidate");
 assert.match(sdkHash||"",/^[a-f0-9]{64}$/,"Supply verified SDK hash");
 assert.equal(manifest.sdkHash,sdkHash);
 const assets=new Map();
 assert.ok(Array.isArray(manifest.assets)&&manifest.assets.length<=128);
 for(const e of manifest.assets){
  assert.ok(typeof e.path==="string"&&!e.path.includes("\\")&&!e.path.split("/").some(s=>!s||s==="."||s==="..")&&!assets.has(e.path));
  const p=resolve(root,e.path);
  assert.ok(lstatSync(p).isFile()&&realpathSync(p).startsWith(root+sep));
  assert.ok(Number.isSafeInteger(e.size)&&e.size>0&&e.size<=25*1024*1024);
  const bytes=readFileSync(p);assert.equal(bytes.length,e.size);assert.equal(sha(bytes),e.sha256,e.path);
  assets.set(e.path,bytes);
 }
 assert.ok(assets.has("compiler.js")&&assets.has("compile-classlib-teavm.bin"));
 assert.equal(sha(assets.get("compile-classlib-teavm.bin")),sdkHash);
 const nativeSdkInflate=manifest.profile==="native-sdk-inflate";
 if(nativeSdkInflate){
  const compressed=assets.get("compile-classlib-teavm.bin");
  const decoded=gunzipSync(compressed,{maxOutputLength:64*1024*1024});
  assert.ok(decoded.length>0&&compressed.readUInt32LE(compressed.length-4)===decoded.length);
  assert.equal(manifest.decodedSdk?.size,decoded.length);
  assert.equal(manifest.decodedSdk?.sha256,sha(decoded));
 }

 const oracleBytes=readFileSync(oracleFile),oracleSha256=sha(oracleBytes),fixtures=validateOracle(JSON.parse(oracleBytes));
 function report(name,reuse,selected,rounds){
  const r=readJson(join(cert,name));
  assert.equal(r.complete,true,name);assert.equal(r.backend,"js",name);
  assert.equal(r.reuse,reuse,name);assert.equal(r.strictCsp,true,name);assert.equal(r.compileOnly,false,name);
  assert.equal(r.inventorySha256,inventorySha256,name);assert.equal(r.sdkSha256,sdkHash,name);
  assert.equal(r.buildProfile,manifest.profile||"baseline",name);
  assert.equal(r.selected,selected,name);assert.equal(r.rounds,rounds,name);
  assert.equal(r.evidence.length,selected*rounds,name);
  assert.ok(r.evidence.every(e=>e.pass===true&&!e.error&&!e.phases?.some(p=>p.name==="csp-violation")),name);
  if(nativeSdkInflate)for(const e of r.evidence.filter(e=>e.sessionReused!==true)){
   const [fetched,inflated,indexed]=["sdk-fetched","sdk-inflated","sdk-indexed"].map(n=>e.phases?.find(p=>p.name===n)?.ms);
   assert.ok([fetched,inflated,indexed].every(x=>Number.isFinite(x)&&x>=0)&&fetched<=inflated&&inflated<=indexed,name+": native SDK path not verified");
  }

  return r;
 }
 const smokeNames=new Map([["stdin-collections","42"],["eof","1"],["nested-generics","3"],["invalid",null]]);
 for(const reuse of [false,true]){
  const name=reuse?"reuse":"fresh",r=report(name+"-smoke.json",reuse,4,2);
  for(let round=1;round<=2;round++)for(const [label,expected] of smokeNames){
   const rows=r.evidence.filter(e=>e.round===round&&e.case===label);
   assert.equal(rows.length,1,label);
   if(expected===null){assert.equal(rows[0].type,"compile-error");assert.ok(rows[0].diagnostics.some(d=>d.severity==="error"));}
   else{assert.equal(rows[0].nativeVerified,true);assert.equal(rows[0].nativeStdout?.trim(),expected);}
  }
  const l=report("lambda-"+name+".json",reuse,18,1);
  for(const f of lambdaCases){
   const rows=l.evidence.filter(e=>e.case===f.name);assert.equal(rows.length,1,f.name);
   assert.equal(rows[0].nativeVerified,true);assert.equal(rows[0].nativeStdout?.trim(),f.expected,f.name);
  }
  if(reuse)assert.ok(l.evidence.some(e=>e.sessionReused===true));
 }
 const p=report("parity.json",true,250,1);
 assert.equal(p.oracleSha256,oracleSha256);
 for(const f of fixtures){
  const rows=p.evidence.filter(e=>e.case==="parity:"+f.id);
  assert.equal(rows.length,1,f.id);const e=rows[0];
  assert.equal(e.fixtureSha256,f.sha256);assert.equal(e.nativeVerified,true);assert.equal(e.type,"class-files");
  assert.equal(e.nativeStdout?.replace(/\r\n/g,"\n"),f.expected,f.id);
  assert.ok(Number.isFinite(e.elapsedMs)&&e.elapsedMs>=0,f.id);
 }
 return {assets,manifestBytes,inventorySha256,oracleSha256,sdkHash,profile:manifest.profile};
}
export function installCertifiedCompiler(candidate,entry,workerFile){
 const dest=join(entry,"teavm-"+candidate.inventorySha256);
 mkdirSync(dest,{recursive:true});
 for(const [path,bytes] of candidate.assets){
  const target=join(dest,"vendor",path);mkdirSync(dirname(target),{recursive:true});writeFileSync(target,bytes);
 }
 const worker=readFileSync(workerFile,"utf8");
 const anchor="const VERIFIED_SDK = null;";
 assert.equal(worker.split(anchor).length,2,"Static compiler verification anchor changed");
 const sdk=candidate.assets.get("compile-classlib-teavm.bin");
 assert.ok(sdk&&sha(sdk)===candidate.sdkHash,"Certified SDK bytes changed");
 writeFileSync(join(dest,"worker.mjs"),worker.replace(anchor,
   "const VERIFIED_SDK = "+JSON.stringify({size:sdk.length,sha256:candidate.sdkHash})+";"));
 writeFileSync(join(dest,"runtime-asset-read.mjs"),readFileSync(new URL("./runtime-asset-read.mjs",import.meta.url)));
 writeFileSync(join(dest,"probe-inventory.json"),candidate.manifestBytes);
 writeFileSync(join(dest,"qualification.json"),JSON.stringify({scope:"compile-only native-reference parity; runtime qualification still required",inventorySha256:candidate.inventorySha256,oracleSha256:candidate.oracleSha256,sdkHash:candidate.sdkHash,profile:candidate.profile},null,2));
}
