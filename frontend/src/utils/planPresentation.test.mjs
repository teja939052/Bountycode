import {test} from 'node:test';
import assert from 'node:assert/strict';
import {budgetSegments} from '../components/learning/experience/planPresentation.ts';
test('budget visualization represents accounted, planned and unallocated separately',()=>{
  assert.deepEqual(budgetSegments(100,20,50),{accounted:20,scheduled:50,unallocated:30,overflow:0});
});
test('overbudget and rest day do not create impossible bar widths',()=>{
  assert.deepEqual(budgetSegments(30,40,10),{accounted:100,scheduled:0,unallocated:0,overflow:20});
  assert.deepEqual(budgetSegments(0,0,0),{accounted:0,scheduled:0,unallocated:0,overflow:0});
});
test('nonfinite and negative inputs stay finite',()=>{
  assert.deepEqual(budgetSegments(100,NaN,-20),{accounted:0,scheduled:0,unallocated:100,overflow:0});
});
