import test from 'node:test';
import assert from 'node:assert/strict';
import {runLab} from './engines.mjs';

test('matches both authored examples and compares plans by break-even volume',()=>{
 const out=runLab('breakEven',{fixedA:'900',variableA:'20',priceA:'50',fixedB:'500',variableB:'20',priceB:'45'});
 assert.deepEqual(out.result.plans.map(plan=>plan.breakEvenUnits),[30,20]);
 assert.equal(out.result.lowerBreakEvenPlan,'Plan B');
 assert.match(out.frames[1].detail,/900 ÷ 30/);
 const assessment=runLab('breakEven',{fixedA:'101',variableA:'5',priceA:'15',fixedB:'500',variableB:'20',priceB:'45'});
 assert.equal(assessment.result.plans[0].breakEvenUnits,11);
});

test('uses ceiling for fractional units and handles prices with no positive contribution',()=>{
 const out=runLab('breakEven',{fixedA:'101',variableA:'5',priceA:'15',fixedB:'300',variableB:'30',priceB:'30'});
 assert.deepEqual(out.result.plans.map(plan=>plan.breakEvenUnits),[11,null]);
 assert.equal(out.result.lowerBreakEvenPlan,'Plan A');
 assert.match(out.frames.at(-1).detail,/only plan with a finite/);
});

test('returns zero for zero fixed cost and distinguishes equal or unreachable plans',()=>{
 const zero=runLab('breakEven',{fixedA:'0',variableA:'50',priceA:'30',fixedB:'10',variableB:'20',priceB:'20'});
 assert.deepEqual(zero.result.plans.map(plan=>plan.breakEvenUnits),[0,null]);
 const equal=runLab('breakEven',{fixedA:'100',variableA:'10',priceA:'20',fixedB:'200',variableB:'10',priceB:'30'});
 assert.equal(equal.result.lowerBreakEvenPlan,'same');
 const unreachable=runLab('breakEven',{fixedA:'1',variableA:'10',priceA:'10',fixedB:'1',variableB:'11',priceB:'10'});
 assert.equal(unreachable.result.lowerBreakEvenPlan,'neither');
});

test('agrees with the direct contribution/ceiling oracle over bounded integer plans',()=>{
 const oracle=(fixed,variable,price)=>fixed===0?0:price<=variable?null:Math.ceil(fixed/(price-variable));
 for(let fixed=0;fixed<=64;fixed+=8){
  for(let variable=0;variable<=20;variable+=5){
   for(let price=0;price<=30;price+=5){
    const out=runLab('breakEven',{fixedA:String(fixed),variableA:String(variable),priceA:String(price),fixedB:'0',variableB:'0',priceB:'0'});
    assert.equal(out.result.plans[0].breakEvenUnits,oracle(fixed,variable,price));
    assert.ok(out.frames.length===4&&out.frames.length<=600);
   }
  }
 }
});

test('rejects fractions, negative costs and out-of-range costs',()=>{
 const valid={fixedA:'100',variableA:'10',priceA:'20',fixedB:'200',variableB:'10',priceB:'30'};
 assert.throws(()=>runLab('breakEven',{...valid,fixedA:'1.5'}),/whole number/);
 assert.throws(()=>runLab('breakEven',{...valid,variableB:'-1'}),/whole number/);
 assert.throws(()=>runLab('breakEven',{...valid,priceA:'100001'}),/whole number/);
});
