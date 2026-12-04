import {test} from 'node:test';import assert from 'node:assert/strict';import {initial,step} from '../runtime/trace.mjs';
test('negative values and immutability',()=>{let s=initial([3,-5,1]);let t=step(s);assert.equal(s.total,0);assert.equal(step(step(t)).total,-1)});
test('empty and completed',()=>{let s=initial([]);assert.equal(step(s),s);s=step(initial([4]));assert.equal(step(s),s)});
test('invalid inputs',()=>{for(const x of [[NaN],[1.5],Array(33).fill(0),[1000001]])assert.throws(()=>initial(x))});
