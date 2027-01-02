import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {spawnSync} from "node:child_process";
import {triangularPairLoops} from "./triangularPairLoops.mjs";
const run=(n,mode="distinct")=>triangularPairLoops({n,mode});
test("matches the pinned source example and design boundary",()=>{
 const source=JSON.parse(readFileSync(new URL("../../../../../backend/app/data/intake/experience_v1/consolidated/kinetic_beginner_v2.json",import.meta.url),"utf8"));
 const matches=source.filter(r=>r.lesson_id==="kinetic.beginner.loops.19.v1");
 assert.equal(matches.length,1);const lesson=matches[0];
 assert.equal(lesson.version,"1.0.0");assert.equal(lesson.skill_id,"coding.nested_loops");
 assert.equal(lesson.worked_example.problem,"For i=0..3 inclusive, for j=i+1..3 inclusive, visit (i,j).");
 const model=run(4);
 assert.deepEqual(model.rowCounts,[3,2,1,0]);
 assert.deepEqual(model.pairs,[[0,1],[0,2],[0,3],[1,2],[1,3],[2,3]]);
 assert.equal(model.result,6);assert.deepEqual(model.first,[0,1]);assert.deepEqual(model.last,[2,3]);
});
test("independent coordinate oracle and exact cumulative state for every bounded size and mode",()=>{
 for(let n=0;n<=12;n++)for(const mode of ["distinct","ordered","all"]){
  const model=run(n,mode),oracle=Array.from({length:n*n},(_,k)=>[Math.floor(k/n),k%n]).filter(([i,j])=>mode==="distinct"?i<j:mode==="ordered"?i!==j:true);
  assert.deepEqual(model.pairs,oracle);assert.equal(model.result,oracle.length);
  assert.deepEqual(model.first,oracle[0]??null);assert.deepEqual(model.last,oracle.at(-1)??null);
  assert.equal(model.candidateIterations,mode==="distinct"?oracle.length:n*n);
  assert.equal(model.rowCounts.reduce((a,b)=>a+b,0),oracle.length);
  let previous=0;
  for(const frame of model.frames){
   const count=Number(frame.cells.find(c=>c.label==="total pair visits").value);
   assert.ok(count===previous||count===previous+1);previous=count;
   assert.equal(frame.board?.selected.length??0,count);
   assert.ok(frame.source_line>=1&&frame.source_line<=model.source.trimEnd().split("\n").length);
  }
  assert.ok(model.frames.length<=170);assert.equal(previous,model.result);
  assert.equal(model.provenance,"authored-conceptual");
 }
});
test("native Python executes each bounded authored counting scenario",()=>{
 const pair=p=>p?`(${p[0]}, ${p[1]})`:"None";
 for(let n=0;n<=12;n++)for(const mode of ["distinct","ordered","all"]){
  const model=run(n,mode),process=spawnSync("python3",["-c",model.source],{encoding:"utf8",timeout:5000});
  assert.equal(process.status,0,process.stderr);
  assert.equal(process.stdout,`${model.result} ${pair(model.first)} ${pair(model.last)}\n`);
 }
});
test("rejects invalid input and distinguishes self-pairs from ordered distinct pairs",()=>{
 for(const n of ["", "-1", "1.5", "13", "abc", "1e1","0x4"])assert.throws(()=>run(n),/whole number/);
 assert.throws(()=>run(4,"unknown"),/Choose/);
 assert.equal(run(1).result,0);assert.equal(run(1,"ordered").result,0);assert.equal(run(1,"all").result,1);
});
