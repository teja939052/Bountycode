import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {rationalQuantityModels as models} from './rationalQuantityModels.mjs';
import {rationalQuantityExperiments as profiles} from '../../learning/rationalQuantityExperiments.ts';
import {projectPrediction,predictionMatches} from '../../learning/modelPrediction.ts';
const dir=new URL('../../../../../backend/app/data/intake/experience_v1/consolidated/',import.meta.url);
const sources=['kinetic_quant_v3_batch12.json','kinetic_quant_v3_closure.json'].flatMap(name=>JSON.parse(readFileSync(new URL(name,dir),'utf8')));
for(const [id,problem,expected] of [
 ['kinetic.quant.extension.045.v3','Start with 120 items, remove 1/3, then remove 1/4 of the remainder. How many remain?','60'],
 ['kinetic.quant.extension.046.v3','Write 0.444... as a fraction in ninths; what is its numerator before reduction?',4],
 ['kinetic.quant.extension.102.v3','Find cross-product difference ad−bc for fractions 3/7 and 2/5.',1],
 ['kinetic.quant.extension.103.v3','Express 1/3+1/4 in denominator 12; find numerator.',7],
 ['kinetic.quant.extension.104.v3','Find numerator over 99 for repeating decimal 0.121212…',12],
]){
 test(`exact fraction source example: ${id}`,()=>{
   const source=sources.find(x=>x.lesson_id===id);
   assert.equal(source.skill_id,'aptitude.fractions_decimals');
   assert.equal(source.version,'1.0.0');
   assert.equal(source.worked_example.problem,problem);
   const profile=profiles[id],run=models[profile.engine](Object.fromEntries(profile.fields.map(f=>[f.key,f.initial])));
   assert.equal(projectPrediction(run),expected);
   assert.ok(predictionMatches(String(expected),expected));
 });
}
function pair(s){return s.includes('/')?s.split('/').map(BigInt):[BigInt(s),1n]}
test('sequential removal matches exact rational product, including zero and full removal',()=>{
 for(let initial=0;initial<=8;initial++)for(let d1=1;d1<=5;d1++)for(let n1=0;n1<=d1;n1++)for(let d2=1;d2<=5;d2++)for(let n2=0;n2<=d2;n2++){
   const run=models.fractionOfRemaining({initial,first:`${n1}/${d1}`,second:`${n2}/${d2}`});
   const [n,d]=pair(run.result);
   assert.equal(n*BigInt(d1*d2),d*BigInt(initial*(d1-n1)*(d2-n2)));
 }
 assert.equal(models.fractionOfRemaining({initial:1,first:'1/2',second:'1/2'}).result,'1/4');
});
test('all one/two digit blocks preserve unreduced numerators, including leading zero and repeating nine',()=>{
 for(let n=0;n<=9;n++)assert.equal(models.singleRepeatingDigit({block:String(n)}).result,n);
 for(let n=0;n<=99;n++)assert.equal(models.twoRepeatingDigits({block:String(n).padStart(2,'0')}).result,n);
 assert.match(models.twoRepeatingDigits({block:'99'}).frames.at(-1).detail,/= 1 after reduction/);
});
test('comparison and addition exact across signed fractions and non-least common denominator',()=>{
 for(let a=-4;a<=4;a++)for(let b=1;b<=6;b++)for(let c=-4;c<=4;c++)for(let d=1;d<=6;d++){
  assert.equal(models.fractionCrossProduct({a,b,c,d}).result,a*d-b*c);
  assert.equal(models.addWithCommonDenominator({a,b,c,d,target:2*b*d}).result,2*(a*d+b*c));
 }
});
test('reject invalid fractions, common denominators and ambiguous recurring block widths',()=>{
 assert.throws(()=>models.fractionOfRemaining({initial:100,first:'2/1',second:'1/2'}));
 assert.throws(()=>models.fractionOfRemaining({initial:100,first:'1/0',second:'1/2'}));
 assert.throws(()=>models.twoRepeatingDigits({block:'3'}));
 assert.throws(()=>models.singleRepeatingDigit({block:'01'}));
 assert.throws(()=>models.fractionCrossProduct({a:1,b:-2,c:1,d:3}));
 assert.throws(()=>models.addWithCommonDenominator({a:1,b:3,c:1,d:4,target:6}),/common multiple/);
});
