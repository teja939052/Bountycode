// Generate trusted driver plans for the exact two browser practice profiles.
import {chromium} from "playwright";
import {readFileSync,writeFileSync} from "node:fs";
import {resolve,extname} from "node:path";
import {gunzipSync} from "node:zlib";
import {createHash} from "node:crypto";
import assert from "node:assert/strict";
const [parent,output]=process.argv.slice(2);assert(parent&&output);
const root=resolve(parent),hash=b=>createHash("sha256").update(b).digest("hex");
const inventory=readFileSync(resolve(root,"runtime-inventory.json"));
assert.equal(hash(inventory),"a48c881dd96ef1719653a09170f754b68936eee9bab12b079138a80a2db68e6e");
const entries=new Map(JSON.parse(inventory).map(e=>[e.path,e]));
for(const [p,e] of entries){const b=readFileSync(resolve(root,p));assert.equal(b.length,e.size);assert.equal(hash(b),e.sha256);}
const chunks=JSON.parse(readFileSync(resolve(root,"bountyforge/runtime-chunks.json")));
const asset=chunks.assets.find(e=>e.asset.endsWith("/clang.wasm"));
const wasm=Buffer.concat(asset.chunks.map(c=>{const b=gunzipSync(readFileSync(resolve(root,"bountyforge",c.path)));assert.equal(hash(b),c.sha256);return b;}));
assert.equal(hash(wasm),asset.sha256);
const browser=await chromium.launch({...(process.env.BOUNTYFORGE_CHROMIUM_PATH?{executablePath:process.env.BOUNTYFORGE_CHROMIUM_PATH}:{}),args:["--no-sandbox","--disable-dev-shm-usage"]});
try{
 const context=await browser.newContext({serviceWorkers:"block"});
 const origin="https://bountyforge-driver.invalid";
 await context.route("**/*",route=>{
   const url=new URL(route.request().url()),path=url.pathname.slice(1);
   if(url.origin!==origin)return route.abort();
   if(path==="build")return route.fulfill({contentType:"text/html",body:"<!doctype html><title>Driver plans</title>"});
   if(path==="clang.wasm")return route.fulfill({contentType:"application/wasm",body:wasm});
   if(!entries.has(path))return route.abort();
   return route.fulfill({path:resolve(root,path),contentType:[".js",".mjs"].includes(extname(path))?"text/javascript":"application/octet-stream"});
 });
 const page=await context.newPage();await page.goto(origin+"/build");
 const plans=await page.evaluate(async()=>{
   const {getCompilerInvocation}=await import("/bountyforge/vendor/browsercc/dist/index.js");
   const clangModule=await WebAssembly.compileStreaming(fetch("/clang.wasm"));
   const result=[];
   for(const [fileName,flags] of [
     ["main.c",["-std=c17","-O0","-Wl,--max-memory=67108864"]],
     ["main.cpp",["-std=c++17","-O0","-fno-exceptions","-Wl,--max-memory=67108864"]]
   ]){
     const invocation=await getCompilerInvocation(fileName,"int main(){return 0;}",flags,{clangModule});
     result.push({fileName,flags,invocation});
   }
   return result;
 });
 writeFileSync(output,JSON.stringify(plans,null,2)+"\n",{flag:"wx"});
 console.log(JSON.stringify(plans));
}finally{await browser.close();}
