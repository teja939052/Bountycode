// Compile exact public starter and example programs using the verified browser
// toolchain itself. Do not execute or cache arbitrary student submissions.
import {chromium} from "playwright";
import {readFileSync,writeFileSync,mkdirSync,existsSync} from "node:fs";
import {createHash} from "node:crypto";
import {resolve,extname} from "node:path";
import assert from "node:assert/strict";
import {publicCompilerStarters} from "./public-compiler-starters.mjs";
const [parentArg,outputArg]=process.argv.slice(2);
assert(parentArg&&outputArg,"Usage: node build-starter-artifacts.mjs VERIFIED_RUNTIME NEW_OUTPUT");
const root=resolve(parentArg),out=resolve(outputArg);
assert(!existsSync(out));
const inventory=readFileSync(resolve(root,"runtime-inventory.json"));
const sha=bytes=>createHash("sha256").update(bytes).digest("hex");
assert.equal(sha(inventory),"a48c881dd96ef1719653a09170f754b68936eee9bab12b079138a80a2db68e6e");
const entries=new Map(JSON.parse(inventory).map(e=>[e.path,e]));
for(const [path,e] of entries){
  assert(!path.includes("\\")&&!path.split("/").some(p=>!p||p==="."||p===".."));
  const bytes=readFileSync(resolve(root,path));
  assert.equal(bytes.length,e.size,path);assert.equal(sha(bytes),e.sha256,path);
}
const staticWorker=[...entries.keys()].find(p=>/^ristretto\/bountyforge\/teavm-[a-f0-9]{64}\/worker\.mjs$/.test(p));
assert(staticWorker);
const jobs=publicCompilerStarters();
const browser=await chromium.launch({...(process.env.BOUNTYFORGE_CHROMIUM_PATH?{executablePath:process.env.BOUNTYFORGE_CHROMIUM_PATH}:{}),args:["--no-sandbox","--disable-dev-shm-usage"]});
const origin="https://bountyforge-artifact.invalid";
const types={".mjs":"text/javascript",".js":"text/javascript",".json":"application/json",".wasm":"application/wasm",".zip":"application/zip"};
const catalog=[];
mkdirSync(out,{recursive:true});
try {
  const context=await browser.newContext({serviceWorkers:"block"});
  await context.route("**/*",route=>{
    const url=new URL(route.request().url());
    if(url.origin!==origin)return route.abort();
    if(url.pathname==="/build")return route.fulfill({contentType:"text/html",body:"<!doctype html><title>Verified starter artifact build</title>"});
    const path=url.pathname.slice(1);
    if(!entries.has(path))return route.abort();
    return route.fulfill({path:resolve(root,path),contentType:types[extname(path)]??"application/octet-stream"});
  });
  const page=await context.newPage();
  await page.goto(origin+"/build");
  for(const job of jobs){
    const result=await page.evaluate(async({job,staticWorker})=>{
      const java=job.language==="java";
      window.workers??={};
      const key=java?"java":"native";
      const worker=window.workers[key]??=new Worker("/"+(java?staticWorker:"bountyforge/worker.mjs"),{type:"module"});
      return await new Promise((resolve,reject)=>{
        const timer=setTimeout(()=>reject(Error("Compiler build deadline")),120000);
        const end=(fn,data)=>{clearTimeout(timer);worker.onmessage=null;worker.onerror=null;fn(data);};
        worker.onerror=e=>end(reject,Error(e.message));
        worker.onmessage=({data})=>{
          if(java&&data.type==="class-files")end(resolve,data.files.map(f=>Array.from(f.bytes)));
          else if(!java&&data.type==="compiled-program")end(resolve,Array.from(data.bytes));
          else if(["result","unavailable","compile-error"].includes(data.type))end(reject,Error(JSON.stringify(data).slice(0,2000)));
        };
        worker.postMessage(java?{id:job.id,source:job.source,backend:"js",reuse:true}:{type:"compile-only",language:job.language,code:job.source,stdin:""});
      });
    },{job,staticWorker});
    const bytes=job.language==="java"?Buffer.from(JSON.stringify(result)):Buffer.from(result);
    assert(bytes.length>8&&bytes.length<=8*1024*1024);
    if(job.language!=="java")assert(WebAssembly.validate(bytes));
    else assert(result.length>0&&result.every(x=>x[0]===202&&x[1]===254&&x[2]===186&&x[3]===190&&x[6]===0&&x[7]===65));
    const hash=sha(bytes);
    const file=hash+"."+(job.language==="java"?"json":"wasm");
    if(!existsSync(resolve(out,file)))writeFileSync(resolve(out,file),bytes,{flag:"wx"});
    catalog.push({...job,file,size:bytes.length,sha256:hash});
    console.log(JSON.stringify({id:job.id,language:job.language,size:bytes.length,sha256:hash}));
  }
  writeFileSync(resolve(out,"catalog.json"),JSON.stringify(catalog,null,2)+"\n",{flag:"wx"});
}finally{await browser.close();}
