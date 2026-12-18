// Evidence consistency gate only. It does not execute tests or authorize deployment.
import {readFileSync,readdirSync} from "node:fs";
import {join,resolve} from "node:path";
import {createHash} from "node:crypto";
import {execFileSync} from "node:child_process";
import {fileURLToPath} from "node:url";
import assert from "node:assert/strict";
import {validateOracle} from "./java/java-parity-fixtures.mjs";
import {functionLabels} from "./cc-function-fixtures.mjs";
const [packageDir,oracleFile,reportDir]=process.argv.slice(2);
if(!packageDir||!oracleFile||!reportDir)throw Error("Usage: node check-browser-evidence.mjs PACKAGE_DIR NATIVE_ORACLE REPORT_DIR");
const sha=bytes=>createHash("sha256").update(bytes).digest("hex");
const inventorySha=sha(readFileSync(join(packageDir,"runtime-inventory.json")));
execFileSync(process.execPath,[fileURLToPath(new URL("./verify-package.mjs",import.meta.url)),resolve(packageDir)],{stdio:"inherit",env:{...process.env,BOUNTYFORGE_SKIP_JAVA:"false"}});
const oracleBytes=readFileSync(oracleFile),oracleSha=sha(oracleBytes);
const fixtures=validateOracle(JSON.parse(oracleBytes.toString("utf8")));
const expected=new Map(fixtures.map(f=>["parity:"+f.id,f]));
const reports=readdirSync(reportDir).filter(n=>n.endsWith(".json")).map(name=>({name,...JSON.parse(readFileSync(join(reportDir,name),"utf8"))}));
const browsers=["chromium","firefox","webkit"];
const securityLabels=["managed heap exhaustion","heap recovery","output bound","output recovery","execution timeout"].map(s=>"security:"+s);
const stressLabels=["compile miss","cache hit","cache hit changed stdin","invalid syntax","recover after compile error","isolation miss","isolation hit","infinite loop","recover after timeout","recovery cache hit"];
const policyLabels=["native","java"].flatMap(l=>["strict headers","authorized frame and worker isolation","untrusted frame blocked"].map(s=>l+":"+s));
let originPair;
let featureMode;
function common(r){
 assert.equal(r.complete,true,r.name+": incomplete");
 assert.equal(r.inventorySha256,inventorySha,r.name+": runtime inventory differs");
 assert.ok(Array.isArray(r.evidence)&&r.evidence.length>0,r.name+": no evidence");
 assert.ok(r.evidence.every(e=>e.pass===true&&!e.error),r.name+": failed cases");
 assert.notEqual(r.ignoredCertificateErrors,true,r.name+": insecure TLS");
 assert.notEqual(r.ignoreCertificateErrors,true,r.name+": insecure TLS");
 const pair=JSON.stringify([r.app,r.host]);
 assert.ok(typeof r.app==="string"&&typeof r.host==="string"&&r.app.startsWith("https://")&&r.host.startsWith("https://")&&r.app!==r.host);
 if(originPair===undefined)originPair=pair;else assert.equal(pair,originPair,"Origin mismatch");
}
function smoke(r){
 common(r);
 assert.equal(r.splitJava,true,r.name+": not split Java");
 assert.equal(r.resourceLimits,true,r.name+": no bounded Java");
 assert.equal(r.expectMethodProfile,false,r.name+": diagnostic runtime");
 assert.equal(r.staticJava,true,r.name+": release requires certified static Java compiler");
 const flags=JSON.stringify([r.sharedJavaModules,r.resourceLimits,r.staticJava]);
 if(featureMode===undefined)featureMode=flags;else assert.equal(flags,featureMode,"Runtime mode mismatch");
 for(const e of r.evidence)assert.ok(Number.isFinite(e.durationMs)&&e.durationMs>=0,r.name+": invalid duration");
}
function single(browser,mode,policy=false){
 const matches=reports.filter(r=>r.browser===browser&&(policy?r.scope==="actual-runner-browser-policy":r.mode===mode));
 assert.equal(matches.length,1,browser+" "+mode+": expected exactly one report");
 return matches[0];
}
function labels(r,wanted){
 const actual=r.evidence.map(e=>e.label).sort();
 assert.deepEqual(actual,[...wanted].sort(),r.name+": missing, duplicate or unexpected cases");
}
for(const browser of browsers){
 const p=single(browser,"policy",true);common(p);labels(p,policyLabels);
 const parity=reports.filter(r=>r.browser===browser&&r.mode==="java-parity");
 assert.ok(parity.length,browser+": missing parity");
 const seen=new Set();
 for(const r of parity){
   smoke(r);
   assert.equal(r.oracleSha256,oracleSha,r.name+": oracle mismatch");
   assert.ok(Array.isArray(r.parity?.selected));
   labels(r,r.parity.selected.map(f=>"parity:"+f.id));
   for(const f of r.parity.selected){
     const key="parity:"+f.id;assert.equal(expected.get(key)?.sha256,f.sha256,r.name+": stale fixture");
   }
   for(const e of r.evidence){
     const ref=expected.get(e.label);
     assert.ok(ref&&!seen.has(e.label),r.name+": duplicate or unknown fixture");
     seen.add(e.label);
     assert.equal(e.result?.success,true,e.label);
     assert.equal(e.result?.exit_code,0,e.label);
     assert.equal(e.result?.class_cache_hit,0,e.label);
     if(r.staticJava)assert.ok(Number.isFinite(e.profile?.staticCompileMs)&&e.profile.staticCompileMs>=0,e.label+": missing static compiler telemetry");
     assert.equal(e.result?.stdout?.replace(/\r\n/g,"\n"),ref.expected,e.label);
   }
 }
 assert.equal(seen.size,250,browser+": incomplete parity coverage");
 const stress=single(browser,"java-stress");smoke(stress);
 labels(stress,Array.from({length:10},(_,i)=>stressLabels.map(x=>"stress-"+String(i+1).padStart(2,"0")+":"+x)).flat());
 for(const e of stress.evidence.filter(e=>e.label.endsWith(":infinite loop"))){
    assert.equal(e.result?.exit_code,124);
    assert.ok(e.phases?.some(p=>p.phase==="running"||p.phase==="executing"),"Timeout before execution");
 }
 const security=single(browser,"java-security");smoke(security);labels(security,securityLabels);
 const oom=security.evidence.find(e=>e.label==="security:managed heap exhaustion");
 assert.equal(oom.result?.success,true);assert.equal(oom.result?.stdout?.trim(),"OOM");
 const overflow=security.evidence.find(e=>e.label==="security:output bound");
 assert.equal(overflow.result?.success,false);assert.notEqual(overflow.result?.exit_code,124);
 assert.ok(overflow.result.stdout.length+overflow.result.stderr.length<=65536);
 const warm=single(browser,"cc-warm");common(warm);assert.equal(warm.expectCcSplit,true,"Split worker required");
 const functionReport=single(browser,"cc-function");common(functionReport);assert.equal(functionReport.expectCcSplit,true,"Split worker required");
 assert.equal(warm.evidence.length,20,"Incomplete warm suite");
 assert.equal(functionReport.evidence.length,["c","cpp"].reduce((n,l)=>n+functionLabels(l).length,0),"Incomplete function suite");
 for(const lang of ["c","cpp"]){
  const cases=warm.evidence.filter(e=>e.language===lang);
  labels({...warm,evidence:cases},["cc:cold-session","cc:warm-changed-stdin","cc:warm-edited-source","cc:warm-isolation-first","cc:warm-isolation-repeat","cc:warm-invalid-syntax","cc:warm-error-recovery","cc:warm-infinite loop","cc:warm-after-timeout","cc:warm-replacement"]);
  const timeout=cases.find(e=>e.label==="cc:warm-infinite loop");assert.equal(timeout.result?.cc_guest_timeout,true);assert.equal(timeout.result?.exit_code,124);assert.ok(timeout.phases?.some(p=>p.phase==="executing"));
  for(const label of ["cc:warm-changed-stdin","cc:warm-isolation-repeat","cc:warm-after-timeout"]){const e=cases.find(e=>e.label===label);assert.equal(e.result?.success,true);assert.equal(e.profile?.programCacheHit,1);assert.equal(e.profile?.browserccCompileAndLinkMs,undefined);}
  for(const label of ["cc:warm-edited-source","cc:warm-replacement"]){const e=cases.find(e=>e.label===label);assert.equal(e.result?.success,true);assert.equal(e.profile?.programCacheHit,0);assert.ok(Number.isFinite(e.profile?.browserccCompileAndLinkMs));}
  const funcs=functionReport.evidence.filter(e=>e.language===lang);labels({...functionReport,evidence:funcs},functionLabels(lang));
  for(const e of funcs){assert.equal(e.result?.success,true);assert.equal(e.profile?.programCacheHit,e.label.endsWith(":1")?0:1);}
 }
 const basic=single(browser,"correctness");smoke(basic);assert.equal(basic.expectCcSplit,true,"Four-language report must use split C/C++");
 for(const lang of ["c","cpp","python","java"]){
   for(const label of ["stdin and standard libraries","empty input EOF","compile error","infinite loop"]){
     const hits=basic.evidence.filter(e=>e.language===lang&&e.label===label);
     assert.equal(hits.length,1,browser+" "+lang+" "+label);
   }
 }
 for(const label of ["compile-once execute-many (miss)","compile-once execute-many (hit)","Java function harness (miss)","Java function harness (hit)"]){
   assert.equal(basic.evidence.filter(e=>e.language==="java"&&e.label===label).length,1,label);
 }
 assert.equal(basic.evidence.filter(e=>e.language==="java"&&e.label==="static state and filesystem isolation").length,2);
 console.log("PASS evidence consistency:",browser);
}
console.log("Desktop evidence consistency PASS. NOT production approval: independently verify provenance, performance, actual guest sandbox, physical Android, official grading, and deployment review.");
