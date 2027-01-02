import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {verbalEvidenceModels as models} from './verbalEvidenceModels.mjs';
import {verbalEvidenceExperiments as profiles} from '../../learning/verbalEvidenceExperiments.ts';
import {projectPrediction,predictionMatches} from '../../learning/modelPrediction.ts';
const dir=new URL('../../../../../backend/app/data/intake/experience_v1/consolidated/',import.meta.url);
const source=['kinetic_cross_subject_v1.json','kinetic_expansion01_applied_gaps.json','kinetic_expansion02_systems_and_reasoning.json','kinetic_verbal_v3_batch12.json','kinetic_verbal_v3_closure.json'].flatMap(name=>JSON.parse(readFileSync(new URL(name,dir),'utf8')));
for(const [id,skill,problem,expected] of [
 ['kinetic.expansion01.verbal.024.v1','verbal.reading_comprehension','Passage: In a 20-person pilot, average completion time fell from 12 to 10 minutes. The author recommends another trial before rollout.','evidence'],
 ['kinetic.verbal.extension.056.v3','verbal.reading_comprehension','Text: Lab closes at five. Claim: It closes at five.','stated'],
 ['kinetic.verbal.extension.057.v3','verbal.reading_comprehension','Text: Trees cool streets. Shade reduces heat and leaves release water. Claim: Trees cool streets.','central claim'],
 ['kinetic.verbal.extension.058.v3','verbal.reading_comprehension','Text: Some students prefer online lessons. Claim: At least one prefers them.','entailed'],
 ['kinetic.verbal.017.v1','verbal.para_jumbles','A: A team built a prototype. B: It failed under heavy traffic. C: Therefore, the team added caching.',0],
 ['kinetic.verbal.extension.061.v3','verbal.para_jumbles','A: A new server arrived. B: It was installed. Best order?',0],
 ['kinetic.verbal.extension.062.v3','verbal.para_jumbles','A: Team drafted a plan. B: Then it reviewed the plan. Best order?',0],
 ['kinetic.verbal.extension.079.v3','verbal.para_jumbles','A: Caches avoid repeated work. B: For example, a browser stores images. Order?',0],
 ['kinetic.expansion02.verbal.019.v1','verbal.business_communication','A release test fails only in staging; root cause not yet known. Say: staging checkout is failing; investigation is ongoing; next update at 4 PM.',0],
]){
 test(`exact source-bound verbal case: ${id}`,()=>{
  const row=source.find(row=>row.lesson_id===id);
  assert.equal(row.version,'1.0.0');
  assert.equal(row.skill_id,skill);
  assert.equal(row.worked_example.problem,problem);
  const profile=profiles[id],run=models[profile.engine](Object.fromEntries(profile.fields.map(f=>[f.key,f.initial])));
  assert.equal(projectPrediction(run),expected);
  assert.ok(predictionMatches(String(expected),expected));
 });
}
test('all fixed evidence contrasts have the expected classification and correct relevant source spans',()=>{
 for(const [name,expected] of [
  ['pilotClaimEvidence',['evidence','recommendation','unsupported','unsupported']],
  ['explicitClaimEvidence',['stated','inferred','unsupported']],
  ['centralClaimEvidence',['central claim','supporting detail','supporting detail','unsupported']],
  ['qualifierClaimEvidence',['entailed','not established','contradicted','not established']],
 ])for(const [i,kind] of expected.entries()){
  const run=models[name]({claim:String.fromCharCode(65+i)});
  assert.equal(run.result,kind);
  assert.ok(run.frames[1].rows.every((row,j)=>row[1]===run.frames[0].rows[j][1]));
 }
 const pilot=models.pilotClaimEvidence({claim:'B'});
 assert.deepEqual(pilot.frames[1].rows.map(r=>r[2]),['Not needed for this claim','Relevant to claim']);
 assert.ok(models.explicitClaimEvidence({claim:'C'}).frames[1].rows.every(r=>r[2]==='Not needed for this claim'));
});
test('all prototype permutations check the pronoun and cause-response dependencies independently',()=>{
 const cases={'A,B,C':0,'A,C,B':1,'B,A,C':1,'B,C,A':1,'C,A,B':1,'C,B,A':2};
 for(const [order,expected] of Object.entries(cases)){
  const run=models.prototypeParagraphOrder({order});
  assert.equal(run.result,expected);
  assert.equal(run.frames[1].rows.filter(r=>r[2]==='Broken').length,expected);
 }
 for(const name of ['serverParagraphOrder','temporalParagraphOrder','exampleParagraphOrder']){
  assert.equal(models[name]({order:'A,B'}).result,0);
  assert.equal(models[name]({order:'B,A'}).result,1);
 }
});
test('every update variant evaluates only the three declared source-situation criteria',()=>{
 for(const status of ['A','B','C'])for(const cause of ['A','B','C'])for(const next of ['A','B','C']){
  const run=models.uncertaintyUpdate({status,cause,next});
  assert.equal(run.result,[status,cause,next].filter(v=>v!=='A').length);
  assert.equal(run.result,run.frames[2].rows.filter(r=>r[1]==='Needs revision').length);
 }
});
test('unsupported free text and malformed permutations fail closed',()=>{
 for(const claim of ['',null,'The pilot proves it','E'])assert.throws(()=>models.pilotClaimEvidence({claim}));
 for(const order of ['A,B,B','A,B','A,B,C,D','A,D,C',''])assert.throws(()=>models.prototypeParagraphOrder({order}));
 assert.throws(()=>models.uncertaintyUpdate({status:'A',cause:'unknown text',next:'A'}));
});
