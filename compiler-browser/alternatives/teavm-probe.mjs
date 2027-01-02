// Run from a checkout with Playwright installed, Java 21 on PATH, and an
// extracted, locally built pinned TeaVM dist in BOUNTYFORGE_TEAVM_DIST.
import {createServer} from "node:http";
import {readFileSync,realpathSync,statSync,mkdtempSync,mkdirSync,writeFileSync,rmSync} from "node:fs";
import {resolve,dirname,join,sep} from "node:path";
import {fileURLToPath} from "node:url";
import {tmpdir} from "node:os";
import {spawnSync} from "node:child_process";
import {chromium,firefox,webkit} from "playwright";
import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {validateOracle} from "../java/java-parity-fixtures.mjs";
import {lambdaCases} from "./lambda-fixtures.mjs";
const dir=dirname(fileURLToPath(import.meta.url));
const vendor=realpathSync(process.env.BOUNTYFORGE_TEAVM_DIST||join(dir,"vendor"));
const backend=process.env.BOUNTYFORGE_TEAVM_BACKEND||"wasm";
assert.ok(["wasm","js"].includes(backend));
for(const file of [...(backend==="js"?["compiler.js"]:["compiler.wasm","compiler.wasm-runtime.js"]),...(!process.env.BOUNTYFORGE_TEAVM_SDK?["compile-classlib-teavm.bin"]:[])])assert.ok(statSync(join(vendor,file)).size>0,file);
const java=process.env.BOUNTYFORGE_JAVA21||"java";
const sdkOverride=process.env.BOUNTYFORGE_TEAVM_SDK?realpathSync(process.env.BOUNTYFORGE_TEAVM_SDK):null;
const compileOnly=process.env.BOUNTYFORGE_TEAVM_COMPILE_ONLY==="true";
const reuse=process.env.BOUNTYFORGE_TEAVM_REUSE==="true";
const sha=b=>createHash("sha256").update(b).digest("hex");
const sdkSha256=sha(readFileSync(sdkOverride||join(vendor,"compile-classlib-teavm.bin")));
let inventorySha256=null,buildProfile=null;
if(backend==="js"){
 const bytes=readFileSync(join(vendor,"probe-inventory.json"));
 inventorySha256=sha(bytes);
 const manifest=JSON.parse(bytes);
 assert.equal(manifest.ref,"87a3a42e47e593bf8f2e8dd5aea341df157a04df");
 assert.equal(manifest.backend,"js");assert.equal(manifest.sdkHash,sdkSha256);
 buildProfile=manifest.profile||"baseline";
 const seen=new Set();
 for(const e of manifest.assets){
   assert.ok(typeof e.path==="string"&&!e.path.includes("\\")&&!e.path.split("/").some(s=>!s||s==="."||s==="..")&&!seen.has(e.path));
   seen.add(e.path);const path=realpathSync(resolve(vendor,e.path));assert.ok(path.startsWith(vendor+sep));
   const b=readFileSync(path);assert.equal(b.length,e.size);assert.equal(sha(b),e.sha256,e.path);
 }
 assert.ok(seen.has("compiler.js")&&seen.has("compile-classlib-teavm.bin"));
}
const focused=process.env.BOUNTYFORGE_TEAVM_LAMBDA_DIAGNOSTIC==="true";
const oraclePath=process.env.BOUNTYFORGE_NATIVE_ORACLE;
if(focused&&oraclePath)throw Error("Unset native oracle for focused lambda diagnostics");
if(focused&&compileOnly)throw Error("Focused lambda diagnostics require native verification");
let oracleSha256=null, parity=[];
if(oraclePath){
 assert.ok(!compileOnly,"Native parity requires execution");
 const bytes=readFileSync(oraclePath);oracleSha256=sha(bytes);
 const cases=validateOracle(JSON.parse(bytes));
 const offset=Number(process.env.BOUNTYFORGE_PARITY_OFFSET||0),count=Number(process.env.BOUNTYFORGE_PARITY_COUNT||250);
 assert.ok(Number.isInteger(offset)&&Number.isInteger(count)&&offset>=0&&count>0&&offset+count<=250);
 parity=cases.slice(offset,offset+count).map(c=>({name:"parity:"+c.id,source:c.source,input:c.stdin,expected:c.expected,exact:true,fixtureSha256:c.sha256}));
}
const version=spawnSync(java,["-version"],{encoding:"utf8",timeout:10000});
if(!compileOnly){assert.equal(version.status,0,JSON.stringify({status:version.status,error:String(version.error??""),stderr:version.stderr}));assert.match(version.stderr,/version "21\./);}
if(compileOnly)console.warn("Compile-only evaluation: native execution is NOT verified.");
else {
 const preflight=mkdtempSync(join(tmpdir(),"bountyforge-java-preflight-"));
 try {
  const source=join(preflight,"Main.java");
  writeFileSync(source,'public class Main { public static void main(String[] args){System.out.println("native-ok");}}');
  const native=spawnSync(java,[source],{encoding:"utf8",timeout:20000,maxBuffer:65536});
  assert.equal(native.status,0,JSON.stringify({error:String(native.error??""),stderr:native.stderr}));
  assert.equal(native.stdout.trim(),"native-ok");
 } finally {rmSync(preflight,{recursive:true,force:true});}
}
const server=createServer((req,res)=>{
 try{
  const path=new URL(req.url,"http://localhost").pathname;
  res.setHeader("Content-Security-Policy","default-src 'none'; script-src 'self' 'wasm-unsafe-eval'; worker-src 'self'; connect-src 'self'; base-uri 'none'; object-src 'none'");
  if(path==="/"){res.setHeader("Content-Type","text/html");res.end("<!doctype html><title>Java compile probe</title>");return;}
  const root=path.startsWith("/vendor/")?vendor:dir;
  if(root===dir&&path!=="/teavm-compile-worker.mjs")throw Error("not found");
  if(path==="/vendor/compile-classlib-teavm.bin"&&sdkOverride){res.setHeader("Content-Type","application/octet-stream");res.end(readFileSync(sdkOverride));return;}
  const f=realpathSync(resolve(root,"."+ (root===vendor?path.slice(7):path)));
  if(!f.startsWith(root+sep)||!statSync(f).isFile())throw Error("not found");
  if(backend==="js"&&root===vendor&&path!=="/vendor/probe-inventory.json"){
    const listed=JSON.parse(readFileSync(join(vendor,"probe-inventory.json"),"utf8")).assets;
    if(!listed.some(e=>resolve(vendor,e.path)===f))throw Error("Unlisted candidate asset");
  }
  res.setHeader("Content-Type",f.endsWith(".wasm")?"application/wasm":/\.(mjs|js)$/.test(f)?"text/javascript":"application/octet-stream");
  res.end(readFileSync(f));
 }catch{res.statusCode=404;res.end();}
});
await new Promise(r=>server.listen(0,"127.0.0.1",r));
const origin="http://127.0.0.1:"+server.address().port;
const browserName=process.env.BOUNTYFORGE_BROWSER||"chromium";
const engine={chromium,firefox,webkit}[browserName];assert.ok(engine);
const count=Number(process.env.BOUNTYFORGE_REPETITIONS||3);assert.ok(Number.isInteger(count)&&count>=1&&count<=100);
const smokeCases=[
 {name:"stdin-collections",source:"import java.util.*; public class Main { public static void main(String[] a){ Scanner s=new Scanner(System.in); PriorityQueue<Integer> q=new PriorityQueue<>(); q.add(s.nextInt()); q.add(42); q.poll(); System.out.println(q.peek()); }}",input:"41\n",expected:"42"},
 {name:"eof",source:"public class Main { public static void main(String[] a) throws Exception { System.out.println(System.in.read()==-1?1:0); }}",input:"",expected:"1"},
 {name:"nested-generics",source:"import java.util.*; public class Main { static class Box<T>{ T value; Box(T v){value=v;} } public static void main(String[] a){ System.out.println(new Box<>(List.of(1,2,3)).value.size()); }}",input:"",expected:"3"},
 {name:"invalid",source:"public class Main { broken }",invalid:true}
];
const cases=focused?lambdaCases:parity.length?parity:smokeCases;
const rounds=focused||parity.length?1:count;
let browser,failed=0,watchdogFailed=false;
const evidence=[];
const report=process.env.BOUNTYFORGE_REPORT||("teavm-probe-"+browserName+"-"+backend+"-"+(reuse?"reuse":"fresh")+(focused?"-lambda":"")+(compileOnly?"-compile-only":"")+".json");
function save(complete=false){
 writeFileSync(report,JSON.stringify({browser:browserName,backend,reuse,strictCsp:true,compileOnly,inventorySha256,buildProfile,sdkSha256,oracleSha256,selected:cases.length,rounds,complete,evidence},null,2));
}
try{
 const options={};
 if(process.env.BOUNTYFORGE_EXECUTABLE_PATH)options.executablePath=process.env.BOUNTYFORGE_EXECUTABLE_PATH;
 browser=await engine.launch(options);
 const page=await browser.newPage();
 await page.route("**/*",route=>new URL(route.request().url()).origin===origin?route.continue():route.abort());
 await page.goto(origin);
 for(let n=0;n<rounds;n++)for(const fixture of cases){
   let watchdog;
   const started=performance.now();
   const result=await Promise.race([new Promise(resolve=>{watchdog=setTimeout(()=>{watchdogFailed=true;resolve({type:"watchdog",message:"Independent Node deadline expired"});},130000);}),page.evaluate(({source,backend,reuse})=>new Promise(resolve=>{
     const id=crypto.randomUUID(), phases=[];
     if(!window.__bfCompiler||window.__bfCompiler.runs>=20){window.__bfCompiler?.worker.terminate();window.__bfCompiler={worker:new Worker("/teavm-compile-worker.mjs",{type:"module"}),runs:0};}
     const session=window.__bfCompiler,worker=session.worker;
     session.runs++;
     const finish=r=>{clearTimeout(timer);worker.onmessage=null;worker.onerror=null;if(!reuse||r.type!=="class-files"){worker.terminate();window.__bfCompiler=null;}resolve({...r,phases});};
     const timer=setTimeout(()=>finish({type:"timeout"}),120000);
     worker.onerror=e=>finish({type:"unavailable",message:e.message});
     worker.onmessage=({data:d})=>{if(d.id!==id)return;if(d.type==="phase"){phases.push(d);return;}finish({...d,files:d.files?.map(f=>({name:f.name,bytes:Array.from(f.bytes)}))});};
     worker.postMessage({id,source,backend,reuse});
   }),{source:fixture.source,backend,reuse})]).finally(()=>clearTimeout(watchdog));
   let pass=false,error,nativeStdout,nativeStderr;
   const temp=mkdtempSync(join(tmpdir(),"bountyforge-teavm-"));
   try{
     assert.ok(!result.phases?.some(p=>p.name==="csp-violation"),"CSP violation during compilation");
     if(buildProfile==="native-sdk-inflate"&&result.sessionReused!==true){
       const fetched=result.phases?.find(p=>p.name==="sdk-fetched")?.ms;
       const inflated=result.phases?.find(p=>p.name==="sdk-inflated")?.ms;
       const indexed=result.phases?.find(p=>p.name==="sdk-indexed")?.ms;
       assert.ok([fetched,inflated,indexed].every(x=>Number.isFinite(x)&&x>=0)&&fetched<=inflated&&inflated<=indexed,"Native SDK inflate path was not executed");
     }
     if(fixture.invalid){assert.equal(result.type,"compile-error");assert.ok(result.diagnostics.some(d=>d.severity==="error"));}
     else{
       assert.equal(result.type,"class-files");
       for(const f of result.files){const path=resolve(temp,f.name);assert.ok(path.startsWith(temp+sep));mkdirSync(dirname(path),{recursive:true});writeFileSync(path,Buffer.from(f.bytes));}
       if(!compileOnly){const run=spawnSync(java,["-cp",temp,"Main"],{input:fixture.input,encoding:"utf8",timeout:10000,maxBuffer:65536});
       nativeStdout=run.stdout;nativeStderr=run.stderr;
       assert.equal(run.status,0,JSON.stringify({status:run.status,error:String(run.error??""),stderr:run.stderr}));assert.equal(fixture.exact?run.stdout.replace(/\r\n/g,"\n"):run.stdout.trim(),fixture.expected);}
     }
     pass=true;
   }catch(e){error=String(e);failed++;}
   finally{rmSync(temp,{recursive:true,force:true});}
   const {files,...summary}=result;
   evidence.push({case:fixture.name,fixtureSha256:fixture.fixtureSha256,round:n+1,pass,error,nativeStdout,nativeStderr,wallMs:Math.round(performance.now()-started),nativeVerified:pass&&!fixture.invalid&&!compileOnly,...summary});
   console.log(pass?(compileOnly?"COMPILE-ONLY PASS":"PASS"):"FAIL",fixture.name,n+1,result.elapsedMs??"",error??result.message??"");
   save();
   if(focused&&!pass)console.error(JSON.stringify({fixture:fixture.name,type:result.type,message:result.message,stack:result.stack,diagnostics:result.diagnostics,phases:result.phases,error},null,2));
   if(watchdogFailed)throw Error("Independent watchdog failure; partial evidence saved");
 }
 save(true);
}finally{if(watchdogFailed){await Promise.race([browser?.close(),new Promise(r=>setTimeout(r,5000))]);server.close();process.exit(1);}await browser?.close();await new Promise(r=>server.close(r));}
if(failed)process.exitCode=1;
