import test from "node:test";
import assert from "node:assert/strict";
import {generate} from "./golden_parametric.mjs";
test("ten deterministic unpublished review batches with unique prompts",()=>{
 const all=generate().flatMap(b=>b.questions);
 assert.equal(all.length,200);
 assert.equal(new Set(all.map(q=>q.id)).size,200);
 assert.equal(new Set(all.map(q=>q.question)).size,200);
 assert.equal(new Set(all.map(q=>q.family)).size,10);
 assert.deepEqual(generate(),generate());
 for(const q of all){
  assert.equal(q.options[q.correct_index],q.correct_answer);
  assert.equal(new Set(q.options).size,q.options.length);
  assert.equal(q.assessment_only,false);
  assert.equal(q.review_state,"unverified");
  assert.equal(q.trust_status,"UNVERIFIED");
  assert.equal(q.serving_status,"UNPUBLISHED");
  assert.equal(q.proposed_practice_visuals.review_status,"UNVERIFIED");
  assert.ok(!("practice_visuals" in q));
  assert.ok(!("cognitive_mapping" in q));
 }
});
test("bounded candidate count",()=>{assert.throws(()=>generate(21));assert.throws(()=>generate(0));});

test("language-specific content has exact language binding and integer-copy preview conceals b",()=>{
 const batches=generate();
 const languages=["java","c","cpp","python","java"];
 for(let i=0;i<languages.length;i++)for(const q of batches[i].questions)assert.equal(q.language,languages[i]);
 for(const q of batches[0].questions)assert.equal(q.proposed_practice_visuals.neutral.cells.find(c=>c.label==="b").value,"?");
});

// Recovery regression: checked-in intake must exactly match deterministic generation.
import {readFileSync,readdirSync} from "node:fs";
const intake=new URL("../app/data/intake/cresnel_v1/parametric/",import.meta.url);
test("committed intake is exactly reproducible and remains quarantined",()=>{
 const expected=generate();
 const names=expected.map(b=>"batch_"+String(b.batch).padStart(2,"0")+".json");
 assert.deepEqual(readdirSync(intake).filter(n=>n.endsWith(".json")).sort(),names);
 for(let i=0;i<names.length;i++){
  const actual=JSON.parse(readFileSync(new URL(names[i],intake),"utf8"));
  assert.deepEqual(actual,expected[i]);
  assert.equal(actual.release_status,"UNVERIFIED_UNPUBLISHED");
  for(const q of actual.questions){
   assert.deepEqual(q.companies,[]);
   assert.equal(q.proposed_practice_visuals.review_status,"UNVERIFIED");
   assert.equal(q.candidate_binding.skill_id,q.skill_id);
   assert.equal(q.family,actual.family);
  }
 }
});
