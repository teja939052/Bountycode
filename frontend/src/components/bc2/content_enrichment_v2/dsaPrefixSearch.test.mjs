import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {spawnSync} from "node:child_process";
import {runLab} from "./engines.mjs";

const run=(engine,a,params)=>runLab(engine,{values:a.join(","),...params});
const below="countPrefixesBelow",reach="firstPrefixReaching",balance="equilibriumIndices";
const source=JSON.parse(readFileSync(new URL("../../../../../backend/app/data/intake/experience_v1/consolidated/kinetic_dsa_v5_matrix_bits_windows_prefix.json",import.meta.url),"utf8"));
const cases=[
 ["kinetic.dsa.pattern.prefix.18.v5",below,[4,-6,3],{threshold:2},0,2],
 ["kinetic.dsa.pattern.prefix.18.v5",below,[2,-1,2,-4],{threshold:1},1,1],
 ["kinetic.dsa.pattern.prefix.20.v5",reach,[2,0,3,4],{threshold:5},0,3],
 ["kinetic.dsa.pattern.prefix.20.v5",reach,[1,2,0],{threshold:4},1,4],
 ["kinetic.dsa.pattern.prefix.21.v5",balance,[1,7,3,6,5,6],{mode:"first"},0,3],
 ["kinetic.dsa.pattern.prefix.21.v5",balance,[1,2,3],{mode:"first"},1,-1],
];
test("exact source identities and native Python teaching examples match model outputs",()=>{
 for(const [id,engine,a,params,index,expected] of cases){
  const row=source.find(item=>item.lesson_id===id);
  assert.equal(row.version,"1.0.0");assert.equal(row.skill_id,"dsa.prefix_sum");
  const c=row.worked_example.teaching_cases[index],m=run(engine,a,params);
  assert.equal(c.illustrative_output,expected+"\n");
  assert.equal(m.result,expected);assert.equal(m.provenance,"authored-conceptual");
  for(const code of [c.code,m.source]){
   const actual=spawnSync("python3",["-c",code],{encoding:"utf8",timeout:5000});
   assert.equal(actual.status,0,actual.stderr);assert.equal(actual.stdout,c.illustrative_output);
  }
  assert.ok(m.frames.every(f=>!f.source_line||f.source_line<=m.source.trimEnd().split("\n").length));
 }
});
function* arrays(n){
 if(!n){yield [];return;}
 for(const a of arrays(n-1))for(const x of [-2,-1,0,1,2])yield [...a,x];
}
const sum=a=>a.reduce((s,x)=>s+x,0);
test("all bounded short signed prefixes agree with independent brute-force counts and first-reaching search",()=>{
 for(let n=0;n<=3;n++)for(const a of arrays(n))for(let threshold=-4;threshold<=4;threshold++){
  const p=Array.from({length:n+1},(_,i)=>sum(a.slice(0,i)));
  const count=p.slice(1).filter(x=>x<threshold).length;
  const b=run(below,a,{threshold}),r=run(reach,a,{threshold});
  assert.deepEqual(b.prefix,p);assert.equal(b.result,count);assert.equal(b.sortedResult,count);
  assert.deepEqual(b.sortedPrefix,p.slice(1).sort((x,y)=>x-y));
  const expected=p.findIndex(x=>x>=threshold);
  assert.equal(r.result,expected<0?n+1:expected);
  assert.equal(r.nonnegative,a.every(x=>x>=0));if(r.nonnegative)assert.equal(r.binaryResult,r.result);
  assert.equal(b.counts.scan,n);assert.ok(b.counts.sort>=0&&b.counts.search<=Math.ceil(Math.log2(n+1)));
 }
});
test("counterexample exposes the first missed prefix and invalid binary movement",()=>{
 const a=[4,-6,3],b=run(below,a,{threshold:2}),r=run(reach,a,{threshold:2});
 assert.equal(b.firstMiss,2);assert.equal(b.stopCount,0);assert.equal(b.result,2);
 assert.equal(r.result,1);assert.equal(r.binaryResult,4);
 assert.ok(r.frames.some(f=>f.stage==="Counterexample: unjustified lower bound"));
 assert.equal(run(reach,[0,0],{threshold:0}).result,0);
 assert.equal(run(reach,[],{threshold:1}).result,1);
});
test("first and all equilibrium-index policies agree with direct left/right sums",()=>{
 for(let n=0;n<=4;n++)for(const a of arrays(n)){
  const expected=a.map((_,i)=>i).filter(i=>sum(a.slice(0,i))===sum(a.slice(i+1)));
  const first=run(balance,a,{mode:"first"}),all=run(balance,a,{mode:"all"});
  assert.equal(first.result,expected[0]??-1);assert.deepEqual(all.result,expected);
  assert.equal(first.comparisons,expected.length?expected[0]+1:n);assert.equal(all.comparisons,n);
 }
 const all=run(balance,[0,0,0],{mode:"all"});assert.deepEqual(all.result,[0,1,2]);
 const native=spawnSync("python3",["-c",all.source],{encoding:"utf8",timeout:5000});
 assert.equal(native.status,0,native.stderr);assert.equal(native.stdout,"[0, 1, 2]\n");
});
test("invalid boundary inputs fail closed and maximum-sized traces are bounded",()=>{
 for(const engine of [below,reach,balance]){
  assert.throws(()=>runLab(engine,{values:"2,,3",threshold:2,mode:"first"}));
  assert.throws(()=>run(engine,Array(33).fill(0),{threshold:2,mode:"first"}));
  const model=run(engine,Array.from({length:32},(_,i)=>i%2?-10000:10000),{threshold:3,mode:"all"});
  assert.ok(model.frames.length<600);
 }
 assert.throws(()=>run(below,[1],{threshold:"0x10"}));assert.throws(()=>run(balance,[1],{mode:"bad"}));
});
