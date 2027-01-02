import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {divisibilityModels as models} from './divisibilityModels.mjs';
import {divisibilityExperiments as profiles} from '../../learning/divisibilityExperiments.ts';
import {projectPrediction,predictionMatches} from '../../learning/modelPrediction.ts';
const dir=new URL('../../../../../backend/app/data/intake/experience_v1/consolidated/',import.meta.url);
const sources=['kinetic_quant_v3_batch12.json','kinetic_quant_v3_closure.json'].flatMap(name=>JSON.parse(readFileSync(new URL(name,dir),'utf8')));
for(const [id,problem,expected] of [
 ['kinetic.quant.extension.038.v3','In the three-digit number 4x2, find the smallest digit x that makes it divisible by 9.',3],
 ['kinetic.quant.extension.039.v3','How many multiples of 6 lie in the inclusive interval 13 to 48?',6],
 ['kinetic.quant.extension.098.v3','Find x in 4x3 to make the number divisible by 11.',7],
 ['kinetic.quant.extension.099.v3','Largest multiple of 8 not exceeding 97?',96],
]){
 test(`exact divisibility lesson default: ${id}`,()=>{
  const row=sources.find(x=>x.lesson_id===id);
  assert.equal(row.skill_id,'aptitude.divisibility_rules');
  assert.equal(row.version,'1.0.0');
  assert.equal(row.worked_example.problem,problem);
  assert.equal(row.trust_status,'UNVERIFIED');
  const profile=profiles[id],run=models[profile.engine](Object.fromEntries(profile.fields.map(f=>[f.key,f.initial])));
  assert.equal(projectPrediction(run),expected);
  assert.ok(predictionMatches(String(expected),expected));
 });
}
test('digit rules match independent exact integer divisibility for all three-digit templates',()=>{
 for(let left=1;left<=9;left++)for(let right=0;right<=9;right++)for(const [name,d] of [['missingDigitNine',9],['missingDigitEleven',11]]){
  const expected=Array.from({length:10},(_,x)=>x).filter(x=>(100*left+10*x+right)%d===0);
  const run=models[name]({left,right});
  assert.equal(run.result,expected[0]??null);
  assert.deepEqual(run.frames.at(-1).rows.map(row=>row[0]),expected);
 }
 assert.deepEqual(models.missingDigitNine({left:4,right:5}).frames.at(-1).rows.map(row=>row[0]),[0,9]);
 assert.equal(models.missingDigitEleven({left:4,right:6}).result,null);
});
test('range count agrees with direct enumeration over signed inclusive bounds',()=>{
 for(let left=-20;left<=20;left++)for(let right=left;right<=20;right++)for(let divisor=1;divisor<=12;divisor++){
  let count=0;
  for(let n=left;n<=right;n++)if(n%divisor===0)count++;
  assert.equal(models.countInclusiveMultiples({left,right,divisor}).result,count);
 }
 assert.equal(models.countInclusiveMultiples({left:-1000000,right:1000000,divisor:1}).result,2000001);
});
test('largest multiple never exceeds bound and successor always exceeds it',()=>{
 for(let bound=-100;bound<=100;bound++)for(let divisor=1;divisor<=24;divisor++){
  const value=models.largestMultipleAtMost({bound,divisor}).result;
  assert.ok(value%divisor===0&&value<=bound&&value+divisor>bound);
 }
});
test('malformed or infeasible input is explicit',()=>{
 assert.throws(()=>models.missingDigitNine({left:0,right:1}));
 assert.throws(()=>models.missingDigitEleven({left:4,right:10}));
 assert.throws(()=>models.countInclusiveMultiples({left:1,right:0,divisor:1}),/lower bound/);
 assert.throws(()=>models.largestMultipleAtMost({bound:5,divisor:0}));
 assert.throws(()=>models.countInclusiveMultiples({left:'1e3',right:1000,divisor:1}));
});
