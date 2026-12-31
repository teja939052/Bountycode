import {test} from 'node:test';
import assert from 'node:assert/strict';
import {SUBJECT_REFERENCE,STUDIO_SUBJECTS,isStudioSubject,SUBJECT_CONFIG} from './subjectReference.ts';
test('three studio references have unique entries, conditions and examples or explanations',()=>{
 for(const s of STUDIO_SUBJECTS){
  assert.ok(isStudioSubject(s));const refs=SUBJECT_REFERENCE[s];assert.ok(refs.length>=12);
  assert.equal(new Set(refs.map(r=>r.category+':'+r.name)).size,refs.length);
  assert.ok(refs.every(r=>r.formula&&r.description&&r.category));
  assert.ok(SUBJECT_CONFIG[s].answer&&SUBJECT_CONFIG[s].explanation);
 }
 assert.equal(isStudioSubject('java'),false);
});
