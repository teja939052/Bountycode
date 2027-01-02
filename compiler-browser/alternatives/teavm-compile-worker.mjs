// Experimental Java 21 compile-only adapter for upstream TeaVM javac.
// Does not execute student bytecode or expose a JVM to the application origin.
let runs=0, busy=false, activeId, compiler, loadedBackend;
let diagnostics=[];
const MAX_RUNS=20;
// Replaced with the certified inventory's exact SDK size/digest at install.
// The standalone local probe validates its inventory on the server instead.
const VERIFIED_SDK = null;
async function loadSdk() {
 const url=new URL("./vendor/compile-classlib-teavm.bin",import.meta.url);
 if(VERIFIED_SDK) {
   const {readVerifiedRuntimeAsset}=await import("./runtime-asset-read.mjs");
   const {bytes}=await readVerifiedRuntimeAsset({entry:VERIFIED_SDK,url});
   return new Int8Array(bytes.buffer,bytes.byteOffset,bytes.byteLength);
 }
 const response=await fetch(url);
 if(!response.ok)throw Error("Missing pinned compiler SDK: "+response.status);
 return new Int8Array(await response.arrayBuffer());
}
// The SDK builder emits one gzip member. The compressed package bytes are
// verified before this call. Bound output by its recorded gzip length and
// a hard ceiling; never allocate an unbounded inflated response or retain
// a second full array of chunks.
async function inflateSdk(sdk){
 const bytes=new Uint8Array(sdk.buffer,sdk.byteOffset,sdk.byteLength);
 if(bytes.length<18||bytes[0]!==31||bytes[1]!==139||bytes[2]!==8)throw Error("Invalid gzip SDK");
 const size=new DataView(bytes.buffer,bytes.byteOffset+bytes.length-4,4).getUint32(0,true);
 if(!size||size>64*1024*1024)throw Error("SDK inflate size out of bounds");
 if(typeof DecompressionStream!=="function")throw Error("Native SDK decompression unavailable");
 const output=new Uint8Array(size);
 const reader=new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip")).getReader();
 let offset=0;
 try{
   while(true){
     const {done,value}=await reader.read();
     if(done)break;
     if(offset+value.byteLength>size)throw Error("Inflated SDK exceeds expected size");
     output.set(value,offset);offset+=value.byteLength;
   }
   if(offset!==size)throw Error("Inflated SDK length mismatch");
 }finally{
   void reader.cancel().catch(()=>{});
   reader.releaseLock();
 }
 return new Int8Array(output.buffer);
}
async function loadCompiler(backend) {
 if(backend==="js")return import("./vendor/compiler.js");
 const {load}=await import("./vendor/compiler.wasm-runtime.js");
 return (await load(new URL("./vendor/compiler.wasm",import.meta.url).href)).exports;
}
function clearRequest(){
 compiler.clearSourceFiles();
 compiler.clearInputClassFiles();
 compiler.clearOutputFiles();
}
self.addEventListener("securitypolicyviolation", event=>{self.postMessage({id:activeId,type:"phase",name:"csp-violation",directive:event.effectiveDirective,blockedURI:event.blockedURI});});
self.onmessage=async({data})=>{
 const {id,source,backend="wasm",reuse=false}=data??{};
 if(busy || runs>=MAX_RUNS || (runs>0&&(!reuse||!compiler||loadedBackend!==backend)) || !["wasm","js"].includes(backend) || typeof id!=="string" || typeof source!=="string" || !source.trim() || source.length>120000){
   self.postMessage({id,type:"unavailable",message:"Invalid or repeated compile request"});return;
 }
 busy=true;
 runs++;
 activeId=id;
 diagnostics=[];
 const start=performance.now();
 const stage=name=>self.postMessage({id,type:"phase",name,ms:Math.round(performance.now()-start)});
 try{
   const sessionReused=Boolean(compiler);
   if(!compiler){
   // SDK transfer and the static compiler module are independent. Start
   // both before awaiting either instead of serializing cold network loads.
   stage("load-compiler");
   const library=loadCompiler(backend);
   stage("load-sdk");
   const [compilerLib,sdk]=await Promise.all([library,loadSdk()]);
   if(typeof compilerLib.createCompiler!=="function")throw Error("Compiler export missing");
   compiler=compilerLib.createCompiler();
   loadedBackend=backend;
   stage("sdk-fetched");
   if(typeof compiler.setSdkDecoded==="function"){
     const decoded=await inflateSdk(sdk);
     stage("sdk-inflated");
     compiler.setSdkDecoded(decoded);
   }else compiler.setSdk(sdk);
   stage("sdk-indexed");
   compiler.onDiagnostic(d=>{
     if(diagnostics.length<100)diagnostics.push({severity:String(d.severity),message:String(d.message).slice(0,2000),line:Number(d.lineNumber)});
   });
   }
   clearRequest();
   stage(sessionReused?"sdk-reused":"sdk-ready");
   compiler.addSourceFile("Main.java",source);
   stage("compile");
   const ok=compiler.compile();
   if(!ok){
     const record={id,type:diagnostics.some(d=>d.severity==="error")?"compile-error":"unavailable",diagnostics,sessionReused,elapsedMs:Math.round(performance.now()-start)};
     // A diagnostic must not poison the persistent worker.  The next request
     // may safely rebuild the compiler session in this worker; keeping the
     // worker avoids a browser-side module-load deadlock after invalid input.
     clearRequest();
     compiler=undefined;
     loadedBackend=undefined;
     runs=0;
     self.postMessage(record);
     return;
   }
   stage("collect-class-files");
   const names=compiler.listOutputFiles();
   if(!Array.isArray(names)||names.length===0||names.length>256)throw Error("Invalid class output count");
   let size=0;
   const files=[];
   for(const name of names){
     if(typeof name!=="string"||!/^([A-Za-z_$][\w$]*\/)*[A-Za-z_$][\w$]*\.class$/.test(name))throw Error("Unexpected class path");
     const raw=compiler.getOutputFile(name);
     if(!raw||!ArrayBuffer.isView(raw))throw Error("Missing class output");
     const bytes=new Uint8Array(raw.buffer,raw.byteOffset,raw.byteLength).slice();
     size+=bytes.length;
     if(size>262144||bytes.length<8||bytes[0]!==202||bytes[1]!==254||bytes[2]!==186||bytes[3]!==190)throw Error("Invalid class output");
     const major=bytes[6]*256+bytes[7];
     if(major!==65||bytes[4]!==0||bytes[5]!==0)throw Error("Expected non-preview Java 21 bytecode; got "+major);
     files.push({name,bytes});
   }
   if(!files.some(f=>f.name==="Main.class"))throw Error("Main.class missing");
   stage("clear-compiled-request");
   clearRequest();
   self.postMessage({id,type:"class-files",files,diagnostics,sessionReused,elapsedMs:Math.round(performance.now()-start)},files.map(f=>f.bytes.buffer));
 }catch(error){
   compiler=undefined;
   loadedBackend=undefined;
   runs=0;
   self.postMessage({id,type:"unavailable",message:String(error).slice(0,16000),stack:String(error?.stack??"").slice(0,48000),diagnostics});
 }
 finally{busy=false;}
};
