import test from "node:test";
import assert from "node:assert/strict";
import {generate} from "./golden_parametric.mjs";
test("seventy-six deterministic unpublished review batches with unique prompts",()=>{
 const all=generate().flatMap(b=>b.questions);
 assert.equal(all.length,1520);
 assert.equal(new Set(all.map(q=>q.id)).size,1520);
 assert.equal(new Set(all.map(q=>q.question)).size,1520);
 assert.equal(new Set(all.map(q=>q.family)).size,76);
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


test("new cross-domain families remain distinct formative intake",()=>{
 const fresh=generate().slice(10,20);
 assert.equal(fresh.length,10);
 assert.equal(new Set(fresh.flatMap(b=>b.questions.map(q=>q.skill_id))).size,10);
 for(const q of fresh.flatMap(b=>b.questions)){
  assert.equal(q.assessment_only,false);
  assert.deepEqual(q.companies,[]);
  assert.ok(!("cognitive_mapping" in q));
 }
});


test("programming and computational-thinking extensions remain formative",()=>{
 const fresh=generate().slice(20,26);
 assert.equal(fresh.length,6);
 assert.equal(new Set(fresh.flatMap(b=>b.questions.map(q=>q.skill_id))).size,6);
 for(const q of fresh.flatMap(b=>b.questions)){
  assert.equal(q.assessment_only,false);
  assert.equal(q.serving_status,"UNPUBLISHED");
  assert.deepEqual(q.companies,[]);
 }
});


test("DSA extensions retain distinct formative families",()=>{
 const fresh=generate().slice(26,36);
 assert.equal(fresh.length,10);
 for(const q of fresh.flatMap(b=>b.questions)){
  assert.equal(q.assessment_only,false);
  assert.equal(q.serving_status,"UNPUBLISHED");
  assert.deepEqual(q.companies,[]);
 }
});


test("aptitude, reasoning and verbal extensions retain distinct formative families",()=>{
 const fresh=generate().slice(36,56);
 assert.equal(fresh.length,20);
 assert.equal(fresh.flatMap(b=>b.questions).length,400);
 for(const q of fresh.flatMap(b=>b.questions)){
  assert.equal(q.assessment_only,false);
  assert.equal(q.serving_status,"UNPUBLISHED");
  assert.deepEqual(q.companies,[]);
 }
});


test("core CS extensions remain formative and quarantined",()=>{
 const fresh=generate().slice(56);
 assert.equal(fresh.length,20);
 assert.equal(fresh.flatMap(b=>b.questions).length,400);
 for(const q of fresh.flatMap(b=>b.questions)){
  assert.equal(q.assessment_only,false);
  assert.equal(q.serving_status,"UNPUBLISHED");
  assert.deepEqual(q.companies,[]);
 }
});
