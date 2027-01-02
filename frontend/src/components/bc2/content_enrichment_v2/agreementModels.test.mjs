import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {agreementModels as models} from './agreementModels.mjs';
import {agreementExperiments as profiles} from '../../learning/agreementExperiments.ts';
import {projectPrediction,predictionMatches} from '../../learning/modelPrediction.ts';
const source=JSON.parse(readFileSync(new URL('../../../../../backend/app/data/intake/experience_v1/consolidated/kinetic_verbal_v3_batch12.json',import.meta.url),'utf8'));
for(const [id,problem,verb] of [
 ['kinetic.verbal.extension.021.v3','Present tense: The box of tools ___ heavy.','is'],
 ['kinetic.verbal.extension.022.v3','Each applicant ___ an ID.','has'],
 ['kinetic.verbal.extension.023.v3','Present tense: The scissors ___ sharp.','are'],
]){
 test(`exact source-bound controlled sentence: ${id}`,()=>{
  const row=source.find(x=>x.lesson_id===id);
  assert.equal(row.skill_id,'verbal.grammar');
  assert.equal(row.version,'1.0.0');
  assert.equal(row.worked_example.problem,problem);
  assert.equal(row.trust_status,'UNVERIFIED');
  const profile=profiles[id],run=models[profile.engine](Object.fromEntries(profile.fields.map(f=>[f.key,f.initial])));
  assert.equal(projectPrediction(run),verb);
  assert.ok(predictionMatches(verb,projectPrediction(run)));
  assert.equal(run.frames[0].cells[0].value,problem.replace('Present tense: ',''));
  assert.notEqual(run.frames[2].rows[0][0],run.frames[2].rows[1][0]);
 });
}
test('changing a modifying noun never changes the finite verb; changing head number does',()=>{
 const fixtures=[
  ['box','of tools','is','The box of tools is heavy.'],
  ['box','near a part','is','The box near a part is heavy.'],
  ['boxes','of tools','are','The boxes of tools are heavy.'],
  ['boxes','near a tool','are','The boxes near a tool are heavy.'],
 ];
 for(const [head,modifier,verb,sentence] of fixtures){
  const run=models.interveningAgreement({head,modifier});
  assert.equal(run.result,verb);
  assert.equal(run.frames[3].cells[0].value,sentence);
  assert.equal(run.frames[1].rows[0][0],head);
 }
 for(const modifier of ['of tools','near a tool','of parts','near a part']){
  assert.equal(models.interveningAgreement({head:'box',modifier}).result,'is');
  assert.equal(models.interveningAgreement({head:'boxes',modifier}).result,'are');
 }
});
test('each, every and all with declared count nouns',()=>{
 for(const noun of ['applicant','candidate','employee']){
  for(const determiner of ['Each','Every']){
   const run=models.eachEveryAgreement({determiner,noun});
   assert.equal(run.result,'has');
   assert.equal(run.frames[3].cells[0].value,`${determiner} ${noun} has an ID.`);
  }
  const run=models.eachEveryAgreement({determiner:'All',noun});
  assert.equal(run.result,'have');
  assert.equal(run.frames[3].cells[0].value,`All ${noun}s have an ID.`);
 }
});
test('plural-only nouns and the countable unit pair are different controllers',()=>{
 for(const noun of ['scissors','trousers']){
  for(const [construction,verb,head] of [['bare','are',noun],['one pair','is','pair'],['two pairs','are','pairs']]){
   const run=models.pluralOnlyAgreement({noun,construction});
   assert.equal(run.result,verb);
   assert.equal(run.frames[1].rows[0][0],head);
  }
 }
});
test('unsupported free text and grammatical constructions fail closed',()=>{
 assert.throws(()=>models.interveningAgreement({head:'a number',modifier:'of tools'}));
 assert.throws(()=>models.interveningAgreement({head:'box',modifier:'<script>'}));
 assert.throws(()=>models.eachEveryAgreement({determiner:'Neither',noun:'applicant'}));
 assert.throws(()=>models.eachEveryAgreement({determiner:'Each',noun:'people'}));
 assert.throws(()=>models.pluralOnlyAgreement({noun:'news',construction:'bare'}));
 assert.throws(()=>models.pluralOnlyAgreement({noun:'scissors',construction:'half a pair'}));
});
