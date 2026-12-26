// Capture only the pristine, never-executed Python interpreter from a verified
// immutable runtime in a fresh browser context. Output is an experimental asset.
import {chromium} from "playwright";
import {readFileSync,writeFileSync} from "node:fs";
import {createHash} from "node:crypto";
import {gzipSync} from "node:zlib";
import {resolve,extname} from "node:path";
import assert from "node:assert/strict";
const [rootArg,outputArg]=process.argv.slice(2);
assert(rootArg&&outputArg,"Usage: node capture-python-bootstrap.mjs VERIFIED_PACKAGE NEW_GZIP");
const root=resolve(rootArg);
const inventory=JSON.parse(readFileSync(resolve(root,"runtime-inventory.json")));
const files=new Map(inventory.map(x=>[x.path,x]));
const hash=bytes=>createHash("sha256").update(bytes).digest("hex");
for(const [path,file] of files){
  assert(!path.includes("\\")&&!path.split("/").some(x=>!x||x==="."||x===".."));
  const bytes=readFileSync(resolve(root,path));
  assert.equal(bytes.length,file.size,path);assert.equal(hash(bytes),file.sha256,path);
}
const origin="https://bountyforge-bootstrap.invalid";
const type={".mjs":"text/javascript",".js":"text/javascript",".wasm":"application/wasm",".json":"application/json",".zip":"application/zip"};
const browser=await chromium.launch({executablePath:process.env.BOUNTYFORGE_CHROMIUM_PATH,args:["--no-sandbox","--disable-dev-shm-usage"]});
try {
  const context=await browser.newContext({serviceWorkers:"block",acceptDownloads:true});
  const page=await context.newPage();
  await context.route("**/*",route=>{
    const url=new URL(route.request().url());
    if(url.origin!==origin)return route.abort();
    if(url.pathname==="/capture")return route.fulfill({contentType:"text/html",body:"<!doctype html><title>Pristine Python bootstrap capture</title>"});
    const path=url.pathname.slice(1);
    if(!files.has(path))return route.abort();
    return route.fulfill({path:resolve(root,path),contentType:type[extname(path)]??"application/octet-stream"});
  });
  const chunks=[];
  await page.exposeBinding("captureChunk",(_source,encoded)=>{chunks.push(Buffer.from(encoded,"base64"));});
  await page.goto(origin+"/capture");
  const result=await page.evaluate(async()=>{
    const worker=new Worker("/bountyforge/worker.mjs",{type:"module"});
    const image=await new Promise((resolve,reject)=>{
      let bytes;
      const timer=setTimeout(()=>{worker.terminate();reject(Error("Bootstrap capture deadline"));},90000);
      worker.onmessage=({data})=>{
        if(data.type==="python-bootstrap")bytes=data.bytes;
        if(data.type==="prefetch-ready"){
          clearTimeout(timer);worker.terminate();
          if(bytes instanceof Uint8Array&&bytes.length<=32*1024*1024)resolve(bytes);
          else reject(Error("No valid bootstrap snapshot"));
        }
        if(data.type==="prefetch-failed"||data.type==="unavailable"||data.type==="result"){clearTimeout(timer);worker.terminate();reject(Error("Bootstrap failed"));}
      };
      worker.onerror=e=>{clearTimeout(timer);worker.terminate();reject(Error(e.message));};
      worker.postMessage({type:"prefetch",language:"python",capture:true});
    });
    // Send bounded chunks from the isolated capture page, not a JSON array
    // of tens of millions of integers.
    for(let offset=0;offset<image.length;offset+=32768){
      await window.captureChunk(btoa(String.fromCharCode(...image.subarray(offset,offset+32768))));
    }
    return image.length;
  });
  const raw=Buffer.concat(chunks);
  assert.equal(raw.length,result);
  const compressed=gzipSync(raw,{level:9});
  assert(compressed.length<=16*1024*1024);
  writeFileSync(outputArg,compressed,{flag:"wx"});
  console.log(JSON.stringify({rawBytes:raw.length,rawSha256:hash(raw),gzipBytes:compressed.length,gzipSha256:hash(compressed),browser:browser.version()}));
}finally{await browser.close();}
