import test from "node:test";
import assert from "node:assert/strict";
import {spawnSync} from "node:child_process";
import {readFileSync,mkdtempSync,writeFileSync,rmSync} from "node:fs";
import {tmpdir} from "node:os";
import {join} from "node:path";
import {runLab,engineNames} from "./engines.mjs";
const run=(engine,values,ranges,start="1")=>runLab(engine,{values:values.join(","),ranges:ranges.map(([l,r])=>l+":"+r).join(","),start});
const parity="prefixParityQueries",weight="weightedPrefixQueries";
const lessons=JSON.parse(readFileSync(new URL("../../../../../backend/app/data/intake/experience_v1/consolidated/kinetic_dsa_v5_matrix_bits_windows_prefix.json",import.meta.url),"utf8"));
const ids=["kinetic.dsa.pattern.prefix.17.v5","kinetic.dsa.pattern.prefix.22.v5"];
test("exact lesson identities and all four source examples are preserved",()=>{
 const fixtures=[
  [ids[0],parity,[3,2,4,5],[[1,4]],0,1],
  [ids[0],parity,[1,3,2],[[0,2]],1,0],
  [ids[1],weight,[2,3,4,5],[[1,4]],0,26],
  [ids[1],weight,[4,1,2],[[1,3]],1,5],
 ];
 for(const [id,engine,values,range,index,expected] of fixtures){
  assert.ok(engineNames.includes(engine));const lesson=lessons.find(row=>row.lesson_id===id);
  assert.equal(lesson.version,"1.0.0");assert.equal(lesson.skill_id,"dsa.prefix_sum");
  assert.equal(lesson.worked_example.teaching_cases[index].illustrative_output,expected+"\n");
  const model=run(engine,values,range);assert.deepEqual(model.result,[expected]);
  assert.equal(model.provenance,"authored-conceptual");
 }
});
test("signed, empty and singleton ranges agree with direct independent formulas",()=>{
 function* arrays(length){
  if(length===0){yield [];return;}
  for(const prefix of arrays(length-1))for(const x of [-2,-1,0,1,2])yield [...prefix,x];
 }
 for(let n=0;n<=3;n++)for(const a of arrays(n)){
  const ranges=[];for(let l=0;l<=n;l++)for(let r=l;r<=n;r++)ranges.push([l,r]);
  for(let offset=0;offset<ranges.length;offset+=8){
   const q=ranges.slice(offset,offset+8),width=q.reduce((sum,[l,r])=>sum+r-l,0);
   const p=run(parity,a,q);
   assert.deepEqual(p.result,q.map(([l,r])=>Math.abs(a.slice(l,r).reduce((sum,x)=>sum+x,0)%2)));
   assert.deepEqual(p.directResults,p.result);
   assert.deepEqual(p.operationCounts,{build:n,queries:q.length,direct:width});
   for(const start of [0,1]){
    const w=run(weight,a,q,start);
    assert.deepEqual(w.result,q.map(([l,r])=>a.slice(l,r).reduce((sum,x,i)=>sum+(i+start)*x,0)));
    assert.deepEqual(w.directResults,w.result);
    assert.deepEqual(w.operationCounts,{build:3*n,queries:4*q.length,direct:2*width});
   }
  }
 }
});
test("counts and analytical full-range curves agree while actual shorter ranges differ",()=>{
 const a=Array.from({length:32},(_,i)=>i%2?10000:-10000);
 for(const engine of [parity,weight]){
  const queries=Array.from({length:8},()=>[0,a.length]),m=run(engine,a,queries),g=m.frames.at(-1).visual;
  assert.equal(g.focus,32);assert.equal(g.series.length,2);
  assert.equal(g.series[0].points[32].value,m.operationCounts.direct);
  assert.equal(g.series[1].points[32].value,m.operationCounts.build+m.operationCounts.queries);
  assert.ok(m.frames.length<600);
  const short=run(engine,a,[[0,0],[3,4]]);
  assert.notEqual(short.frames.at(-1).visual.series[0].points[32].value,short.operationCounts.direct);
  assert.ok(short.frames.filter(f=>f.stage?.startsWith("Compare:")).every(f=>f.source_line===undefined));
  const first=short.frames[0];assert.deepEqual(first.rows,engine===parity?[["0",0]]:[["0",0,0]]);
  assert.ok(short.frames.every(f=>!f.source_line||f.source_line<=short.source.trimEnd().split("\n").length));
 }
});
test("rejects out-of-range, malformed and excessive inputs before constructing states",()=>{
 for(const ranges of ["","0:4","2:1","-1:2","0:1:2","0:","1e0:2",Array(9).fill("0:0").join(",")])
  assert.throws(()=>runLab(parity,{values:"1,2,3",ranges}));
 for(const values of ["1,,2","0x10","1.5","10001",Array(33).fill("0").join(",")])
  assert.throws(()=>runLab(parity,{values,ranges:"0:0"}));
 assert.throws(()=>run(weight,[1,2],[[0,2]],2));
});
test("generated bounded Python examples execute with matching output",()=>{
 for(const engine of [parity,weight])for(const start of [0,1]){
  const m=run(engine,[-3,2,-7,8],[[0,0],[0,4],[1,4],[2,3]],start);
  const p=spawnSync("python3",["-c",m.source],{encoding:"utf8",timeout:5000});
  assert.equal(p.status,0,p.stderr);assert.equal(p.stdout,m.result.join("\n")+"\n");
 }
});
// This tests the actual recovered authored examples, not untrusted student
// code. Java uses the installed native launcher; the test does not claim a
// Java 17 toolchain or browser WebAssembly parity.
test("recovered reference examples execute in the four local languages",()=>{
 const dir=mkdtempSync(join(tmpdir(),"bounty-prefix-native-"));
 try{
  for(const id of ids)for(const lang of ["c","cpp","python","java"]){
   const lesson=lessons.find(row=>row.lesson_id===id);
   for(const fixture of lesson.worked_example.language_lenses[lang].teaching_cases){
    const file=join(dir,lang==="java"?"Main.java":lang==="python"?"main.py":lang==="cpp"?"main.cpp":"main.c");
    writeFileSync(file,fixture.code);
    let result;
    if(lang==="c"||lang==="cpp"){
     const exe=join(dir,"program");
     const compile=spawnSync(lang==="c"?"cc":"c++",[lang==="c"?"-std=c17":"-std=c++17",file,"-o",exe],{encoding:"utf8",timeout:10000});
     assert.equal(compile.status,0,compile.stderr);result=spawnSync(exe,[],{encoding:"utf8",timeout:5000});
    }else result=spawnSync(lang==="java"?"java":"python3",[file],{encoding:"utf8",timeout:15000});
    assert.equal(result.status,0,result.stderr);assert.equal(result.stdout,fixture.illustrative_output);
   }
  }
 }finally{rmSync(dir,{recursive:true,force:true});}
});
