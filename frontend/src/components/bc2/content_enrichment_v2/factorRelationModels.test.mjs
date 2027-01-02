import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {runLab} from './engines.mjs';
import {createFactorRelationModels} from './factorRelationModels.mjs';
import {factorRelationExperiments as profiles} from '../../learning/factorRelationExperiments.ts';
import {projectPrediction,predictionMatches} from '../../learning/modelPrediction.ts';
const models=createFactorRelationModels(input=>runLab('gcd',input));
const dir=new URL('../../../../../backend/app/data/intake/experience_v1/consolidated/',import.meta.url);
const source=['kinetic_quant_v3_batch12.json','kinetic_quant_v3_closure.json'].flatMap(name=>JSON.parse(readFileSync(new URL(name,dir),'utf8')));
for(const [id,problem,expected] of [
 ['kinetic.quant.extension.043.v3','Two collections contain 42 and 56 items. Largest identical positive group size dividing both?',14],
 ['kinetic.quant.extension.044.v3','Two alarms ring together now, repeating every 6 and 15 minutes. Minutes until next simultaneous ring?',30],
 ['kinetic.quant.extension.101.v3','Given one number 12, GCD 4, LCM 60, find the other.',20],
]){
 test(`exact factor source and canonical engine reuse: ${id}`,()=>{
   const row=source.find(x=>x.lesson_id===id);
   assert.equal(row.skill_id,'aptitude.hcf_lcm');
   assert.equal(row.version,'1.0.0');
   assert.equal(row.worked_example.problem,problem);
   const profile=profiles[id],run=models[profile.engine](Object.fromEntries(profile.fields.map(f=>[f.key,f.initial])));
   assert.equal(projectPrediction(run),expected);
   assert.ok(predictionMatches(String(expected),expected));
 });
}
test('positive group sizes and next recurrence agree with independently enumerated factors and times',()=>{
 for(let a=1;a<=40;a++)for(let b=1;b<=40;b++){
  let g=Math.min(a,b);while(a%g!==0||b%g!==0)g--;
  let l=Math.max(a,b);while(l%a!==0||l%b!==0)l++;
  assert.equal(models.equalSizeGrouping({a,b}).result,g);
  assert.equal(models.simultaneousRecurrence({a,b}).result,l);
  assert.equal(models.recoverFactorPartner({a,gcd:g,lcm:l}).result,b);
 }
});
test('necessary identity alone does not certify incorrect GCD/LCM; no integral candidate is separately shown',()=>{
 assert.equal(models.recoverFactorPartner({a:12,gcd:2,lcm:120}).result,null);
 assert.equal(models.recoverFactorPartner({a:12,gcd:3,lcm:10}).result,null);
 assert.throws(()=>models.recoverFactorPartner({a:1,gcd:1,lcm:100001}),/not a proof of inconsistency/);
 assert.throws(()=>models.equalSizeGrouping({a:0,b:2}));
 assert.throws(()=>models.simultaneousRecurrence({a:'2.5',b:3}));
});
