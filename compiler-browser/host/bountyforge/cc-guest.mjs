import {WASI,File,OpenFile,ConsoleStdout} from "./vendor/wasi/dist/index.js";
import {validProgram} from "./cc-program-cache.mjs";
import {instrumentedRuntimeTrace, terminalRuntimeTrace} from "./runtime-trace.mjs";
// Disposable worker: never loads Clang, LLD, the sysroot or a previous guest instance.
let used=false;
self.onmessage=async({data})=>{
 if(used)return;used=true;
 const started=performance.now();
 let stdout="",stderr="",outputTruncated=false;
 const limit=65536;
 const append=(stream,text)=>{
   if(stdout.length+stderr.length+text.length>limit){outputTruncated=true;throw Error("Output limit exceeded");}
   if(stream==="stdout")stdout+=text;else stderr+=text;
 };
 try{
   if((data?.module === undefined && !validProgram(data?.bytes)) ||
      (data?.module !== undefined && !(data.module instanceof WebAssembly.Module)) ||
      typeof data.stdin!=="string"||data.stdin.length>50000)throw Error("Invalid execution request");
   const out=new TextDecoder(),err=new TextDecoder();
   const fds=[new OpenFile(new File(new TextEncoder().encode(data.stdin))),new ConsoleStdout(b=>append("stdout",out.decode(b,{stream:true}))),new ConsoleStdout(b=>append("stderr",err.decode(b,{stream:true})))];
   const wasi=new WASI([],[],fds);
   // Bound instantiation too: a Wasm start section can execute before wasi.start.
   self.postMessage({type:"running"});
   const module = data.module instanceof WebAssembly.Module ? data.module : await WebAssembly.compile(data.bytes);
   const instantiated=await WebAssembly.instantiate(module,{wasi_snapshot_preview1:wasi.wasiImport});
   const instance=instantiated instanceof WebAssembly.Instance ? instantiated : instantiated.instance;
   const status=wasi.start(instance);
   append("stdout",out.decode());append("stderr",err.decode());
   const exit_code=typeof status==="number"?status:0;
   const observedTrace=data.trace===true
     ? instrumentedRuntimeTrace({language:data.language||"native",stdout,stderr,exitCode:exit_code,executionMs:performance.now()-started,instrumented:data.instrumented===true,truncated:outputTruncated})
     : null;
   if (observedTrace) stderr=observedTrace.stderr;
   const executionMs=performance.now()-started;
   self.postMessage({type:"result",result:{success:exit_code===0,stdout,stderr,exit_code,...(outputTruncated?{output_truncated:true}:{}),execution_time:executionMs/1000,
     ...(data.trace===true?{trace:observedTrace?.trace || terminalRuntimeTrace({language:data.language||"native",stdout,stderr,exitCode:exit_code,executionMs})}: {})}});
 }catch(error){
   const message="\n"+String(error);
   const suffix=message.slice(0,limit);
   stdout=stdout.slice(0,limit-suffix.length);
   stderr=stderr.slice(0,limit-stdout.length-suffix.length)+suffix;
   const executionMs=performance.now()-started;
   const observedTrace=data.trace===true
     ? instrumentedRuntimeTrace({language:data.language||"native",stdout,stderr,exitCode:1,executionMs,instrumented:data.instrumented===true,truncated:outputTruncated})
     : null;
   if (observedTrace) stderr=observedTrace.stderr;
   self.postMessage({type:"result",result:{success:false,stdout,stderr,exit_code:1,...(outputTruncated?{output_truncated:true}:{}),execution_time:executionMs/1000,
     ...(data.trace===true?{trace:observedTrace?.trace || terminalRuntimeTrace({language:data.language||"native",stdout,stderr,exitCode:1,executionMs})}: {})}});
 }
};
