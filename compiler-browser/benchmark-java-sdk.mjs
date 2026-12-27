// Isolated browser compile-only equivalence comparison against the pinned original.
import {chromium} from "playwright";
import {readFileSync} from "node:fs";
import {resolve,extname} from "node:path";
import {createHash} from "node:crypto";
import assert from "node:assert/strict";
import {javaParityFixtures} from "./java/java-parity-fixtures.mjs";
const [base,candidate]=process.argv.slice(2);assert(base&&candidate);
const fixtures=javaParityFixtures().filter((_,i)=>process.env.BOUNTYFORGE_FULL_JAVA_PARITY==="true"||i%10===0);
const syntaxError={id:"syntax-error",source:"public class Main {public static void main(String[] a){ int x = ; }}"};
const jobs=[...fixtures.slice(0,12),syntaxError,...fixtures.slice(12)];
const hash=b=>createHash("sha256").update(b).digest("hex");
const browser=await chromium.launch({...(process.env.BOUNTYFORGE_CHROMIUM_PATH?{executablePath:process.env.BOUNTYFORGE_CHROMIUM_PATH}:{}),args:["--no-sandbox","--disable-dev-shm-usage"]});
const outputs=[];
const tamper=process.env.BOUNTYFORGE_TAMPER_JAVA_SDK==="true";
try{
 for(const rootArg of tamper?[candidate]:[base,candidate]){
  const root=resolve(rootArg),inventory=readFileSync(resolve(root,"runtime-inventory.json"));
  const entries=new Map(JSON.parse(inventory).map(e=>[e.path,e]));
  for(const [p,e] of entries){const b=readFileSync(resolve(root,p));assert.equal(b.length,e.size);assert.equal(hash(b),e.sha256);}
  const worker=[...entries.keys()].find(p=>/^ristretto\/bountyforge\/teavm-[a-f0-9]{64}\/worker\.mjs$/.test(p));
  assert(worker);
  const origin="https://bountyforge-sdk.invalid",context=await browser.newContext({serviceWorkers:"block"});
  const blocked=[];
  try{
   await context.route("**/*",route=>{
     const url=new URL(route.request().url()),path=url.pathname.slice(1);
     if(url.origin===origin&&path==="test")return route.fulfill({contentType:"text/html",body:"<!doctype html><title>Compiler parity</title>",headers:{"content-security-policy":"default-src 'none'; script-src 'self'; worker-src 'self'; connect-src 'self'"}});
     if(tamper&&url.origin===origin&&path.endsWith("/compile-classlib-teavm.bin")){
       const bytes=readFileSync(resolve(root,path));bytes[bytes.length-1]^=1;
       return route.fulfill({body:bytes,contentType:"application/octet-stream",headers:{"cache-control":"no-store"}});
     }
     if(url.origin===origin&&entries.has(path))return route.fulfill({path:resolve(root,path),contentType:[".mjs",".js"].includes(extname(path))?"text/javascript":"application/octet-stream",headers:{"cache-control":"no-store","content-security-policy":"default-src 'none'; script-src 'self'; connect-src 'self'"}});
     blocked.push(url.href);return route.abort();
   });
   const page=await context.newPage();await page.goto(origin+"/test");
   const results=[];
   for(let i=0;i<(tamper?1:jobs.length);i++){
    const job=jobs[i];
    const r=await page.evaluate(async({job,worker,i})=>{
     if(i%20===0||!window.worker){window.worker?.terminate();window.worker=new Worker("/"+worker,{type:"module"});}
     return await new Promise((resolve,reject)=>{
       const start=performance.now(),stages={};
       const timer=setTimeout(()=>reject(Error("Compiler timed out")),30000);
       window.worker.onerror=e=>{clearTimeout(timer);reject(Error(e.message));};
       window.worker.onmessage=({data})=>{
         if(data.id!==job.id)return;
         if(data.type==="phase"){stages[data.name]=data.ms;return;}
         clearTimeout(timer);
         resolve({type:data.type,diagnostics:data.diagnostics??[],files:data.files?.map(f=>({name:f.name,bytes:Array.from(f.bytes)})),message:data.message,ms:performance.now()-start,stages,sessionReused:data.sessionReused});
       };
       window.worker.postMessage({id:job.id,source:job.source,backend:"js",reuse:true});
     });
    },{job,worker,i});
    if(tamper){assert.equal(r.type,"unavailable");assert.equal(r.files,undefined);assert.match(r.message,/integrity|compress|gzip|checksum/i);console.log(JSON.stringify({tamperRejected:true,message:r.message,ms:r.ms}));break;}
    assert.equal(r.type,job===syntaxError?"compile-error":"class-files",r.message??job.id);
    const record={id:job.id,type:r.type,diagnostics:r.diagnostics,files:r.files?.map(f=>({name:f.name,sha256:hash(Buffer.from(f.bytes))})).sort((a,b)=>a.name.localeCompare(b.name)),ms:r.ms,stages:r.stages,sessionReused:r.sessionReused};
    console.log(JSON.stringify({version:hash(inventory),...record}));results.push(record);
   }
   assert.deepEqual(blocked,[]);outputs.push({version:hash(inventory),results});
  }finally{await context.close();}
 }
 if(!tamper){
 for(let i=0;i<jobs.length;i++){
  const fields=r=>[r.id,r.type,r.diagnostics,r.files];
  assert.deepEqual(fields(outputs[0].results[i]),fields(outputs[1].results[i]),jobs[i].id);
 }
 console.log(JSON.stringify({bytecodeParity:fixtures.length,diagnosticParity:1,outputs}));
 }
}finally{await browser.close();}
