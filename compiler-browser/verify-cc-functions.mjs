import assert from "node:assert/strict";
import {mkdtempSync,writeFileSync,rmSync} from "node:fs";
import {tmpdir} from "node:os";
import {join} from "node:path";
import {spawnSync} from "node:child_process";
import {groups,loadHarness} from "./cc-function-fixtures.mjs";
const {buildFunctionProgram}=await loadHarness();
const distro=process.env.BOUNTYFORGE_NATIVE_WSL;
if(distro&&process.platform!=="win32")throw Error("BOUNTYFORGE_NATIVE_WSL is for Windows Node only");
if(distro&&!/^[A-Za-z0-9._-]{1,64}$/.test(distro))throw Error("Invalid WSL distribution name");
const run=(cmd,args,options={})=>distro?spawnSync("wsl.exe",["--distribution",distro,"--exec",cmd,...args],{windowsHide:true,...options}):spawnSync(cmd,args,options);
function requireSuccess(result,context){
 if(result.error||result.status!==0)throw Error(context+": "+(result.error?.message||result.stderr||"exit "+result.status));
}
let dir;
if(distro){
 const created=run("mktemp",["-d","/tmp/bf-functions.XXXXXXXX"],{encoding:"utf8",timeout:30000});
 requireSuccess(created,"WSL temporary directory");
 dir=created.stdout.trim();
 if(!/^\/tmp\/bf-functions\.[A-Za-z0-9]{8}$/.test(dir))throw Error("Unexpected WSL temporary directory: "+dir);
}else dir=mkdtempSync(join(tmpdir(),"bf-functions-"));
let count=0;
try{
 for(const [lang,fixtures] of Object.entries(groups)){
  for(const fixture of fixtures){
   const first=buildFunctionProgram(lang,fixture.source,fixture.contract,fixture.samples[0][0]);
   const compiler=lang==="c"?(process.env.CC||"cc"):(process.env.CXX||"c++");
   const source=join(dir,lang==="c"?"main.c":"main.cpp"),exe=distro?dir+"/guest":join(dir,process.platform==="win32"?"guest.exe":"guest");
   if(!distro)writeFileSync(source,first.code);
   const args=[lang==="c"?"-std=c17":"-std=c++17","-O0",...(distro?["-x",lang==="c"?"c":"c++","-"]:[source]),"-o",exe];
   const build=run(compiler,args,{encoding:"utf8",timeout:30000,...(distro?{input:first.code}:{})});
   requireSuccess(build,compiler+" "+fixture.name);
   for(const [input,expected] of fixture.samples){
    const program=buildFunctionProgram(lang,fixture.source,fixture.contract,input);
    assert.equal(program.code,first.code,"Sample changed compiled source");
    const result=run(exe,[],{input:program.stdin,encoding:"utf8",timeout:distro?15000:3000});
    requireSuccess(result,lang+" "+fixture.name+" execution");
    assert.equal(result.stdout.trim(),expected);
    count++;
   }
  }
 }
 console.log("PASS native public function contracts",count);
}finally{if(distro){const cleanup=run("rm",["-rf","--",dir],{encoding:"utf8",timeout:30000});if(cleanup.error||cleanup.status!==0)console.warn("Temporary WSL directory cleanup failed:",dir);}else rmSync(dir,{recursive:true,force:true});}
