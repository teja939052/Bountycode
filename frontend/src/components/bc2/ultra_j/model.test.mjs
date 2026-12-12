import test from 'node:test';import assert from 'node:assert/strict';import {catalog,search,progress,metrics} from './model.mjs';import fs from 'node:fs';const sample={planning_id:'a',topic:'Loops',domain:'c',domain_label:'C',trust_status:'TRUSTED',publication_status:'PUBLISHED',canonical_skill_id:'c.loops'};
test('fails closed on drafts and missing IDs',()=>{assert.deepEqual(catalog([{...sample,trust_status:'UNVERIFIED'},{...sample,canonical_skill_id:null}]),[]);assert.equal(catalog([sample]).length,1)});
test('dedup and unknown domains',()=>assert.equal(catalog([sample,sample,{...sample,planning_id:'b',domain:'unknown'}]).length,1));
test('explicit preview allows drafts',()=>assert.equal(catalog([{...sample,trust_status:'UNVERIFIED'}],true).length,1));
test('search by query and subject',()=>{assert.equal(search([sample],'LOOP','c').length,1);assert.equal(search([sample],'loop','java').length,0);assert.equal(search([sample],'loop','group:Programming').length,1)});
test('progress cannot fabricate',()=>{assert.equal(progress(null),null);assert.equal(progress({completed:2,total:1}),null);assert.equal(progress({completed:1,total:3}),33)});
test('metrics absent rather than fake',()=>{assert.deepEqual(metrics(null),{streak:null,badges:[]});assert.deepEqual(metrics({streak:3,badges:['a',5]}),{streak:3,badges:['a']})});
test('604 topics only accessible as editorial',()=>{const rows=JSON.parse(fs.readFileSync(new URL('../../../../../backend/content/catalog.json',import.meta.url)));assert.equal(catalog(rows,true).length,604);assert.equal(catalog(rows).length,0)});
