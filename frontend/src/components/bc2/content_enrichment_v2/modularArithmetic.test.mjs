import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {modularArithmeticModels as models} from './modularArithmetic.mjs';
import {modularArithmeticExperiments as profiles} from '../../learning/modularArithmeticExperiments.ts';
import {projectPrediction,predictionMatches} from '../../learning/modelPrediction.ts';
const sourceDir=new URL('../../../../../backend/app/data/intake/experience_v1/consolidated/',import.meta.url);
const source=JSON.parse(readFileSync(new URL('kinetic_quant_v3_batch12.json',sourceDir),'utf8')).concat(JSON.parse(readFileSync(new URL('kinetic_quant_v3_closure.json',sourceDir),'utf8')));
for(const [id,problem,expected] of [
 ['kinetic.quant.extension.035.v3','Find the nonnegative remainder of 83+49 modulo 7.',6],
 ['kinetic.quant.extension.036.v3','Find the remainder of 23×19 modulo 5.',2],
 ['kinetic.quant.extension.095.v3','Find nonnegative remainder of 3−12 modulo 5.',1],
 ['kinetic.quant.extension.037.v3','Find the units digit of 7^13.',7],
]){
 test(`exact source-bound default: ${id}`,()=>{
  const row=source.find(x=>x.lesson_id===id);
  assert.equal(row.skill_id,'aptitude.number_systems');
  assert.equal(row.version,'1.0.0');
  assert.equal(row.worked_example.problem,problem);
  assert.equal(row.trust_status,'UNVERIFIED');
  const profile=profiles[id],run=models[profile.engine](Object.fromEntries(profile.fields.map(f=>[f.key,f.initial])));
  assert.equal(projectPrediction(run),expected);
  assert.ok(predictionMatches(String(expected),expected));
 });
}
test('residue operations agree with independent Euclidean quotient definition',()=>{
 const ops={modularAddition:(a,b)=>a+b,modularProduct:(a,b)=>a*b,modularSubtraction:(a,b)=>a-b};
 for(const [name,op] of Object.entries(ops))for(let a=-10;a<=10;a++)for(let b=-10;b<=10;b++)for(let m=1;m<=10;m++){
  const n=op(a,b),expected=n-m*Math.floor(n/m),run=models[name]({a,b,modulus:m});
  assert.equal(run.result,expected);
  assert.ok(run.result>=0&&run.result<m);
  for(const [,v,q,r] of run.frames.at(-1).rows)assert.equal(v,q*m+r);
 }
});
test('max inputs remain exact and modulus 1 always has remainder zero',()=>{
 assert.equal(models.modularProduct({a:100000,b:-99999,modulus:99991}).result,99919);
 assert.equal(models.modularSubtraction({a:-100000,b:100000,modulus:1}).result,0);
});
test('cycle model agrees with direct BigInt powers for all unit digits and varied exponents',()=>{
 for(let base=0;base<=99;base++)for(let exponent=1;exponent<=64;exponent++){
  const expected=Number(BigInt(base)**BigInt(exponent)%10n);
  const run=models.positivePowerUnitDigit({base,exponent});
  assert.equal(run.result,expected);
  assert.ok(run.frames[1].rows.length<=10);
  const selected=run.frames.at(-1).visual.changed[0];
  assert.equal(Number(run.frames.at(-1).visual.items[selected]),expected);
 }
 assert.equal(models.positivePowerUnitDigit({base:7,exponent:1000000000}).result,1);
});
test('rejects unsupported modulus, exponent, nonintegral or malformed inputs',()=>{
 for(const modulus of [0,-1,'1.5','',null,true,100001])assert.throws(()=>models.modularAddition({a:1,b:2,modulus}));
 for(const a of ['1e3','0x8',100001,NaN,Infinity])assert.throws(()=>models.modularSubtraction({a,b:2,modulus:5}));
 for(const exponent of [0,-1,1000000001,'1e9'])assert.throws(()=>models.positivePowerUnitDigit({base:7,exponent}));
});
