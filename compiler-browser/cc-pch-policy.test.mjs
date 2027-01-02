import assert from "node:assert/strict";
import test from "node:test";
import {mkdtempSync,writeFileSync,readFileSync,rmSync} from "node:fs";
import {tmpdir} from "node:os";
import {join} from "node:path";
import vm from "node:vm";
import {patchBrowserCc} from "./browsercc-patch.mjs";
import {practicePchCandidate} from "./cc-pch-policy.mjs";

const flags=["-std=c++17","-O0","-fno-exceptions","-Wl,--max-memory=67108864"];
const code="#include <iostream>\n#include <vector>\nint main(){std::cout<<7;}";
const edit=code.replace("<<7","<<8");
const candidate=(source=code,fileName="main.cpp",options=flags,extraFiles)=>practicePchCandidate(source,fileName,options,extraFiles);

test("header cache identity is exact ordered standard includes and fixed toolchain profile",()=>{
  const first=candidate(),second=candidate(edit);
  assert.equal(first.key,second.key);
  assert.equal(first.source,"#include <iostream>\n#include <vector>\n");
  assert.notEqual(first.key,candidate(code.replace("#include <iostream>\n#include <vector>","#include <vector>\n#include <iostream>")).key);
  assert.equal(candidate(code,"main.c"),null);
  assert.equal(candidate(code,"main.cpp",flags.map(x=>x==="-O0"?"-O2":x)),null);
  assert.equal(candidate(code,"main.cpp",flags,[]),null);
});
test("ambiguous preprocessing or non-guarded/custom headers never qualify",()=>{
  const invalid=[
    '#include <cassert>\nint main(){assert(1);}',
    '#include <bits/stdc++.h>\nint main(){}',
    '#include <foo>\nint main(){}',
    '#include "mine.hpp"\nint main(){}',
    '#define NDEBUG\n'+code,
    code+'\n#include <string>',
    code+'\n#define FOO 1',
    code+'\n#if 1\n#endif',
    code+'\nint n=__LINE__;',
    code+'\nint n=__COUNTER__;',
    '#include <iostream>\n#include <iostream>\nint main(){}',
    '// continued '+String.fromCharCode(92)+'\n'+code,
    '/* prefix */\n'+code,
    '#include <iostream>\n'
  ];
  for(const source of invalid)assert.equal(candidate(source),null,source);
});

function generated({memory=8,threads=4}={}){
  const dir=mkdtempSync(join(tmpdir(),"bf-pch-policy-"));
  try{
    const path=join(dir,"index.js");
    writeFileSync(path,"export async function getCompilerInvocation() {}\nconst compatibleWithPCH = false;\n");
    for(const name of ["clang","lld"]){
      writeFileSync(join(dir,name+".wasm"),new Uint8Array([0,97,115,109,1,0,0,0]));
      writeFileSync(join(dir,name+".js"),'if(Module["instantiateWasm"]){}');
    }
    patchBrowserCc(path,{enablePch:true});
    const text=readFileSync(path,"utf8");
    const patch=text.slice(text.indexOf("const bountyForgePchCache = new Map();"),text.indexOf("const compatibleWithPCH"))
      .replaceAll("export async function","async function");
    let rejectPch=false,clock=0;
    const calls=[],stages=[];
    const make=(name,diagnostic)=>async()=>{
      const files=new Map();
      const instance={FS:{writeFile(path,bytes){files.set(path,bytes);},readFile(path){return files.get(path);}},callMain(args){
        calls.push([name,...args]);
        if(name==="clang"&&args.includes("c++-header")){
          files.set("/bountyforge.pch",new Uint8Array(32));return 0;
        }
        if(name==="clang"){
          if(rejectPch&&args.includes("-include-pch")){diagnostic("incompatible PCH");if(rejectPch==="throw")throw Error("PCH trap");return 1;}
          files.set("main.o",new Uint8Array([7]));return 0;
        }
        files.set("main.wasm",new Uint8Array([0,97,115,109,1,0,0,0]));return 0;
      }};
      return instance;
    };
    const native=(name,options)=>make(name,options.diagnostic)();
    const context={BOUNTYFORGE_PCH:true,BOUNTYFORGE_SERIAL_INIT:false,BOUNTYFORGE_LLD_LIB_ONLY:false,
      navigator:{deviceMemory:memory,hardwareConcurrency:threads},performance:{now:()=>++clock},
      Uint8Array,bountyForgeFactoryOptions:(_module,_name,diagnostic)=>({diagnostic}),
      Clang:options=>native("clang",options),LLD:options=>native("lld",options),
      conservativeNativeSchedule:()=>false,bountyForgeRuntime:async()=>({sysroot:[],moduleCacheHits:0}),
      bountyForgeDriverProgram:()=>"clang++",bountyForgeInstallSysroot:()=>{},validProgram:()=>true,
      bountyForgeDriverCache:{get:async()=>({hit:false,invocation:{compilerArgs:["-cc1","main.cpp"],linkerArgs:["main.o"],compilerArtifact:"main.o",linerArtifact:"main.wasm"}})},
      WebAssembly};
    vm.runInNewContext(patch+"\nthis.run=compile;",context);
    const run=(source=code,preparePch=false,extraFiles)=>context.run({source,fileName:"main.cpp",flags,extraFiles,compileOnly:true,preparePch,onStage:s=>stages.push(s)});
    return {run,calls,stages,reject:(mode=true)=>rejectPch=mode};
  }finally{rmSync(dir,{recursive:true,force:true});}
}
test("actual generated patch constructs PCH only on eligible background work and reuses it on edited foreground source",async()=>{
  const h=generated();
  const foreground=await h.run();
  assert.ok(foreground.outputBytes);
  assert.ok(h.stages.includes("pch:deferred"));
  assert.equal(h.calls.some(c=>c.includes("c++-header")),false);
  const background=await h.run(edit,true);
  assert.equal(background.profile.pchCacheHit,0);
  assert.equal(h.calls.filter(c=>c.includes("c++-header")).length,1);
  const warm=await h.run(code.replace("<<7","<<9"));
  assert.equal(warm.profile.pchCacheHit,1);
  assert.equal(h.calls.filter(c=>c.includes("c++-header")).length,1);
  const extra=await h.run(code,true,{"/extra.hpp":"x"});
  assert.equal(extra.profile.pchCacheHit,undefined);
});
test("rejected PCH is evicted and original compiler path is retried without exposing false diagnostics",async()=>{
  for(const failure of [true,"throw"]){
    const h=generated();
    await h.run(code,true);
    h.reject(failure);
    const retry=await h.run(edit);
    assert.equal(retry.profile.pchCacheHit,1);
    assert.equal(retry.profile.pchRejected,1);
    assert.equal(retry.compileOutput,"");
    assert.ok(retry.outputBytes);
    const after=await h.run(code);
    assert.equal(after.profile.pchCacheHit,undefined);
    assert.equal(h.calls.filter(c=>c.includes("c++-header")).length,1);
  }
});
test("constrained device cannot build a PCH even during draft precompile",async()=>{
  const h=generated({memory:4});
  await h.run(code,true);
  assert.equal(h.calls.some(c=>c.includes("c++-header")),false);
});
