import {WASI,File,OpenFile,ConsoleStdout} from "./vendor/wasi/dist/index.js";
import {validProgram} from "./cc-program-cache.mjs";
// Reusable execution worker: never loads Clang, LLD or the sysroot. Every
// request still gets a fresh WASI object and WebAssembly.Instance, so guest
// memory, stdin, stdout and filesystem state cannot cross execution boundaries.
let active=false;
const moduleCache=new Map();
const MODULE_CACHE_LIMIT=4;
async function compiledModule(bytes){
 const digest=await crypto.subtle.digest("SHA-256",bytes);
 const key=Array.from(new Uint8Array(digest),b=>b.toString(16).padStart(2,"0")).join("");
 const cached=moduleCache.get(key);
 if(cached){moduleCache.delete(key);moduleCache.set(key,cached);return {module:cached,hit:true};}
 const module=await WebAssembly.compile(bytes);
 moduleCache.set(key,module);
 while(moduleCache.size>MODULE_CACHE_LIMIT)moduleCache.delete(moduleCache.keys().next().value);
 return {module,hit:false};
}
self.onmessage=async({data})=>{
 if(active)return;
 active=true;
 const started=performance.now();
 let stdout="",stderr="";
 const limit=65536;
 const append=(stream,text)=>{
   if(stdout.length+stderr.length+text.length>limit)throw Error("Output limit exceeded");
   if(stream==="stdout")stdout+=text;else stderr+=text;
 };
 try{
   if(!validProgram(data?.bytes)||typeof data.stdin!=="string"||data.stdin.length>50000)throw Error("Invalid execution request");
   const out=new TextDecoder(),err=new TextDecoder();
   const fds=[new OpenFile(new File(new TextEncoder().encode(data.stdin))),new ConsoleStdout(b=>append("stdout",out.decode(b,{stream:true}))),new ConsoleStdout(b=>append("stderr",err.decode(b,{stream:true})))];
   const wasi=new WASI([],[],fds);
   // Bound instantiation too: a Wasm start section can execute before wasi.start.
   const compiled=await compiledModule(data.bytes);
   self.postMessage({type:"running"});
   const instance=await WebAssembly.instantiate(compiled.module,{wasi_snapshot_preview1:wasi.wasiImport});
   const status=wasi.start(instance);
   append("stdout",out.decode());append("stderr",err.decode());
   const exit_code=typeof status==="number"?status:0;
   self.postMessage({type:"result",result:{success:exit_code===0,stdout,stderr,exit_code,execution_time:(performance.now()-started)/1000,guest_module_cache_hit:compiled.hit}});
 }catch(error){
   const message="\n"+String(error);
   const suffix=message.slice(0,limit);
   stdout=stdout.slice(0,limit-suffix.length);
   stderr=stderr.slice(0,limit-stdout.length-suffix.length)+suffix;
   self.postMessage({type:"result",result:{success:false,stdout,stderr,exit_code:1,execution_time:(performance.now()-started)/1000}});
 } finally { active=false; }
};
