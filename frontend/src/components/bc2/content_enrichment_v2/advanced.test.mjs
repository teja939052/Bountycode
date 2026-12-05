import test from 'node:test';import assert from 'node:assert/strict';import fs from 'node:fs';import {runLab} from './engines.mjs';
const fixtures=JSON.parse(fs.readFileSync(new URL('./advanced.fixtures.json',import.meta.url)));
for(const {name,inputs,expected} of fixtures)test(name,()=>{const r=runLab(name,inputs);assert.deepEqual(r.result,expected);assert.ok(r.frames.length>0);for(const f of r.frames){assert.equal(typeof f.title,'string');assert.ok(Array.isArray(f.cells))}});
for(const [name,inputs] of [['answerSearch',{values:'-1,2',groups:'1'}],['cycle',{values:'1,2',entry:'4'}],['mergeLists',{left:'2,1',right:'3'}],['pageAddress',{address:'1',size:'3'}],['linear',{a:'0',b:'1',c:'2'}],['bipartite',{n:'2',edges:'0:3'}]])test('reject '+name,()=>assert.throws(()=>runLab(name,inputs)));
test('acyclic list',()=>assert.equal(runLab('cycle',{values:'1,2',entry:'-1'}).result,false));
test('negative cycle',()=>assert.equal(runLab('bellman',{n:'2',edges:'0:1:-1,1:0:-1',start:'0'}).result.negativeCycle,true));
test('disconnected forest',()=>assert.equal(runLab('kruskal',{n:'3',edges:'0:1:2'}).result.connected,false));
