// Real controlled Chromium regression, isolated localhost only. The server
// deliberately waits for the browser to receive chunk one before sending two;
// a service worker awaiting cache.put would otherwise deadlock the fetch.
import {createServer} from "node:http";
import {readFileSync} from "node:fs";
import assert from "node:assert/strict";
import {chromium} from "playwright";
const worker=readFileSync(new URL("./host/runtime-service-worker.js",import.meta.url));
const asset="/ristretto/runtime/probe.wasm";
let requestCount=0,releaseTail,gateTail=true,current="old";
const tail=new Promise(resolve=>releaseTail=resolve);
const sockets=new Set();
const server=createServer(async(req,res)=>{
 if(req.url==="/"){
   res.setHeader("Content-Type","text/html");res.end("<!doctype html><title>Runtime cache regression</title>");return;
 }
 if(req.url==="/runtime-service-worker.js"){
   res.setHeader("Content-Type","text/javascript");res.setHeader("Cache-Control","no-store");res.end(worker);return;
 }
 if(req.url!==asset){res.statusCode=404;res.end();return;}
 requestCount++;
 res.setHeader("Content-Type","application/wasm");
 res.setHeader("X-Content-Type-Options","nosniff");
 res.setHeader("Cache-Control","no-store");
 if(gateTail){
   res.write("first");
   await tail;
   if(!res.destroyed)res.end("-last");
 } else res.end(current);
});
server.on("connection",socket=>{sockets.add(socket);socket.on("close",()=>sockets.delete(socket));});
await new Promise(resolve=>server.listen(0,"127.0.0.1",resolve));
const origin="http://127.0.0.1:"+server.address().port;
let browser;
try{
 browser=await chromium.launch();
 const context=await browser.newContext();
 const page=await context.newPage();
 await page.goto(origin);
 assert.equal(await page.evaluate(()=>isSecureContext),true);
 await page.evaluate(async()=>{
   await navigator.serviceWorker.register("/runtime-service-worker.js",{scope:"/"});
   await navigator.serviceWorker.ready;
 });
 await page.waitForFunction(()=>!!navigator.serviceWorker.controller,{},{timeout:15000});
 const delayed=page.evaluate(async path=>{
   const response=await fetch(path);
   const reader=response.body.getReader();
   let prefix="";
   while(prefix.length<5){
     const {value,done}=await reader.read();
     if(done)throw Error("Missing first chunk");
     prefix+=new TextDecoder().decode(value);
   }
   window.__runtimeProbeReader=reader;
   return prefix;
 },asset);
 let timer;
 let chunk;
 try{
   chunk=await Promise.race([delayed,new Promise((_r,reject)=>{timer=setTimeout(()=>reject(Error("Foreground response blocked until cache write completes")),10000);})]);
 }finally{clearTimeout(timer);releaseTail();}
 assert.equal(chunk,"first");
 assert.equal(await page.evaluate(async()=>{
   const reader=window.__runtimeProbeReader,parts=[];
   for(;;){const {value,done}=await reader.read();if(done)break;parts.push(new TextDecoder().decode(value));}
   return parts.join("");
 }),"-last");
 await page.waitForFunction(async path=>{
   const cache=await caches.open("bountyforge-runtime-assets-v1");
   const response=await cache.match(path);
   return response&&await response.text()==="first-last";
 },asset,{timeout:10000});
 gateTail=false;current="fresh";
 assert.equal(await page.evaluate(async path=>await (await fetch(path)).text(),asset),"first-last");
 assert.equal(requestCount,1);
 assert.equal(await page.evaluate(async path=>await (await fetch(path,{cache:"reload"})).text(),asset),"fresh");
 assert.equal(requestCount,2);
 await page.waitForFunction(async path=>{
   const cache=await caches.open("bountyforge-runtime-assets-v1");
   const response=await cache.match(path);return response&&await response.text()==="fresh";
 },asset,{timeout:10000});
 current="no-store";
 assert.equal(await page.evaluate(async path=>await (await fetch(path,{cache:"no-store"})).text(),asset),"no-store");
 assert.equal(requestCount,3);
 assert.equal(await page.evaluate(async path=>await (await fetch(path)).text(),asset),"fresh");
 assert.equal(requestCount,3);
 await context.close();
 console.log("PASS controlled Chromium first chunk before tail/cache write, cache hit, reload, no-store");
}finally{
 releaseTail();
 await browser?.close();
 for(const socket of sockets)socket.destroy();
 await new Promise(resolve=>server.close(resolve));
}
