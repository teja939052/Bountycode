// Scoped cross-family seam check. The shared registry is owned by Chat 2;
// these are formative proposals, not registered or released question content.
import test from 'node:test';
import assert from 'node:assert/strict';
import {runLab,engineNames} from './engines.mjs';
import {constraintModels} from './constraintModels.mjs';
import {unitCostModels} from './unitCost.mjs';
import {sequenceReasoningModels} from './sequenceReasoning.mjs';
import {agreementModels} from './agreementModels.mjs';
import {modularArithmeticModels} from './modularArithmetic.mjs';
import {divisibilityModels} from './divisibilityModels.mjs';
import {createFactorRelationModels} from './factorRelationModels.mjs';
import {rationalQuantityModels} from './rationalQuantityModels.mjs';
import {syllogismModels} from './syllogismModels.mjs';
import {verbalEvidenceModels} from './verbalEvidenceModels.mjs';
import {dataSufficiencyModels} from './dataSufficiencyModels.mjs';
import {constraintExperiments} from '../../learning/constraintExperiments.ts';
import {unitCostExperiments} from '../../learning/unitCostExperiment.ts';
import {sequenceReasoningExperiments} from '../../learning/sequenceReasoningExperiments.ts';
import {agreementExperiments} from '../../learning/agreementExperiments.ts';
import {modularArithmeticExperiments} from '../../learning/modularArithmeticExperiments.ts';
import {divisibilityExperiments} from '../../learning/divisibilityExperiments.ts';
import {factorRelationExperiments} from '../../learning/factorRelationExperiments.ts';
import {rationalQuantityExperiments} from '../../learning/rationalQuantityExperiments.ts';
import {syllogismExperiments} from '../../learning/syllogismExperiments.ts';
import {verbalEvidenceExperiments} from '../../learning/verbalEvidenceExperiments.ts';
import {dataSufficiencyExperiments} from '../../learning/dataSufficiencyExperiments.ts';
import {projectPrediction,displayPrediction,predictionMatches} from '../../learning/modelPrediction.ts';

const engineSets=[constraintModels,unitCostModels,sequenceReasoningModels,agreementModels,
 modularArithmeticModels,divisibilityModels,createFactorRelationModels(input=>runLab('gcd',input)),
 rationalQuantityModels,syllogismModels,verbalEvidenceModels,dataSufficiencyModels];
const profileSets=[constraintExperiments,unitCostExperiments,sequenceReasoningExperiments,agreementExperiments,
 modularArithmeticExperiments,divisibilityExperiments,factorRelationExperiments,rationalQuantityExperiments,
 syllogismExperiments,verbalEvidenceExperiments,dataSufficiencyExperiments];
const engines=Object.assign({},...engineSets);
const profiles=Object.assign({},...profileSets);

test('distinct leaf operation and source-profile identities cover all 14 formerly UNBOUND Chat 4 cohort modules',()=>{
 assert.equal(Object.keys(engines).length,engineSets.reduce((n,group)=>n+Object.keys(group).length,0));
 assert.equal(Object.keys(profiles).length,profileSets.reduce((n,group)=>n+Object.keys(group).length,0));
 assert.ok(Object.keys(engines).length>=36);
 assert.ok(Object.keys(profiles).length>=44);
 const cohort=[
  'kinetic.expansion01.reasoning.023.v1','kinetic.expansion01.verbal.024.v1',
  'kinetic.expansion02.reasoning.018.v1','kinetic.expansion02.verbal.019.v1',
  'kinetic.expansion02.quant.017.v1','kinetic.verbal.017.v1','kinetic.reasoning.013.v1',
  'kinetic.verbal.extension.021.v3','kinetic.quant.extension.035.v3','kinetic.reasoning.extension.026.v3',
  'kinetic.verbal.extension.022.v3','kinetic.quant.extension.036.v3','kinetic.reasoning.extension.027.v3',
  'kinetic.verbal.extension.023.v3',
 ];
 for(const id of cohort)assert.ok(profiles[id],id);
 for(const engine of Object.keys(engines))assert.ok(Object.values(profiles).some(p=>p.engine===engine),engine);
});

const isText=x=>typeof x==='string'&&x.trim().length>0;
const isRowValue=x=>x===null||typeof x==='string'||typeof x==='boolean'||typeof x==='number'&&Number.isFinite(x);
for(const [id,profile] of Object.entries(profiles)){
 test(`formative leaf contract: ${id}`,()=>{
  assert.ok(isText(profile.title)&&isText(profile.predictionLabel)&&isText(profile.resultLabel));
  assert.ok(Array.isArray(profile.fields)&&profile.fields.length>0);
  assert.equal(new Set(profile.fields.map(f=>f.key)).size,profile.fields.length);
  for(const field of profile.fields){
   assert.ok(isText(field.key)&&isText(field.label)&&isText(field.help));
   assert.equal(typeof field.initial,'string');
  }
  assert.equal(typeof engines[profile.engine],'function');
  const values=Object.fromEntries(profile.fields.map(f=>[f.key,f.initial]));
  const run=engines[profile.engine](Object.freeze({...values}));
  assert.deepEqual(run,engines[profile.engine](values),'replay must be deterministic');
  assert.deepEqual(run,JSON.parse(JSON.stringify(run)),'frame/result must serialize without losing state');
  assert.ok(run.frames.length>1&&run.frames.length<=600,'existing player bound');
  const prediction=projectPrediction(run,profile.predictionProjection);
  assert.ok(predictionMatches(displayPrediction(prediction),prediction),'actual prediction formatter/parser round trips');
  for(const frame of run.frames){
   assert.ok(isText(frame.title)&&isText(frame.detail));
   assert.ok(Array.isArray(frame.cells));
   for(const cell of frame.cells){
    assert.ok(isText(cell.label));
    assert.equal(typeof cell.value,'string');
    assert.ok(cell.active===undefined||typeof cell.active==='boolean');
   }
   if(frame.rows!==undefined){
    assert.ok(Array.isArray(frame.headers)&&frame.headers.every(isText));
    assert.ok(frame.rows.every(row=>row.length===frame.headers.length&&row.every(isRowValue)));
   }
   if(frame.rowIds!==undefined){
    assert.equal(frame.rowIds.length,frame.rows.length);
    assert.equal(new Set(frame.rowIds).size,frame.rowIds.length);
    assert.ok(frame.rowIds.every(isText));
   }
  }
  // After the owner integrates these leaves, exercise the real registered seam
  // in exactly the same tests. Before then, make no assertion of registration.
  if(engineNames.includes(profile.engine))assert.deepEqual(runLab(profile.engine,values),run);
 });
}
