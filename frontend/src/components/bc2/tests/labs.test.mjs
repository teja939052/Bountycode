import test from 'node:test';import assert from 'node:assert/strict';import {gcd,stairs,lru,bipartite,subnet,percent,knapsack,lcs} from '../runtime/labs.mjs';
test('Euclid',()=>{assert.equal(gcd(48,18).result,6);assert.equal(gcd(0,7).result,7);assert.throws(()=>gcd(0,0))});
test('stairs boundaries',()=>{assert.equal(stairs(0).result,1);assert.equal(stairs(5).result,8);assert.throws(()=>stairs(41))});
test('LRU hits and eviction',()=>{let x=lru(2,[1,2,1,3]);assert.equal(x.result,3);assert.deepEqual(x.frames.at(-1).cache,[1,3]);assert.equal(x.frames.at(-1).evicted,2)});
test('odd cycle and disconnected',()=>{assert.equal(bipartite(3,[[0,1],[1,2],[2,0]]).result,false);assert.equal(bipartite(4,[[0,1],[2,3]]).result,true);assert.equal(bipartite(1,[[0,0]]).result,false);assert.throws(()=>bipartite(2,[[0,2]]))});
test('subnet limits',()=>{assert.equal(subnet('192.0.2.70',26).result,'192.0.2.64/26');assert.equal(subnet('255.255.255.255',0).result,'0.0.0.0/0');assert.equal(subnet('1.2.3.4',32).result,'1.2.3.4/32');assert.throws(()=>subnet('256.0.0.1',24))});
test('percentage',()=>{assert.equal(percent(100,[20,-20]).result,96);assert.equal(percent(100,[-100,50]).result,0)});
test('0/1 item not reused',()=>{assert.equal(knapsack(4,[[2,3]]).result,3);assert.equal(knapsack(5,[[2,4],[3,5]]).result,9);assert.equal(knapsack(0,[]).result,0)});
test('LCS',()=>{assert.equal(lcs('ABC','BAC').result,2);assert.equal(lcs('','abc').result,0);assert.equal(lcs('aaaa','aa').result,2)});
