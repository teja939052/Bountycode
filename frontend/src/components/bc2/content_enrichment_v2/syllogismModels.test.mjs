import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {syllogismModels} from './syllogismModels.mjs';
import {syllogismExperiments as profiles} from '../../learning/syllogismExperiments.ts';
import {projectPrediction,predictionMatches} from '../../learning/modelPrediction.ts';
const run=syllogismModels.categoricalEntailment;
const dir=new URL('../../../../../backend/app/data/intake/experience_v1/consolidated/',import.meta.url);
const rows=['kinetic_cross_subject_v1.json','kinetic_reasoning_v3_batch12.json','kinetic_reasoning_v3_closure.json'].flatMap(name=>JSON.parse(readFileSync(new URL(name,dir),'utf8')));
for(const [id,problem] of [
 ['kinetic.reasoning.013.v1','All coders are learners. Some coders are interns.'],
 ['kinetic.reasoning.extension.053.v3','All analysts are graduates; some analysts exist. Some graduates exist?'],
 ['kinetic.reasoning.extension.054.v3','Some engineers are musicians. Some musicians are engineers?'],
 ['kinetic.reasoning.extension.055.v3','All A are B; no B are C. No A are C?'],
 ['kinetic.reasoning.extension.087.v3','Some A are not B. Some A exist?'],
 ['kinetic.reasoning.extension.088.v3','No engineers are minors. No minors are engineers?'],
]){
 test(`exact source-bound syllogism: ${id}`,()=>{
  const row=rows.find(x=>x.lesson_id===id);
  assert.equal(row.skill_id,'reasoning.syllogisms');
  assert.equal(row.version,'1.0.0');
  assert.equal(row.worked_example.problem,problem);
  const profile=profiles[id],result=run(Object.fromEntries(profile.fields.map(f=>[f.key,f.initial])));
  assert.equal(projectPrediction(result),'must follow');
  assert.ok(predictionMatches('must follow',projectPrediction(result)));
 });
}
test('universal or disjointness gives no existential import, and invalid conversion has a countermodel',()=>{
 const input={sets:'A,B,C',premise1:'all A B',premise2:'',query:'exists B'};
 const noExist=run(input);
 assert.equal(noExist.result,'not forced');
 assert.ok(noExist.frames.at(-1).rows.some(r=>r[1]==='All named sets empty'));
 assert.equal(run({...input,premise2:'exists A'}).result,'must follow');
 assert.equal(run({...input,premise1:'some-not A B',query:'some-not B A'}).result,'not forced');
 assert.equal(run({...input,premise1:'no A B',query:'some A B'}).result,'contradicted');
 assert.equal(run({...input,premise1:'some A B',premise2:'no A B'}).result,'inconsistent premises');
});
test('entailment agrees with independent three-person finite-set evaluator',()=>{
 // At most two premise witnesses and one conclusion/counterexample witness
 // are needed. Three labelled individuals suffice for this language.
 const worlds=[];
 for(let A=0;A<8;A++)for(let B=0;B<8;B++)for(let C=0;C<8;C++)worlds.push({A,B,C});
 function evalSet(w,s){
  if(!s)return true;
  const [op,a,b]=s.split(' '),x=w[a],y=w[b];
  return op==='all'?(x&~y)===0:op==='some'?(x&y)!==0:op==='no'?(x&y)===0:op==='some-not'?(x&~y)!==0:x!==0;
 }
 const claims=['all A B','some A B','no A B','some-not A B','exists A','exists C','all B C','no B C','some B C','some C B','some-not C A'];
 for(const premise1 of claims)for(const premise2 of ['',...claims]){
  const surviving=worlds.filter(w=>evalSet(w,premise1)&&evalSet(w,premise2));
  for(const query of claims){
   const yes=surviving.some(w=>evalSet(w,query)),no=surviving.some(w=>!evalSet(w,query));
   const expected=!yes&&!no?'inconsistent premises':yes&&!no?'must follow':!yes&&no?'contradicted':'not forced';
   assert.equal(run({sets:'A,B,C',premise1,premise2,query}).result,expected);
  }
 }
});
test('unsupported statements and set shapes fail closed',()=>{
 const base={sets:'A,B',premise1:'some A B',premise2:'',query:'some B A'};
 for(const changed of [{sets:'A,A'},{sets:'A,B,C,D'},{query:'some C A'},{premise1:'some A A'},{premise1:'if A then B'},{query:''}]){
  assert.throws(()=>run({...base,...changed}));
 }
});
