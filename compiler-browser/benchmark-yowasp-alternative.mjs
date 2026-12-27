// Local-only independent browser Clang experiment; no changes to active runtime.
import {chromium} from "playwright";
import {readFileSync,readdirSync} from "node:fs";
import {resolve,extname} from "node:path";
import {createHash} from "node:crypto";
import assert from "node:assert/strict";
const [runtimeArg,packageArg]=process.argv.slice(2);
assert(runtimeArg&&packageArg,"usage: node benchmark-yowasp-alternative.mjs RUNTIME PACKAGE_ROOT");
const root=resolve(runtimeArg),pkg=resolve(packageArg),gen=resolve(pkg,"gen");
const manifest=JSON.parse(readFileSync(resolve(pkg,"package.json")));
assert.equal(manifest.name,"@yowasp/clang");assert.equal(manifest.version,"22.0.0-git20695-13");
const hash=b=>createHash("sha256").update(b).digest("hex");
const entries=new Map(JSON.parse(readFileSync(resolve(root,"runtime-inventory.json"))).map(e=>[e.path,e]));
const altFiles=Object.fromEntries(readdirSync(gen).map(name=>{const b=readFileSync(resolve(gen,name));return [name,{bytes:b.length,sha256:hash(b)}];}));
const code=`
import {runClang} from "./bundle.js";
self.onmessage=async({data})=>{
  let stderr="";
  try{
    const file=data.language==="c"?"main.c":"main.cc";
    const args=[data.language==="c"?"clang":"clang++",file,"-o","main.wasm",data.language==="c"?"-std=c17":"-std=c++17","-O0","-Wl,--max-memory=67108864"];
    if(data.language==="cpp")args.push("-fno-exceptions");
    const result=await runClang(args,{[file]:data.source},{stderr:b=>{if(b)stderr+=new TextDecoder().decode(b);}});
    const bytes=result["main.wasm"];
    if(!(bytes instanceof Uint8Array))throw Error("Compiler did not produce executable bytes");
    self.postMessage({bytes,stderr},[bytes.buffer]);
  }catch(error){self.postMessage({error:String(error),stderr});}
};
`;
const browser=await chromium.launch({...(process.env.BOUNTYFORGE_CHROMIUM_PATH?{executablePath:process.env.BOUNTYFORGE_CHROMIUM_PATH}:{}),args:["--no-sandbox","--disable-dev-shm-usage"]});
const results=[];
try{
 for(const language of ["c","cpp"]){
  const context=await browser.newContext({serviceWorkers:"block"}),origin="https://bountyforge-alt.invalid",blocked=[];
  try{
   await context.route("**/*",route=>{
    const url=new URL(route.request().url()),p=url.pathname.slice(1),headers={"cache-control":"no-store","content-security-policy":"default-src 'none'; script-src 'self' 'wasm-unsafe-eval'; worker-src 'self'; connect-src 'self'"};
    if(url.origin===origin&&p==="test")return route.fulfill({contentType:"text/html",body:"<!doctype html><title>Alternative toolchain</title>",headers});
    if(url.origin===origin&&p==="alt/driver.mjs")return route.fulfill({body:code,contentType:"text/javascript",headers});
    if(url.origin===origin&&p.startsWith("alt/")&&Object.hasOwn(altFiles,p.slice(4)))return route.fulfill({path:resolve(gen,p.slice(4)),contentType:extname(p)===".js"?"text/javascript":extname(p)===".wasm"?"application/wasm":"application/octet-stream",headers});
    if(url.origin===origin&&entries.has(p)){const bytes=readFileSync(resolve(root,p));assert.equal(hash(bytes),entries.get(p).sha256);return route.fulfill({body:bytes,contentType:extname(p)===".js"||extname(p)===".mjs"?"text/javascript":"application/octet-stream",headers});}
    blocked.push(url.href);return route.abort();
   });
   const page=await context.newPage();await page.goto(origin+"/test");
   for(const n of [3,7]){
    const source=language==="c"?`#include <stdio.h>\nint main(){int x;static int count=0;if(scanf("%d",&x)!=1)return 1;printf("%d %d\\n",x+${n},++count);}`:`#include <iostream>\n#include <vector>\nint main(){int x;static int count=0;std::cin>>x;std::vector<int> v{x,${n}};std::cout<<v[0]+v[1]<<" "<<++count<<"\\n";}`;
    const r=await page.evaluate(async({language,source})=>{
     const start=performance.now();
     if(!window.compiler)window.compiler=new Worker("/alt/driver.mjs",{type:"module"});
     const wait=(worker,request,ignore)=>new Promise((resolve,reject)=>{
       const timer=setTimeout(()=>reject(Error("worker timeout")),45000);
       worker.onerror=e=>{clearTimeout(timer);reject(Error(e.message));};
       worker.onmessage=({data})=>{if(ignore?.(data))return;clearTimeout(timer);resolve(data);};
       worker.postMessage(request);
     });
     try{
       const compiled=await wait(window.compiler,{language,source});const compileMs=performance.now()-start;
       if(compiled.error)return {...compiled,compileMs};
       if(!window.guest)window.guest=new Worker("/bountyforge/cc-guest.mjs",{type:"module"});
       const output=await wait(window.guest,{bytes:compiled.bytes,stdin:"4\n"},d=>d.type==="running");
       return {compileMs,totalMs:performance.now()-start,result:output.result};
     }catch(error){return {error:String(error),totalMs:performance.now()-start};}
    },{language,source});
    const passed=r.result?.success===true&&r.result.stdout===`${4+n} 1\n`;
    results.push({language,edit:n,passed,...r});console.log(JSON.stringify(results.at(-1)));
    if(!passed)break;
   }
   assert.deepEqual(blocked,[]);
  }finally{await context.close();}
 }
}finally{await browser.close();}
console.log(JSON.stringify({package:manifest.name,version:manifest.version,assets:altFiles,results}));
