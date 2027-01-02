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
  const messages=[];
  try {
    await mkdir(join(root,"vendor"));
    await writeFile(join(root,"package.json"), '{"type":"module"}');
    await copyFile(new URL("./teavm-compile-worker.mjs",import.meta.url),join(root,"worker.mjs"));
    // A deterministic fake compiler tests the actual worker's lifecycle and
    // request protocol. This is deliberately not real Java certification.
    await writeFile(join(root,"vendor/compiler.js"), `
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
    globalThis.fetch=async()=>new Response(new Uint8Array([1,2,3]));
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
    await rm(root,{recursive:true,force:true});
  }
});

test("cold static compiler and verified SDK fetch overlap; invalid bytes prevent compilation",async()=>{
  const root=await mkdtemp(join(tmpdir(),"bountyforge-static-verified-"));
  const previousSelf=globalThis.self,previousFetch=globalThis.fetch;
  const bytes=new Uint8Array([7,8,9]);
  const digest=Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",bytes)),x=>x.toString(16).padStart(2,"0")).join("");
  const messages=[];
  let releaseImport,releaseFetch,resolveImportStart,resolveFetchStart;
  const importGate=new Promise(r=>releaseImport=r),fetchGate=new Promise(r=>releaseFetch=r);
  const importStarted=new Promise(r=>resolveImportStart=r),fetchStarted=new Promise(r=>resolveFetchStart=r);
  let corrupt=false,compileCount=0;
  try {
    await mkdir(join(root,"vendor"));
    await writeFile(join(root,"package.json"),'{"type":"module"}');
    const {readFile}=await import("node:fs/promises");
    const source=await readFile(new URL("./teavm-compile-worker.mjs",import.meta.url),"utf8");
    await writeFile(join(root,"worker.mjs"),source.replace("const VERIFIED_SDK = null;","const VERIFIED_SDK = "+JSON.stringify({size:bytes.length,sha256:digest})+";"));
    await copyFile(new URL("../java/runtime-asset-read.mjs",import.meta.url),join(root,"runtime-asset-read.mjs"));
    await writeFile(join(root,"vendor/compiler.js"),`
      globalThis.__bfImportStarted();
      await globalThis.__bfImportGate;
      export function createCompiler() {
        return {
          setSdk(data) { if(String(data)!=="7,8,9")throw Error("bad SDK"); },
          onDiagnostic(){},clearSourceFiles(){},clearInputClassFiles(){},clearOutputFiles(){},addSourceFile(){},
          compile(){globalThis.__bfCompileCount();return true;},listOutputFiles(){return ["Main.class"];},
          getOutputFile(){return new Uint8Array([202,254,186,190,0,0,0,65,0,0])}
        };
      }
    `);
    globalThis.__bfImportStarted=resolveImportStart;
    globalThis.__bfImportGate=importGate;
    globalThis.__bfCompileCount=()=>compileCount++;
    globalThis.self={addEventListener(){},postMessage(message){messages.push(message)}};
    globalThis.fetch=async()=>{resolveFetchStart();await fetchGate;return new Response(corrupt?new Uint8Array([7,8,0]):bytes)};
    const workerPath=pathToFileURL(join(root,"worker.mjs")).href;
    await import(workerPath);
    const pending=globalThis.self.onmessage({data:{id:"first",source:"class Main {}",backend:"js",reuse:true}});
    await Promise.all([importStarted,fetchStarted]);
    assert.equal(compileCount,0);
    releaseFetch();releaseImport();await pending;
    assert.equal(messages.at(-1).type,"class-files");assert.equal(compileCount,1);
    corrupt=true;
    await import(workerPath+"?fresh=2");
    await globalThis.self.onmessage({data:{id:"corrupt",source:"class Main {}",backend:"js",reuse:true}});
    assert.equal(messages.at(-1).type,"unavailable");
    assert.match(messages.at(-1).message,/integrity mismatch/);
    assert.equal(compileCount,1);
  } finally {
    releaseImport(); releaseFetch();
    delete globalThis.__bfImportStarted;delete globalThis.__bfImportGate;delete globalThis.__bfCompileCount;
    if(previousSelf===undefined)delete globalThis.self;else globalThis.self=previousSelf;
    globalThis.fetch=previousFetch;await rm(root,{recursive:true,force:true});
  }
});

test("native SDK candidate decodes exact bytes, retains session, and fails closed on corrupt or oversized gzip",async()=>{
  const {gzipSync}=await import("node:zlib");
  const root=await mkdtemp(join(tmpdir(),"bountyforge-native-sdk-"));
  const previousSelf=globalThis.self,previousFetch=globalThis.fetch;
  const raw=Uint8Array.from({length:512*1024},(_,i)=>i%251);
  const gzip=gzipSync(raw);
  let payload=gzip,compiled=0,decoded=0;
  const messages=[];
  try{
    await mkdir(join(root,"vendor"));
    await writeFile(join(root,"package.json"),'{"type":"module"}');
    await copyFile(new URL("./teavm-compile-worker.mjs",import.meta.url),join(root,"worker.mjs"));
    await writeFile(join(root,"vendor/compiler.js"),`
      export function createCompiler(){
        return {
          setSdk(){throw Error("compressed path must not run");},
          setSdkDecoded(sdk){globalThis.__bfDecodedBytes(sdk)},
          onDiagnostic(){},clearSourceFiles(){},clearInputClassFiles(){},clearOutputFiles(){},addSourceFile(){},
          compile(){globalThis.__bfCompileCount();return true;},listOutputFiles(){return ["Main.class"];},
          getOutputFile(){return new Uint8Array([202,254,186,190,0,0,0,65,0,0])}
        };
      }
    `);
    globalThis.__bfDecodedBytes=sdk=>{assert.deepEqual(new Uint8Array(sdk.buffer,sdk.byteOffset,sdk.byteLength),raw);decoded++;};
    globalThis.__bfCompileCount=()=>compiled++;
    globalThis.fetch=async()=>new Response(payload);
    globalThis.self={addEventListener(){},postMessage(message){messages.push(message)}};
    const workerPath=pathToFileURL(join(root,"worker.mjs")).href;
    await import(workerPath);
    const run=async id=>{
      await self.onmessage({data:{id,source:"class Main {}",backend:"js",reuse:true}});
      return messages.filter(m=>m.id===id);
    };
    const first=await run("fresh");
    assert.equal(first.at(-1).type,"class-files");
    assert.ok(first.some(m=>m.name==="sdk-inflated"));
    const warmed=await run("reuse");
    assert.equal(warmed.at(-1).sessionReused,true);
    assert.ok(!warmed.some(m=>m.name==="sdk-inflated"));
    assert.equal(compiled,2);assert.equal(decoded,1);
    const badCrc=Buffer.from(gzip);badCrc[badCrc.length-8]^=1;
    const huge=Buffer.from(gzip);huge.writeUInt32LE(65*1024*1024,huge.length-4);
    const short=Buffer.from(gzip);short.writeUInt32LE(16,short.length-4);
    for(const [i,body] of [badCrc,huge,short,gzip.subarray(0,10)].entries()){
      payload=body;
      await import(workerPath+"?broken="+i);
      assert.equal((await run("broken"+i)).at(-1).type,"unavailable");
    }
    assert.equal(decoded,1);assert.equal(compiled,2);
  }finally{
    delete globalThis.__bfDecodedBytes;delete globalThis.__bfCompileCount;
    if(previousSelf===undefined)delete globalThis.self;else globalThis.self=previousSelf;
    globalThis.fetch=previousFetch;await rm(root,{recursive:true,force:true});
  }
});
