import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {unitCostModels} from './unitCost.mjs';
import {unitCostExperiments} from '../../learning/unitCostExperiment.ts';
import {projectPrediction, predictionMatches} from '../../learning/modelPrediction.ts';
const model=unitCostModels.unitCostSensitivity;
const id='kinetic.expansion02.quant.017.v1';
const profile=unitCostExperiments[id];
const defaults=Object.fromEntries(profile.fields.map(f=>[f.key,f.initial]));
test('exact source profile matches authored example and explicit third volume',()=>{
 const rows=JSON.parse(readFileSync(new URL('../../../../../backend/app/data/intake/experience_v1/consolidated/kinetic_expansion02_systems_and_reasoning.json',import.meta.url),'utf8'));
 const row=rows.find(x=>x.lesson_id===id);
 assert.equal(row.version,'1.0.0');
 assert.equal(row.skill_id,'aptitude.quantitative');
 assert.equal(row.worked_example.problem,'Fixed cost ₹1200, variable ₹10 per item. At 100 items average cost is ₹22; at 200 it is ₹16.');
 assert.equal(row.trust_status,'UNVERIFIED');
 const run=model(defaults);
 assert.deepEqual(projectPrediction(run),['22','16','14']);
 assert.ok(predictionMatches('["22","16","14"]',projectPrediction(run)));
 assert.equal(run.frames.length,5);
 assert.deepEqual(run.frames.at(-1).rows.map(row=>row.slice(0,5)),[
   ['100','1200','1000','12','10'],['200','1200','2000','6','10'],['300','1200','3000','4','10'],
 ]);
});
function rational(s){
 if(s.includes('/'))return s.split('/').map(BigInt);
 const [w,d='']=s.split('.');
 return [BigInt(w+d),10n**BigInt(d.length)];
}
test('exact cost identity and rounded paise agree with independent cross multiplication',()=>{
 for(const fixed of [0,1,3,17,100,999,10001])for(const variable of [0,1,7,99,101,1000]){
   const asMoney=c=>(c/100).toFixed(2);
   for(const q of [1,2,3,7,20,99,100000]){
     const run=model({...defaults,fixed:asMoney(fixed),variable:asMoney(variable),volumeA:String(q)});
     const [n,d]=rational(run.result[0]);
     const total=BigInt(fixed)+BigInt(variable)*BigInt(q);
     assert.equal(n*BigInt(q)*100n,total*d);
     const rounded=run.frames[1].rows[0][6];
     // Independent paise tolerance test: nearest integer; ties round up.
     const paise=BigInt(rounded.replace('.',''));
     const delta=paise*BigInt(q)-total;
     assert.ok(delta*2n>=-BigInt(q)&&delta*2n<=BigInt(q));
     assert.notEqual(delta*2n,-BigInt(q));
   }
 }
});
test('rounding does not change exact result; zero fixed component is constant',()=>{
 const run=model({...defaults,fixed:'0.01',variable:'0',volumeA:'2',volumeB:'3',volumeC:'4'});
 assert.deepEqual(run.result,['1/200','1/300','1/400']);
 assert.deepEqual(run.frames.at(-1).rows.map(row=>row[6]),['0.01','0.00','0.00']);
 assert.deepEqual(model({...defaults,fixed:'0',variable:'0.25'}).result,['0.25','0.25','0.25']);
});
test('rejects undefined volume, negative or imprecise money and malformed inputs',()=>{
 for(const volumeA of ['0','-1','1.5','100001','1e2','',null,true])assert.throws(()=>model({...defaults,volumeA}));
 for(const fixed of ['-1','1.001','1e3','1000001','',null,true])assert.throws(()=>model({...defaults,fixed}));
 assert.throws(()=>model({...defaults,variable:'100000.01'}));
});
