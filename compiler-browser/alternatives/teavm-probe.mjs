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
const dir=dirname(fileURLToPath(import.meta.url));
const vendor=realpathSync(process.env.BOUNTYFORGE_TEAVM_DIST||join(dir,"vendor"));
const backend=process.env.BOUNTYFORGE_TEAVM_BACKEND||"wasm";
assert.ok(["wasm","js"].includes(backend));
for(const file of [...(backend==="js"?["compiler.js"]:["compiler.wasm","compiler.wasm-runtime.js"]),...(!process.env.BOUNTYFORGE_TEAVM_SDK?["compile-classlib-teavm.bin"]:[])])assert.ok(statSync(join(vendor,file)).size>0,file);
const java=process.env.BOUNTYFORGE_JAVA21||"java";
const sdkOverride=process.env.BOUNTYFORGE_TEAVM_SDK?realpathSync(process.env.BOUNTYFORGE_TEAVM_SDK):null;
const compileOnly=process.env.BOUNTYFORGE_TEAVM_COMPILE_ONLY==="true";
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
  res.setHeader("Content-Type",f.endsWith(".wasm")?"application/wasm":/\.(mjs|js)$/.test(f)?"text/javascript":"application/octet-stream");
  res.end(readFileSync(f));
 }catch{res.statusCode=404;res.end();}
});
await new Promise(r=>server.listen(0,"127.0.0.1",r));
const origin="http://127.0.0.1:"+server.address().port;
const browserName=process.env.BOUNTYFORGE_BROWSER||"chromium";
const engine={chromium,firefox,webkit}[browserName];assert.ok(engine);
const count=Number(process.env.BOUNTYFORGE_REPETITIONS||3);assert.ok(Number.isInteger(count)&&count>=1&&count<=100);
const cases=[
 {name:"stdin-collections",source:"import java.util.*; public class Main { public static void main(String[] a){ Scanner s=new Scanner(System.in); PriorityQueue<Integer> q=new PriorityQueue<>(); q.add(s.nextInt()); q.add(42); q.poll(); System.out.println(q.peek()); }}",input:"41\n",expected:"42"},
 {name:"eof",source:"public class Main { public static void main(String[] a) throws Exception { System.out.println(System.in.read()==-1?1:0); }}",input:"",expected:"1"},
 {name:"nested-generics",source:"import java.util.*; public class Main { static class Box<T>{ T value; Box(T v){value=v;} } public static void main(String[] a){ System.out.println(new Box<>(List.of(1,2,3)).value.size()); }}",input:"",expected:"3"},
 {name:"invalid",source:"public class Main { broken }",invalid:true}
];
let browser,failed=0;
const evidence=[];
try{
 browser=await engine.launch();
 const page=await browser.newPage();
 await page.route("**/*",route=>new URL(route.request().url()).origin===origin?route.continue():route.abort());
 await page.goto(origin);
 for(let n=0;n<count;n++)for(const fixture of cases){
   const result=await page.evaluate(({source,backend})=>new Promise(resolve=>{
     const id=crypto.randomUUID(), phases=[];
     const worker=new Worker("/teavm-compile-worker.mjs",{type:"module"});
     const finish=r=>{clearTimeout(timer);worker.terminate();resolve({...r,phases});};
     const timer=setTimeout(()=>finish({type:"timeout"}),120000);
     worker.onerror=e=>finish({type:"unavailable",message:e.message});
     worker.onmessage=({data:d})=>{if(d.id!==id)return;if(d.type==="phase"){phases.push(d);return;}finish({...d,files:d.files?.map(f=>({name:f.name,bytes:Array.from(f.bytes)}))});};
     worker.postMessage({id,source,backend});
   }),{source:fixture.source,backend});
   let pass=false,error;
   const temp=mkdtempSync(join(tmpdir(),"bountyforge-teavm-"));
   try{
     if(fixture.invalid){assert.equal(result.type,"compile-error");assert.ok(result.diagnostics.some(d=>d.severity==="error"));}
     else{
       assert.equal(result.type,"class-files");
       for(const f of result.files){const path=resolve(temp,f.name);assert.ok(path.startsWith(temp+sep));mkdirSync(dirname(path),{recursive:true});writeFileSync(path,Buffer.from(f.bytes));}
       if(!compileOnly){const run=spawnSync(java,["-cp",temp,"Main"],{input:fixture.input,encoding:"utf8",timeout:10000,maxBuffer:65536});
       assert.equal(run.status,0,JSON.stringify({status:run.status,error:String(run.error??""),stderr:run.stderr}));assert.equal(run.stdout.trim(),fixture.expected);}
     }
     pass=true;
   }catch(e){error=String(e);failed++;}
   finally{rmSync(temp,{recursive:true,force:true});}
   const {files,...summary}=result;
   evidence.push({case:fixture.name,round:n+1,pass,error,nativeVerified:pass&&!fixture.invalid&&!compileOnly,...summary});
   console.log(pass?(compileOnly?"COMPILE-ONLY PASS":"PASS"):"FAIL",fixture.name,n+1,result.elapsedMs??"",error??result.message??"");
   writeFileSync("teavm-probe-"+browserName+"-"+backend+"-"+(sdkOverride?"custom-sdk":"default-sdk")+(compileOnly?"-compile-only":"")+".json",JSON.stringify({browser:browserName,backend,sdk:sdkOverride,strictCsp:true,compileOnly,evidence},null,2));
 }
}finally{await browser?.close();await new Promise(r=>server.close(r));}
if(failed)process.exitCode=1;
