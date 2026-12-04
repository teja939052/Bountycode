import test from 'node:test';import assert from 'node:assert/strict';import {prefix,windowTrace,stackTrace,aliasTrace,percentages,bfs} from '../runtime/labs.mjs';
test('prefix negatives and empty',()=>{assert.deepEqual(prefix([-2,3]),[0,-2,1]);assert.deepEqual(prefix([]),[0])});
test('window negative',()=>assert.deepEqual(windowTrace([-5,-2,-4],2).map(x=>x.sum),[-7,-6]));
test('window invalid',()=>assert.throws(()=>windowTrace([],1)));
test('stack underflow',()=>assert.deepEqual(stackTrace([{kind:'pop'},{kind:'push',value:3},{kind:'pop'}]).map(x=>x.value),[null,null,3]));
test('alias vs copy',()=>{assert.deepEqual(aliasTrace([1],0,2,false).a,[2]);assert.deepEqual(aliasTrace([1],0,2,true).a,[1])});
test('percent composition',()=>assert.ok(Math.abs(percentages(100,[20,-20]).at(-1)-96)<1e-9));
test('bfs cycles',()=>assert.deepEqual(bfs([[0,1],[0,2],[1,0],[2,1]],0).map(x=>x.visit),[0,1,2]));
test('bounds',()=>{assert.throws(()=>prefix([Infinity]));assert.throws(()=>bfs([[0,64]],0));assert.throws(()=>percentages(100,[-101]))});
