/// <reference lib="webworker" />
import { createEngine } from "./engine";
import type { Request } from "./protocol";
import { compileCachedModule } from "./bountyforge-wasm-cache";
import { createModuleResolver } from "./module-handoff.mjs";

const scope=self as unknown as DedicatedWorkerGlobalScope;
type Assets=[string,Uint8Array<ArrayBuffer>][];
let engine: Awaited<ReturnType<typeof createEngine>>|undefined;
let activeId:number|undefined;
let role:"compile"|"run"|undefined;
let used=false;
scope.onmessage=async ({data:{request,assets,modules}}:MessageEvent<{
  request:Request;assets?:Assets;modules?:[string,WebAssembly.Module][];
}>)=>{
  if(activeId!==undefined){
    if(activeId!==request.id)scope.postMessage({id:request.id,type:"error",message:"A Java request is already running.",fatal:true});
    return;
  }
  if((request.action!=="compile"&&request.action!=="run")||
     (role!==undefined&&role!==request.action)||(used&&role==="run")){
    scope.postMessage({id:request.id,type:"error",message:"Invalid Java worker role or reuse",fatal:true});
    return;
  }
  role=request.action;
  used=true;
  activeId=request.id;
  try{
    if(!engine){
      if(!assets)throw Error("Missing Java runtime assets. Restart the session.");
      scope.postMessage({id:request.id,type:"phase",phase:"loading"});
      const resolveModule=createModuleResolver(modules??[],compileCachedModule,counts=>{
        scope.postMessage({id:request.id,type:"module-handoff-profile",...counts});
      });
      engine=await createEngine(assets,event=>scope.postMessage(event),async(name,bytes)=>{
        const module=await resolveModule(name,bytes);
        // Only compile-only workers seed the parent cache. Modules contain
        // executable code, not mutable WebAssembly instances or student data.
        if(role==="compile")try{scope.postMessage({id:request.id,type:"wasm-module",name,module});}catch{/* optional optimization */}
        return module;
      });
    }
    if(!(await engine.execute(request)))engine=undefined;
  }catch(error){
    engine=undefined;
    scope.postMessage({id:request.id,type:"error",message:error instanceof Error?error.message:String(error),fatal:true});
  }finally{activeId=undefined;}
};
