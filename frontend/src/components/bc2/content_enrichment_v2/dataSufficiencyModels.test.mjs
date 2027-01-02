import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {dataSufficiencyModels} from './dataSufficiencyModels.mjs';
import {dataSufficiencyExperiments as profiles} from '../../learning/dataSufficiencyExperiments.ts';
import {projectPrediction,predictionMatches} from '../../learning/modelPrediction.ts';
const run=dataSufficiencyModels.exactStatementSufficiency;
const dir=new URL('../../../../../backend/app/data/intake/experience_v1/consolidated/',import.meta.url);
const rows=['kinetic_reasoning_v2_foundations.json','kinetic_reasoning_v3_batch12.json','kinetic_reasoning_v3_closure.json'].flatMap(name=>JSON.parse(readFileSync(new URL(name,dir),'utf8')));
const I='insufficient',S='sufficient',C='inconsistent';
for(const [id,problem,expected,value] of [
 ['kinetic.reasoning.018.v2','Find x. I: x+y=10. II: y=3. Which statements suffice?',[I,I,S],'7'],
 ['kinetic.reasoning.extension.061.v3','Find x+y. I: x+y=10. II: x=3.',[S,I,S],'10'],
 ['kinetic.reasoning.extension.062.v3','Find x. I: x+y=8. II: x−y=2.',[I,I,S],'5'],
 ['kinetic.reasoning.extension.091.v3','Find xy. I:x=0. II:y=5.',[S,I,S],'0'],
]){
 test(`source-bound statement sufficiency: ${id}`,()=>{
  const row=rows.find(r=>r.lesson_id===id);
  assert.equal(row.skill_id,'reasoning.data_sufficiency');
  assert.equal(row.version,'1.0.0');
  assert.equal(row.worked_example.problem,problem);
  const profile=profiles[id],result=run(Object.fromEntries(profile.fields.map(f=>[f.key,f.initial])));
  assert.deepEqual(projectPrediction(result),expected);
  assert.ok(predictionMatches(JSON.stringify(expected),expected));
  assert.equal(result.frames.at(-1).rows[2][2],value);
 });
}
test('redundancy, contradiction, rational answer, zero factors and empty equation',()=>{
 assert.deepEqual(run({first:'1,1,8',second:'2,2,16',target:'x'}).result,[I,I,I]);
 assert.deepEqual(run({first:'1,1,8',second:'2,2,17',target:'sum'}).result,[S,S,C]);
 const fraction=run({first:'2,0,1',second:'0,1,3',target:'product'});
 assert.deepEqual(fraction.result,[I,I,S]);
 assert.equal(fraction.frames.at(-1).rows[2][2],'3/2');
 assert.deepEqual(run({first:'0,1,0',second:'0,0,0',target:'product'}).result,[S,I,S]);
 assert.deepEqual(run({first:'0,0,1',second:'0,0,0',target:'x'}).result,[C,I,C]);
});
test('exact status agrees with independent bounded half-integer lattice for small coefficient systems',()=>{
 // For coefficients/rhs in [-1,1], full-rank solutions have denominator at
 // most two, while any feasible rank-one line has at least three samples in
 // this lattice. Nonconstant target polynomial must differ on those samples.
 const eqs=[];
 for(let a=-1;a<=1;a++)for(let b=-1;b<=1;b++)for(let c=-1;c<=1;c++)eqs.push([a,b,c]);
 const pairs=[];
 for(let x=-8;x<=8;x++)for(let y=-8;y<=8;y++)pairs.push([x,y]); // twice the rational coordinates
 const valid=(p,[a,b,c])=>a*p[0]+b*p[1]===2*c;
 const evaluate=(group,target)=>{
   const feasible=pairs.filter(p=>group.every(e=>valid(p,e)));
   if(!feasible.length)return C;
   const values=new Set(feasible.map(([x,y])=>target==='x'?x:target==='y'?y:target==='sum'?x+y:x*y));
   return values.size===1?S:I;
 };
 for(const first of eqs)for(const second of eqs)for(const target of ['x','y','sum','product']){
  const expected=[[first],[second],[first,second]].map(g=>evaluate(g,target));
  assert.deepEqual(run({first:first.join(','),second:second.join(','),target}).result,expected);
 }
});
test('every witness actually satisfies its tested equation(s); unsupported input fails closed',()=>{
 const result=run({first:'2,3,1',second:'1,-2,4',target:'sum'});
 const groups=[[[2,3,1]],[[1,-2,4]],[[2,3,1],[1,-2,4]]];
 const rational=s=>{const [n,d='1']=s.split('/').map(BigInt);return [n,BigInt(d)]}
 for(let i=0;i<3;i++)for(const row of result.frames[i+1].rows){
  const [xn,xd]=rational(row[1]),[yn,yd]=rational(row[2]);
  for(const [a,b,c] of groups[i])assert.equal(BigInt(a)*xn*yd+BigInt(b)*yn*xd,BigInt(c)*xd*yd);
 }
 for(const first of ['1,2','x,1,2','1/2,3,4','21,0,1','0,0,1001',''])assert.throws(()=>run({first,second:'1,0,1',target:'x'}));
 assert.throws(()=>run({first:'1,0,1',second:'1,0,1',target:'toString'}));
});
