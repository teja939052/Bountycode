import test from 'node:test';import assert from 'node:assert/strict';import {labNames,newLab,labAction,labView} from './discovery.mjs';
const run=(n,actions)=>actions.reduce((s,a)=>labAction(n,s,a),newLab(n));
const cases={binary_search:['6','9','10'],prefix_query:['append','append','append','append','3','1'],fixed_window:['0','3','1','4'],bfs:['A','B','C','D','E'],brackets:['push','push','push','pop','pop','pop'],union_find:['join','join','cycle','join'],stairs:['sum','sum','sum','sum','sum'],topological:['B','D','A','C','E'],left_join:['on','where','finish'],race:['A','B','A','B'],round_robin:['P1','P2','P3','P1','P2','P1'],work_rates:['AB','AB']};
for(const n of labNames){test(n+' completes valid path without mutating input',()=>{let start=newLab(n);const snap=structuredClone(start);let s=run(n,cases[n]);assert.ok(s.done);assert.equal(labView(n,s).actions.length,0);assert.deepEqual(start,snap);assert.throws(()=>labAction(n,s,'bad'));});test(n+' rejects unknown action',()=>assert.throws(()=>labAction(n,newLab(n),'invalid')))}
test('binary search interval and result',()=>{let s=run('binary_search',['6','9','10']);assert.equal(s.a[s.lo],73);assert.equal(s.count,3)});
test('prefix wrong range permits repair',()=>{let s=run('prefix_query',['append','append','append','append','2','1']);assert.ok(!s.done);s=labAction('prefix_query',s,'3');s=labAction('prefix_query',s,'1');assert.ok(s.done);assert.equal(s.p[3]-s.p[1],5)});
test('fixed window wrong index does not modify sum',()=>{let s=run('fixed_window',['2']);assert.equal(s.sum,8);assert.equal(s.phase,'remove');s=run('fixed_window',cases.fixed_window);assert.equal(s.best,12)});
test('BFS incorrect order rejected and distances correct',()=>{let s=run('bfs',['D']);assert.deepEqual(s.queue,['A']);s=run('bfs',cases.bfs);assert.deepEqual(s.distance,{A:0,B:1,C:1,D:2,E:2})});
test('bracket mismatch choice repairs',()=>{let s=run('brackets',['pop']);assert.equal(s.i,0);assert.equal(run('brackets',cases.brackets).max,3)});
test('union cycle',()=>assert.equal(run('union_find',cases.union_find).cycles,1));
test('DP recurrence',()=>assert.equal(run('stairs',cases.stairs).dp.at(-1),13));
test('topological invalid dependency',()=>assert.deepEqual(run('topological',['C']).order,[]));
test('left join ON versus WHERE',()=>{const on=run('left_join',['on']),where=run('left_join',['where']);assert.equal(labView('left_join',on).rows[2].cells.length,3);assert.equal(labView('left_join',where).rows[2].cells.length,1)});
test('lost update versus serialized',()=>{assert.equal(run('race',cases.race).counter,1);assert.equal(run('race',['A','A','B','B']).counter,2)});
test('round robin completion',()=>{let s=run('round_robin',cases.round_robin);assert.equal(s.t,9);assert.deepEqual(s.completion,{P3:5,P2:8,P1:9})});
test('work rates fractional finish',()=>{let s=run('work_rates',['A','AB','AB']);assert.equal(s.units,6);assert.ok(Math.abs(s.days-(2+2/3))<1e-9)});
