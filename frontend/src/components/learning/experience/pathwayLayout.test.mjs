import {test} from 'node:test';
import assert from 'node:assert/strict';
import {pathwayLanes} from './pathwayLayout.ts';
test('every supplied domain appears exactly once, including unknown future domains',()=>{
 const domains=['java','c','coding','dsa','sql','reasoning','verbal','behavioral_interview','new_domain'].map(domain=>({domain}));
 const nodes=pathwayLanes(domains).flatMap(l=>l.nodes.map(n=>n.domain));
 assert.deepEqual([...nodes].sort(),domains.map(n=>n.domain).sort());
});
test('foundation scope does not synthesize placement strands',()=>{
 const lanes=pathwayLanes([{domain:'coding'},{domain:'java'},{domain:'dsa'}]);
 assert.deepEqual(lanes.map(l=>l.id),['code','algorithms']);
});
