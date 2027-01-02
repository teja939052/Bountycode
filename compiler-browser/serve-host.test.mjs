import test from "node:test";
import assert from "node:assert/strict";
import {mkdtempSync,mkdirSync,writeFileSync,rmSync,symlinkSync} from "node:fs";
import {tmpdir} from "node:os";
import {join} from "node:path";
import {spawn} from "node:child_process";
import {createServer} from "node:net";
import {fileURLToPath} from "node:url";
test("portable host serves only the runtime roots plus exact registration scripts",async()=>{
 const root=mkdtempSync(join(tmpdir(),"bountyforge-host-test-"));
 let server;
 try{
   mkdirSync(join(root,"bountyforge"));mkdirSync(join(root,"ristretto"));
   for(const [name,content] of [["host-policy.json",JSON.stringify({csp:"default-src 'self'"} )],["runtime-inventory.json","[]"],["runtime-register.mjs","export const fixture=1;"],["runtime-service-worker.js","// trusted worker"],["bountyforge/index.html","test frame"],["ristretto/asset.wasm","asset"],["private.txt","private"]])writeFileSync(join(root,name),content);
   symlinkSync(join(root,"private.txt"),join(root,"bountyforge","escape.txt"));
   const probe=createServer();
   await new Promise(resolve=>probe.listen(0,"127.0.0.1",resolve));
   const port=probe.address().port;await new Promise(resolve=>probe.close(resolve));
   server=spawn(process.execPath,[fileURLToPath(new URL("./serve-host.mjs",import.meta.url))],{env:{...process.env,BOUNTYFORGE_ROOT:root,HOST:"127.0.0.1",PORT:String(port),TLS_KEY:"",TLS_CERT:""},stdio:["ignore","pipe","pipe"]});
   await new Promise((resolve,reject)=>{
     const timer=setTimeout(()=>reject(Error("host launch timeout")),5000);
     server.stdout.on("data",chunk=>{if(chunk.toString().includes("static host ready")){clearTimeout(timer);resolve();}});
     server.on("exit",code=>{clearTimeout(timer);reject(Error("host exited "+code));});
   });
   const base="http://127.0.0.1:"+port;
   for(const path of ["/runtime-register.mjs","/runtime-service-worker.js","/runtime-inventory.json","/host-policy.json","/bountyforge/","/ristretto/asset.wasm"]){
     const res=await fetch(base+path);assert.equal(res.status,200,path);assert.equal(res.headers.get("content-security-policy"),"default-src 'self'");
   }
   const sw=await fetch(base+"/runtime-service-worker.js");assert.match(sw.headers.get("content-type"),/javascript/);assert.equal(sw.headers.get("cache-control"),"no-cache");
   for(const path of ["/private.txt","/bountyforge/escape.txt","/bountyforge/%2e%2e%2fprivate.txt","/runtime-service-worker.js/extra"]){
     assert.equal((await fetch(base+path)).status,404,path);
   }
   assert.equal((await fetch(base+"/runtime-register.mjs",{method:"POST"})).status,405);
 }finally{
   if(server){const exited=new Promise(resolve=>server.once("exit",resolve));server.kill();await exited;}
   rmSync(root,{recursive:true,force:true});
 }
});
