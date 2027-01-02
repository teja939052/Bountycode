import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync,mkdtempSync,writeFileSync,rmSync} from "node:fs";
import {tmpdir} from "node:os";
import {join} from "node:path";
import {spawnSync} from "node:child_process";
import {runLab} from "./engines.mjs";
const source=JSON.parse(readFileSync(new URL("../../../../../backend/app/data/intake/experience_v1/consolidated/kinetic_dsa_v3_sliding_window.json",import.meta.url),"utf8"));
const lesson=source.find(row=>row.lesson_id==="kinetic.dsa.pattern.sliding-window.02.v3");
const model=(a,k,output="start-and-sum")=>runLab("fixedWindow",{values:a.join(","),k:String(k),output});
test("exact original rolling-window examples, practice and transfer reconcile with native outputs",()=>{
 assert.equal(lesson.version,"1.0.0");assert.equal(lesson.skill_id,"dsa.sliding_window");
 assert.match(lesson.transfer_task.problem,/earliest starting index.*negative data/);
 const examples=[[[2,5,1,7,3],3,1,13],[[-5,-2,-8],2,0,-7]];
 for(const [i,[a,k,start,best]] of examples.entries()){
  const fixture=lesson.worked_example.teaching_cases[i];
  assert.equal(fixture.illustrative_output,best+"\n");
  const native=spawnSync("python3",["-c",fixture.code],{encoding:"utf8",timeout:5000});
  assert.equal(native.status,0,native.stderr);assert.equal(native.stdout,fixture.illustrative_output);
  assert.equal(model(a,k,"sum").result,best);
  const m=model(a,k);assert.deepEqual(m.result,[start,best]);assert.equal(m.provenance,"authored-conceptual");
  const transfer=spawnSync("python3",["-c",m.source],{encoding:"utf8",timeout:5000});
  assert.equal(transfer.status,0,transfer.stderr);assert.equal(transfer.stdout,start+" "+best+"\n");
 }
 const practice=lesson.interactive_practice[0],check=lesson.assessment[0];
 assert.equal(practice.id,lesson.lesson_id+".practice");assert.equal(practice.options[practice.correct_index],"-7");
 assert.equal(check.options[check.correct_index],"Subtract outgoing and add incoming");
 const dir=mkdtempSync(join(tmpdir(),"bounty-window-native-"));
 try{
  for(const lang of ["c","cpp","java"]){
   const tasks=lesson.worked_example.language_lenses[lang].teaching_cases;
   assert.equal(tasks.length,2);
   for(const [i,fixture] of tasks.entries()){
    const [a,k,,best]=examples[i];
    const file=join(dir,lang==="java"?"Main.java":lang==="cpp"?"main.cpp":"main.c"),exe=join(dir,"program");
    writeFileSync(file,fixture.code);let actual;
    if(lang==="java")actual=spawnSync("java",[file],{encoding:"utf8",timeout:15000});
    else{
     const compile=spawnSync(lang==="c"?"cc":"c++",[lang==="c"?"-std=c17":"-std=c++17",file,"-o",exe],{encoding:"utf8",timeout:15000});
     assert.equal(compile.status,0,compile.stderr);actual=spawnSync(exe,[],{encoding:"utf8",timeout:5000});
    }
    assert.equal(actual.status,0,actual.stderr);assert.equal(actual.stdout,fixture.illustrative_output);
    assert.equal(fixture.illustrative_output,model(a,k,"sum").result+"\n");
    assert.equal(best,model(a,k,"sum").result);
   }
  }
 }finally{rmSync(dir,{recursive:true,force:true});}
});
test("all short signed arrays and legal widths match direct earliest-window oracle and exact counted work",()=>{
 for(let n=1;n<=5;n++)for(let mask=0;mask<3**n;mask++){
  let m=mask;const a=Array.from({length:n},()=>{const x=m%3;m=Math.floor(m/3);return x-1;});
  for(let k=1;k<=n;k++){
   const sums=Array.from({length:n-k+1},(_,i)=>a.slice(i,i+k).reduce((s,x)=>s+x,0));
   const best=Math.max(...sums),bestStart=sums.indexOf(best),run=model(a,k);
   assert.deepEqual(run.result,[bestStart,best]);assert.deepEqual(run.directResult,run.result);
   assert.deepEqual(run.operationCounts,{rollingArithmetic:k+2*(n-k),directArithmetic:k*(n-k+1),bestComparisons:n-k});
   assert.equal(run.frames.length,2*(n-k)+3);
   assert.ok(run.frames.some(f=>f.headers?.includes("Best start")));
  }
 }
 const ties=model([1,1,1],2);assert.deepEqual(ties.result,[0,2]);assert.match(ties.frames[2].detail,/Equal sum: keep the earlier start/);
});
test("transfer rejects malformed contracts, invalid widths and unsupported input",()=>{
 for(const [a,k,out] of [[[1],0,"sum"],[[1],2,"start-and-sum"],[[],1,"sum"],[[1],1,"wrong"],[Array(33).fill(1),1,"sum"]])assert.throws(()=>model(a,k,out));
 const x=model(Array(32).fill(-1),1);assert.deepEqual(x.result,[0,-1]);assert.ok(x.frames.length<600);
});
