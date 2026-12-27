import {test} from "node:test";
import assert from "node:assert/strict";
import {mkdtemp, mkdir, writeFile, copyFile, rm} from "node:fs/promises";
import {tmpdir} from "node:os";
import {join} from "node:path";
import {pathToFileURL} from "node:url";

test("TeaVM adapter recovers from diagnostics and internal failure without guest state reuse", async () => {
  const root=await mkdtemp(join(tmpdir(),"bountyforge-adapter-"));
  const previousSelf=globalThis.self;
  const previousFetch=globalThis.fetch;
  const previousProbe=globalThis.__sdkFetchStarted;
  globalThis.__sdkFetchStarted=false;
  const messages=[];
  try {
    await mkdir(join(root,"vendor"));
    await writeFile(join(root,"package.json"), '{"type":"module"}');
    await copyFile(new URL("./teavm-compile-worker.mjs",import.meta.url),join(root,"worker.mjs"));
    // A deterministic fake compiler tests the actual worker's lifecycle and
    // request protocol. This is deliberately not real Java certification.
    await writeFile(join(root,"vendor/compiler.js"), `
      if(!globalThis.__sdkFetchStarted)throw Error("SDK download did not overlap compiler loading");
      export function createCompiler() {
        let source="", diagnostic;
        return {
          setSdk(){}, onDiagnostic(fn){diagnostic=fn},
          clearSourceFiles(){source=""}, clearInputClassFiles(){}, clearOutputFiles(){},
          addSourceFile(name,value){source=value},
          compile(){
            if(source==="internal")throw Error("fixture compiler failure");
            if(source==="invalid"){diagnostic({severity:"error",message:"fixture syntax",lineNumber:1});return false;}
            return true;
          },
          listOutputFiles(){return ["Main.class"]},
          getOutputFile(){return new Uint8Array([202,254,186,190,0,0,0,65,0,0])}
        };
      }
    `);
    globalThis.self={addEventListener(){},postMessage(message){messages.push(message)}};
    globalThis.fetch=async()=>{globalThis.__sdkFetchStarted=true;return new Response(new Uint8Array([1,2,3]));};
    await import(pathToFileURL(join(root,"worker.mjs")).href);
    const run=async(id,source,reuse=true)=>{
      await globalThis.self.onmessage({data:{id,source,backend:"js",reuse}});
      const terminal=messages.filter(m=>m.id===id&&["class-files","compile-error","unavailable"].includes(m.type));
      assert.equal(terminal.length,1);
      return terminal[0];
    };
    assert.equal((await run("1","valid")).sessionReused,false);
    assert.equal((await run("2","valid")).sessionReused,true);
    const bad=await run("3","invalid");
    assert.equal(bad.type,"compile-error");
    assert.equal(bad.diagnostics[0].severity,"error");
    const recovered=await run("4","valid");
    assert.equal(recovered.type,"class-files");
    assert.equal(recovered.sessionReused,false);
    assert.equal((await run("5","internal")).type,"unavailable");
    const again=await run("6","valid");
    assert.equal(again.type,"class-files");
    assert.equal(again.sessionReused,false);
    assert.equal((await run("7","valid")).sessionReused,true);
  } finally {
    if(previousSelf===undefined)delete globalThis.self;else globalThis.self=previousSelf;
    globalThis.fetch=previousFetch;
    if(previousProbe===undefined)delete globalThis.__sdkFetchStarted;else globalThis.__sdkFetchStarted=previousProbe;
    await rm(root,{recursive:true,force:true});
  }
});
