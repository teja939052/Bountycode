/// <reference lib="webworker" />
import { createEngine } from "./engine";
import type { Request } from "./protocol";

const scope=self as unknown as DedicatedWorkerGlobalScope;
type Assets=[string,Uint8Array<ArrayBuffer>][];
type ModuleEntry=[string,WebAssembly.Module];
let started=false;
scope.onmessage=async ({data}:MessageEvent<{request:Request;assets:Assets;modules?:ModuleEntry[]}>)=>{
  const {request,assets,modules}=data;
  const id=request.id;
  if(started){scope.postMessage({id,type:"error",message:"Fresh reactor accepts exactly one request",fatal:true});return;}
  started=true;
  const stage=(stage:string)=>scope.postMessage({id,type:"worker-stage",stage});
  try {
    stage("worker-received");
    const known=new Map(modules??[]);
    const getModule=async(name:string,bytes:Uint8Array<ArrayBuffer>)=>{
      const existing=known.get(name);
      if(existing instanceof WebAssembly.Module)return existing;
      stage("wasm-compile");
      const module=await WebAssembly.compile(bytes);
      // Modules are immutable and originate only from the verified asset bytes.
      // Only the compiler worker is allowed to seed the parent cache.
      if(request.action==="compile") {
        try{scope.postMessage({id,type:"wasm-module",name,module});}catch{/* cloning is optional */}
      }
      return module;
    };
    const engine=await createEngine(assets,event=>scope.postMessage(event),getModule,stage);
    stage("guest-request");
    await engine.execute(request);
    stage("guest-returned");
  }catch(error){
    scope.postMessage({id,type:"error",message:error instanceof Error?error.message:String(error),fatal:true});
  }
};
