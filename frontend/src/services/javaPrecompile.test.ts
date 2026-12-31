import {it, expect} from "vitest";
import {readFileSync} from "node:fs";
import {resolve} from "node:path";
import {createContext, runInContext} from "node:vm";
import {webcrypto} from "node:crypto";
import ts from "typescript";

it("precompiles Java without execution, reuses exact source, and separates traced code", async () => {
  const path = resolve(process.cwd(), "../compiler-browser/java/split-main.ts");
  const source = readFileSync(path, "utf8").replace(/^import .*;\r?\n/gm, "");
  const js = ts.transpileModule(source, {compilerOptions:{target:ts.ScriptTarget.ES2022, module:ts.ModuleKind.None}}).outputText;
  const listeners = new Map<string, (event: any) => void>();
  const messages: any[] = [];
  const workers: any[] = [];
  class FakeWorker {
    requests: any[] = []; onmessage?: (event: any) => void; onerror?: () => void; onmessageerror?: () => void;
    constructor() { workers.push(this); }
    postMessage(value: any) { this.requests.push(value.request); }
    terminate() {}
    emit(data: any) { this.onmessage?.({data}); }
  }
  const origin = "https://app.example";
  const parent = {postMessage: (message: any) => messages.push(message)};
  const ctx = createContext({parent, Worker:FakeWorker, URL, TextEncoder, crypto:webcrypto, performance,
    location:{href:"https://runtime.example/bountyforge/"},
    addEventListener:(type: string, fn: (event: any) => void) => listeners.set(type, fn),
    setTimeout:() => 1, clearTimeout:() => {},
    __BOUNTYFORGE_PARENTS__:[origin], __BOUNTYFORGE_PARENT_SUFFIXES__:[],
    __BOUNTYFORGE_FRESH_REACTOR__:false, __BOUNTYFORGE_SHARE_MODULES__:false,
    __BOUNTYFORGE_PERSISTENT_ASSETS__:false, __BOUNTYFORGE_RESOURCE_LIMITS__:false,
    __BOUNTYFORGE_STATIC_COMPILER__:null,
    loadRuntime:async()=>[], loadWorker:async()=>"https://runtime.example/worker.js",
    instrumentSource:(_lang: string, text: string)=>({source:text}),
    instrumentedRuntimeTrace:()=>null, terminalRuntimeTrace:()=>null,
  });
  runInContext(js, ctx);
  const sourceCode="public class Main { public static void main(String[] args) {} }";
  const send=(type:string,id:string,trace=false)=>listeners.get("message")!({source:parent,origin,data:{protocol:"bountyforge-v1",type,id,language:"java",code:sourceCode,stdin:"",trace}});
  const flush=()=>new Promise<void>(resolve=>setImmediate(resolve));
  const completeCompile=(worker:any)=>{
    const id=worker.requests.at(-1).id;
    worker.emit({id,type:"phase",phase:"compiling"});
    worker.emit({id,type:"class-files",classes:[[202,254,186,190,0,0,0,65,0,1]]});
    worker.emit({id,type:"done",exitCode:0});
  };
  expect(messages[0].javaPrecompile).toBe(true);
  await send("precompile","draft"); await flush();
  expect(workers).toHaveLength(1);
  expect(workers[0].requests[0].action).toBe("compile");
  completeCompile(workers[0]);
  expect(messages.some(m=>m.type==="precompiled" && m.id==="draft")).toBe(true);
  expect(workers).toHaveLength(1);
  await send("run","run"); await flush();
  expect(workers).toHaveLength(2);
  expect(workers[1].requests[0].action).toBe("run");
  const runId=workers[1].requests[0].id;
  workers[1].emit({id:runId,type:"phase",phase:"running"});
  workers[1].emit({id:runId,type:"done",exitCode:0});
  expect(messages.some(m=>m.type==="result" && m.id==="run" && m.result.success)).toBe(true);
  await send("run","trace",true); await flush();
  expect(workers[0].requests).toHaveLength(2);
  expect(workers[0].requests[1].action).toBe("compile");
});
