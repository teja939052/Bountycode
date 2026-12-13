// Experimental Java 21 compile-only adapter for upstream TeaVM javac.
// Does not execute student bytecode or expose a JVM to the application origin.
let used=false;
let activeId;
self.addEventListener("securitypolicyviolation", event=>{self.postMessage({id:activeId,type:"phase",name:"csp-violation",directive:event.effectiveDirective,blockedURI:event.blockedURI});});
self.onmessage=async({data})=>{
 const {id,source,backend="wasm"}=data??{};
 if(used || !["wasm","js"].includes(backend) || typeof id!=="string" || typeof source!=="string" || !source.trim() || source.length>120000){
   self.postMessage({id,type:"unavailable",message:"Invalid or repeated compile request"});return;
 }
 used=true;
 activeId=id;
 const start=performance.now();
 const stage=name=>self.postMessage({id,type:"phase",name,ms:Math.round(performance.now()-start)});
 try{
   stage("load-compiler");
   let compilerLib;
   if(backend==="js") compilerLib=await import("./vendor/compiler.js");
   else {
     const {load}=await import("./vendor/compiler.wasm-runtime.js");
     compilerLib=(await load(new URL("./vendor/compiler.wasm",import.meta.url).href)).exports;
   }
   if(typeof compilerLib.createCompiler!=="function")throw Error("Compiler export missing");
   stage("load-sdk");
   const response=await fetch(new URL("./vendor/compile-classlib-teavm.bin",import.meta.url));
   if(!response.ok)throw Error("Missing pinned compiler SDK: "+response.status);
   const compiler=compilerLib.createCompiler();
   compiler.setSdk(new Int8Array(await response.arrayBuffer()));
   const diagnostics=[];
   compiler.onDiagnostic(d=>{
     if(diagnostics.length<100)diagnostics.push({severity:String(d.severity),message:String(d.message).slice(0,2000),line:Number(d.lineNumber)});
   });
   compiler.addSourceFile("Main.java",source);
   stage("compile");
   const ok=compiler.compile();
   if(!ok){self.postMessage({id,type:diagnostics.some(d=>d.severity==="error")?"compile-error":"unavailable",diagnostics});return;}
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
   self.postMessage({id,type:"class-files",files,diagnostics,elapsedMs:Math.round(performance.now()-start)},files.map(f=>f.bytes.buffer));
 }catch(error){self.postMessage({id,type:"unavailable",message:String(error).slice(0,4000),stack:String(error?.stack??"").slice(0,8000)});}
};
