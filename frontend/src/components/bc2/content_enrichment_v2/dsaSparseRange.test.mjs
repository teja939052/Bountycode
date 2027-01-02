import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync,mkdtempSync,writeFileSync,rmSync} from "node:fs";
import {tmpdir} from "node:os";
import {join} from "node:path";
import {spawnSync} from "node:child_process";
import {runLab} from "./engines.mjs";
const run=(a,ranges,mode="min")=>runLab("sparseRangeExtrema",{values:a.join(","),ranges:ranges.map(([l,r])=>l+":"+r).join(","),mode});
test("exact source examples and min/max authored source preserve half-open bounds",()=>{
 const source=JSON.parse(readFileSync(new URL("../../../../../backend/app/data/intake/experience_v1/consolidated/kinetic_dsa_v5_matrix_bits_windows_prefix.json",import.meta.url),"utf8"));
 const lesson=source.find(row=>row.lesson_id==="kinetic.dsa.pattern.prefix.19.v5");
 assert.equal(lesson.version,"1.0.0");assert.equal(lesson.skill_id,"dsa.arrays");
 for(const [index,a,range,expected] of [[0,[7,2,5,1,6],[1,4],1],[1,[4,8,3,9,2,6],[1,5],2]]){
  const m=run(a,[range]);assert.deepEqual(m.result,[expected]);assert.equal(m.provenance,"authored-conceptual");
  const fixture=lesson.worked_example.teaching_cases[index];
  assert.equal(fixture.illustrative_output,expected+"\n");
  for(const code of [fixture.code,m.source]){
   const actual=spawnSync("python3",["-c",code],{encoding:"utf8",timeout:5000});
   assert.equal(actual.status,0,actual.stderr);assert.equal(actual.stdout,fixture.illustrative_output);
  }
 }
 const dir=mkdtempSync(join(tmpdir(),"bounty-sparse-native-"));
 try{
  for(const lang of ["c","cpp","java"]){
   for(const fixture of lesson.worked_example.language_lenses[lang].teaching_cases){
    const file=join(dir,lang==="java"?"Main.java":lang==="cpp"?"main.cpp":"main.c"),exe=join(dir,"program");
    writeFileSync(file,fixture.code);let actual;
    if(lang==="java")actual=spawnSync("java",[file],{encoding:"utf8",timeout:15000});
    else{
     const compile=spawnSync(lang==="c"?"cc":"c++",[lang==="c"?"-std=c17":"-std=c++17",file,"-o",exe],{encoding:"utf8",timeout:15000});
     assert.equal(compile.status,0,compile.stderr);actual=spawnSync(exe,[],{encoding:"utf8",timeout:5000});
    }
    assert.equal(actual.status,0,actual.stderr);assert.equal(actual.stdout,fixture.illustrative_output);
   }
  }
 }finally{rmSync(dir,{recursive:true,force:true});}
 const max=run([-3,4,4,-2],[[0,4],[2,3]],"max"),native=spawnSync("python3",["-c",max.source],{encoding:"utf8",timeout:5000});
 assert.equal(native.status,0,native.stderr);assert.equal(native.stdout,max.result.join("\n")+"\n");
});
function* arrays(n){if(!n){yield [];return;}for(const a of arrays(n-1))for(const x of [-1,0,1])yield [...a,x];}
test("exhaustive static min/max tables and all legal short ranges match direct oracles",()=>{
 for(let n=1;n<=4;n++)for(const a of arrays(n)){
  const queries=[];for(let l=0;l<n;l++)for(let r=l+1;r<=n;r++)queries.push([l,r]);
  for(const mode of ["min","max"])for(let start=0;start<queries.length;start+=8){
   const q=queries.slice(start,start+8),m=run(a,q,mode),op=Math[mode];
   assert.deepEqual(m.result,q.map(([l,r])=>op(...a.slice(l,r))));
   assert.deepEqual(m.directResults,m.result);
   for(const [k,row] of m.table.entries()){
    const width=2**k;assert.equal(row.length,n-width+1);
    assert.deepEqual(row,Array.from({length:n-width+1},(_,i)=>op(...a.slice(i,i+width))));
   }
   for(const [i,{left,right,width,k}] of m.bounds.entries()){
    const [l,r]=q[i];assert.equal(left[0],l);assert.equal(right[1],r);assert.equal(left[1],l+width);assert.equal(right[0],r-width);
    assert.ok(left[1]>=right[0]);assert.equal(2**k,width);assert.ok(width<=r-l&&2*width>r-l);
   }
   assert.equal(m.operationCounts.queries,q.length);
   assert.equal(m.operationCounts.direct,q.reduce((s,[l,r])=>s+r-l-1,0));
   assert.equal(m.operationCounts.build,m.table.slice(1).reduce((s,row)=>s+row.length,0));
  }
 }
});
test("analytical values are exact for full ranges, and overlap membership is explicit",()=>{
 const a=Array.from({length:32},(_,i)=>i%2?1:0),queries=Array.from({length:8},()=>[0,32]);
 const m=run(a,queries),curve=m.frames.at(-1).visual;
 assert.equal(curve.series[0].points.at(-1).value,m.operationCounts.direct);
 assert.equal(curve.series[1].points.at(-1).value,m.operationCounts.build+m.operationCounts.queries);
 const overlap=run([7,2,5,1,6],[[1,4]]);
 assert.deepEqual(overlap.bounds,[{left:[1,3],right:[2,4],k:1,width:2}]);
 const frame=overlap.frames.find(f=>f.stage==="Query: two overlapping blocks");
 assert.deepEqual(frame.rows,[[1,2,"included","—"],[2,5,"included","included"],[3,1,"—","included"]]);
 assert.ok(m.frames.length<600);
});
test("empty ranges, unsupported operation and malformed bounds fail closed",()=>{
 for(const q of [[[0,0]],[[0,2]],[[-1,1]],[[1,0]]])assert.throws(()=>run([1],q));
 assert.throws(()=>run([],[[0,1]]));assert.throws(()=>run([1],[[0,1]],"sum"));
 assert.throws(()=>run(Array(33).fill(0),[[0,1]]));
});
