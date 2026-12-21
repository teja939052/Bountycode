import test from "node:test";
import assert from "node:assert/strict";
import {audit,choiceStatus,TARGETS,records} from "./founder_question_inventory.mjs";
import {propose,proposedSkill,PINNED_SOURCE_IDENTITIES} from "./founder_skill_proposals.mjs";

const row=(id,question,extra={})=>({id,question,options:["yes","no"],correct_index:0,correct_answer:"yes",explanation:"Reason",difficulty:"easy",...extra});
test("target totals and nested source envelopes",()=>{
 assert.equal(Object.values(TARGETS).reduce((a,b)=>a+b,0),10000);
 assert.deepEqual(records({sections:{a:{questions:[1]},b:[2]}}),[1,2]);
 assert.throws(()=>records({questions:null}));
});
test("duplicate identities and exact prompts are excluded from structural counts across banks",()=>{
 const a=audit([{path:"a",domain:"c",payload:[row("same","first"),row("a2","same prompt"),row("a3","unique")]},{path:"b",domain:"cpp",payload:[row("same","different"),row("b2","same prompt")]}]);
 assert.equal(a.totals.raw,5);
 assert.equal(a.totals.duplicate_id_records,2);
 assert.equal(a.totals.exact_prompt_repeat_records,2);
 assert.equal(a.totals.unique_structural_candidates,1);
 assert.equal(a.release_count,null);
});
test("answer keys must be explicit and agree",()=>{
 assert.equal(choiceStatus(row("a","x")),"consistent_key");
 assert.equal(choiceStatus(row("a","x",{correct_answer:"no"})),"conflicting_key");
 assert.equal(choiceStatus(row("a","x",{correct_index:true})),"invalid_key");
 assert.equal(choiceStatus({options:["B","A"],answer:"A"}),"invalid_key");
 assert.equal(choiceStatus({options:{A:"F",B:"E",C:"D",D:"G"},answer_key:"C",answer:"D"}),"consistent_key");
 assert.equal(choiceStatus({options:{A:"F",B:"E",C:"D",D:"G"},answer_key:"D",answer:"D"}),"invalid_key");
 assert.equal(choiceStatus({options:{A:"one",B:"two"},answer_key:"B",answer:"two"}),"consistent_key");
 for(const question_type of ["short_answer","output_prediction","code_repair","debugging"])assert.equal(choiceStatus({options:[],question_type}),"not_choice");
 assert.equal(choiceStatus({options:[],question_type:"single_choice"}),"invalid_options");
});
test("four-language source presence is counted once, not as four problems",()=>{
 const a=audit([{path:"workbook",domain:"dsa",payload:[{id:"q",question:"Return",question_type:"coding_problem_specification",reference_implementations:Object.fromEntries(["c","cpp","python","java"].map(l=>[l,{source:"example"}])),workbook_function_contract:"contract",workbook_function_tests:[{}]}]}]);
 assert.equal(a.totals.raw,1);
 assert.equal(a.totals.four_language_reference_present,1);
 assert.equal(a.totals.contract_and_tests_present,1);
 assert.equal(a.totals.unique_structural_candidates,0);
});
test("source errors and unmapped domains cannot imply release coverage",()=>{
 const a=audit([{path:"missing",domain:"c",error:"not found"},{path:"mixed",domain:"mixed_aptitude",payload:[row("q","unique",{section:"unknown"})]}]);
 assert.equal(a.failed_sources,1);
 assert.equal(a.domains.unallocated.raw,1);
 assert.equal(a.release_gap,null);
});
test("proposals are pinned and unresolved topics or keys are not guessed",()=>{
 const [path,sha]=Object.entries(PINNED_SOURCE_IDENTITIES)[0];
 const inputs=[{path,sha,domain:"mixed_aptitude",rows:[row("q1","first",{section:"quantitative_aptitude",topic:"Number system"}),row("q2","second",{section:"quantitative_aptitude",topic:"Interest"}),row("q3","third",{section:"logical_reasoning",topic:"Number series",correct_index:1})]}];
 const a=propose(inputs,s=>s==="aptitude.number_systems",choiceStatus);
 assert.equal(a.proposals.length,1);
 assert.equal(a.proposals[0].publication_authorized,false);
 assert.deepEqual(a.unresolved.map(q=>q.reason),["topic_requires_item_review","answer_key_review"]);
 assert.throws(()=>propose([{...inputs[0],sha:"stale"}],()=>true,choiceStatus));
 assert.equal(proposedSkill({topic:"Interest",section:"quant"},null),null);
});

test("operator queue binds source position, flags duplicate and visual gaps without answer material",()=>{
 const a=audit([{path:"fixture.json",sha:"fixture-blob",domain:"c",payload:[row("a","same"),row("b","same",{proposed_practice_visuals:{}})]}],{includeReviewQueue:true});
 assert.equal(a.review_queue.length,2);
 assert.deepEqual(a.review_queue[0].source_blob,"fixture-blob");
 assert.equal(a.review_queue[1].source_index,1);
 assert.ok(a.review_queue[0].actions.includes("question_visual_authoring"));
 assert.ok(a.review_queue[1].actions.includes("question_visual_review"));
 assert.ok(a.review_queue.every(x=>x.actions.includes("duplicate_prompt_review")));
 assert.ok(!JSON.stringify(a.review_queue).includes("correct_index"));
 assert.equal(a.release_count,null);
});
