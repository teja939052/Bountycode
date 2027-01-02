import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {sequenceReasoningModels as models} from './sequenceReasoning.mjs';
import {sequenceReasoningExperiments as profiles} from '../../learning/sequenceReasoningExperiments.ts';
import {projectPrediction,predictionMatches} from '../../learning/modelPrediction.ts';
const source=JSON.parse(readFileSync(new URL('../../../../../backend/app/data/intake/experience_v1/consolidated/kinetic_reasoning_v3_batch12.json',import.meta.url),'utf8'));
for(const [id,problem,expected] of [
 ['kinetic.reasoning.extension.026.v3','1,3,7,13,21,?',31],
 ['kinetic.reasoning.extension.027.v3','2,7,6,9,10,11,?',14],
]){
 test(`authored worked example and prediction: ${id}`,()=>{
  const row=source.find(x=>x.lesson_id===id);
  assert.equal(row.skill_id,'reasoning.series');
  assert.equal(row.version,'1.0.0');
  assert.equal(row.worked_example.problem,problem);
  assert.equal(row.trust_status,'UNVERIFIED');
  const profile=profiles[id],run=models[profile.engine](Object.fromEntries(profile.fields.map(f=>[f.key,f.initial])));
  assert.equal(projectPrediction(run),expected);
  assert.ok(predictionMatches(String(expected),projectPrediction(run)));
  assert.equal(run.frames.at(-1).visual.items.at(-1),String(expected));
 });
}
test('second difference recurrence agrees with direct quadratic closed form for signed inputs',()=>{
 for(let start=-3;start<=3;start++)for(let d=-3;d<=3;d++)for(let dd=-3;dd<=3;dd++)for(let len=4;len<=12;len++){
   const term=i=>start+i*d+dd*i*(i-1)/2;
   const values=Array.from({length:len},(_,i)=>term(i));
   assert.equal(models.constantSecondDifferences({values:values.join(',')}).result,term(len));
 }
});
test('interleaved tracks use the correct next position for odd and even prefix lengths',()=>{
 for(let a=-2;a<=2;a++)for(let b=-2;b<=2;b++)for(let da=-2;da<=2;da++)for(let db=-2;db<=2;db++)for(let len=6;len<=12;len++){
  const term=i=>i%2===0?a+da*(i/2):b+db*((i-1)/2);
  const prefix=Array.from({length:len},(_,i)=>term(i));
  assert.equal(models.interleavedArithmetic({values:prefix.join(',')}).result,term(len));
 }
});
test('a broken rule is rejected rather than guessed, including the non-next alternating track',()=>{
 const second=models.constantSecondDifferences({values:'1,3,7,14,21'});
 assert.equal(second.result,'Rule fails');
 assert.ok(second.frames[2].visual.changed.length>0);
 const interleave=models.interleavedArithmetic({values:'2,7,6,9,10,12'});
 assert.equal(interleave.result,'Rule fails');
 assert.deepEqual(interleave.frames[2].rows.map(r=>r[2]),['Consistent','Inconsistent']);
 assert.equal(interleave.frames.at(-1).visual.items.length,6);
});
test('bounded whole-number prefix and minimum evidence constraints',()=>{
 for(const values of ['1,2,3','1,2,3,','1,2,3,4.5','1,2,3,1e2','1,2,3,1000001','',null,true,Array.from({length:13},(_,i)=>i).join(',')]){
  assert.throws(()=>models.constantSecondDifferences({values}));
 }
 assert.throws(()=>models.interleavedArithmetic({values:'1,2,3,4,5'}));
});
