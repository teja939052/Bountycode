import assert from "node:assert/strict";
import {mkdtempSync,writeFileSync,rmSync} from "node:fs";
import {tmpdir} from "node:os";
import {join} from "node:path";
import {spawnSync} from "node:child_process";
import {groups,loadHarness} from "./cc-function-fixtures.mjs";
const {buildFunctionProgram}=await loadHarness();
const dir=mkdtempSync(join(tmpdir(),"bf-functions-"));
let count=0;
try{
 for(const [lang,fixtures] of Object.entries(groups)){
  for(const fixture of fixtures){
   const first=buildFunctionProgram(lang,fixture.source,fixture.contract,fixture.samples[0][0]);
   const source=join(dir,lang==="c"?"main.c":"main.cpp"),exe=join(dir,"guest");
   writeFileSync(source,first.code);
   const compiler=lang==="c"?(process.env.CC||"cc"):(process.env.CXX||"c++");
   const build=spawnSync(compiler,[lang==="c"?"-std=c17":"-std=c++17","-O0",source,"-o",exe],{encoding:"utf8",timeout:30000});
   assert.equal(build.status,0,compiler+" "+fixture.name+" "+build.stderr+" "+build.error);
   for(const [input,expected] of fixture.samples){
    const program=buildFunctionProgram(lang,fixture.source,fixture.contract,input);
    assert.equal(program.code,first.code,"Sample changed compiled source");
    const result=spawnSync(exe,[],{input:program.stdin,encoding:"utf8",timeout:3000});
    assert.equal(result.status,0,result.stderr+" "+result.error);
    assert.equal(result.stdout.trim(),expected);
    count++;
   }
  }
 }
 console.log("PASS native public function contracts",count);
}finally{rmSync(dir,{recursive:true,force:true});}
