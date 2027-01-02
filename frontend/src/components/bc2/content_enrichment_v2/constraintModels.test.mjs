import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {constraintModels as models} from './constraintModels.mjs';
import {constraintExperiments} from '../../learning/constraintExperiments.ts';
import {projectPrediction, predictionMatches} from '../../learning/modelPrediction.ts';

const sourceDir = new URL('../../../../../backend/app/data/intake/experience_v1/consolidated/', import.meta.url);
const source = (name,id) => JSON.parse(readFileSync(new URL(name,sourceDir),'utf8')).find(row=>row.lesson_id===id);
const examples = [
  ['kinetic_expansion01_applied_gaps.json','kinetic.expansion01.reasoning.023.v1','reasoning.constraint_satisfaction',2,'A,B,C occupy slots 1,2,3. A before B, C not in slot 2. Valid orders include A B C and C A B.'],
  ['kinetic_expansion02_systems_and_reasoning.json','kinetic.expansion02.reasoning.018.v1','reasoning.data_sufficiency',[3],'Find x given x²=9 and x is a positive integer. The unique result is 3.'],
  ['kinetic_reasoning_v3_closure.json','kinetic.reasoning.extension.086.v3','reasoning.constraint_satisfaction',2,'A,B∈{1,2}, distinct. Count?'],
];
for(const [file,id,skill,expected,problem] of examples) {
  test(`exact source-bound formative adapter: ${id}`,()=>{
    const row=source(file,id);
    assert.equal(row.skill_id,skill);
    assert.equal(row.version,'1.0.0');
    assert.equal(row.worked_example.problem,problem);
    assert.equal(row.trust_status,'UNVERIFIED');
    assert.equal(row.publication_status,'UNPUBLISHED');
    const profile=constraintExperiments[id];
    const input=Object.fromEntries(profile.fields.map(f=>[f.key,f.initial]));
    const run=models[profile.engine](input);
    const projection=projectPrediction(run);
    assert.deepEqual(projection,expected);
    assert.ok(predictionMatches(JSON.stringify(expected),projection));
    assert.ok(!predictionMatches('unrelated',projection));
    assert.ok(run.frames.every(f=>f.rows.length===f.rowIds.length && new Set(f.rowIds).size===f.rowIds.length));
  });
}
test('order clue enumeration equals exhaustive independent six-order truth table',()=>{
  const all=['ABC','ACB','BAC','BCA','CAB','CBA'];
  const precedence=['','A:B','A:C','B:A','B:C','C:A','C:B'];
  const slotClues=['',...['A','B','C'].flatMap(p=>[1,2,3].map(s=>p+':'+s))];
  for(const before of precedence) for(const forbidden of slotClues) for(const required of slotClues){
    const expected=all.filter(order=>
      (!before || order.indexOf(before[0])<order.indexOf(before[2])) &&
      (!forbidden || order[Number(forbidden[2])-1]!==forbidden[0]) &&
      (!required || order[Number(required[2])-1]===required[0]));
    const {frames,result}=models.orderingUniqueness({before,forbidden,required});
    assert.equal(result,expected.length);
    assert.deepEqual(frames.at(-1).rows.filter(r=>r[3]==='Still feasible').map(r=>r.slice(0,3).join('')),expected);
    const counts=frames.map(frame=>frame.rows.filter(r=>r[3]==='Still feasible').length);
    assert.ok(counts.every((n,i)=>i===0||n<=counts[i-1]));
  }
});
test('adding an informative or contradictory clue distinguishes uniqueness from impossibility',()=>{
  const input={before:'A:B',forbidden:'C:2',required:''};
  assert.equal(models.orderingUniqueness(input).result,2);
  assert.equal(models.orderingUniqueness({...input,required:'C:3'}).result,1);
  assert.equal(models.orderingUniqueness({...input,required:'C:2'}).result,0);
  assert.throws(()=>models.orderingUniqueness({...input,before:'A:A'}),/different people/);
  assert.throws(()=>models.orderingUniqueness({...input,forbidden:'C:0'}),/person:slot/);
  assert.throws(()=>models.orderingUniqueness({...input,required:'D:1'}),/person:slot/);
});
test('integer square and domain results match exhaustive signed-integer search',()=>{
  const domains={all:x=>true,positive:x=>x>0,nonnegative:x=>x>=0,negative:x=>x<0,nonpositive:x=>x<=0};
  for(const rhs of [...Array.from({length:151},(_,i)=>i-25),9999,10000,-10000]){
    for(const [domain,valid] of Object.entries(domains)){
      const expected=[];
      for(let x=-100;x<=100;x++)if(x*x===rhs&&valid(x))expected.push(x);
      const result=models.squareDomainSufficiency({rhs:String(rhs),domain});
      assert.deepEqual(result.result,expected);
      assert.deepEqual(result.frames.at(-1).rows.map(r=>r[0]),expected);
    }
  }
});
test('root domains reject malformed input; zero is neither positive nor negative',()=>{
  assert.deepEqual(models.squareDomainSufficiency({rhs:'0',domain:'positive'}).result,[]);
  assert.deepEqual(models.squareDomainSufficiency({rhs:'0',domain:'nonpositive'}).result,[0]);
  for(const rhs of ['','1.2','0x9','1e2','10001',null,true]){
    assert.throws(()=>models.squareDomainSufficiency({rhs,domain:'positive'}));
  }
  assert.throws(()=>models.squareDomainSufficiency({rhs:'9',domain:'real'}),/integer domain/);
});
test('ordered assignments match closed-form product, diagonal and exclusion counts',()=>{
  for(let size=1;size<=6;size++)for(const condition of ['any','same','distinct']){
    const run=models.pairAssignments({size:String(size),condition});
    assert.equal(run.result,condition==='any'?size*size:condition==='same'?size:size*(size-1));
    assert.equal(run.frames[0].rows.length,size*size);
    assert.equal(run.frames.at(-1).rows.length,run.result);
  }
  assert.throws(()=>models.pairAssignments({size:'7',condition:'distinct'}));
  assert.throws(()=>models.pairAssignments({size:'2',condition:'not equal'}));
});
