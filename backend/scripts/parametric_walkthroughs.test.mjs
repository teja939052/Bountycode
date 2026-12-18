import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {createHash} from "node:crypto";
import {buildBatch,FAMILIES} from "./parametric_walkthroughs.mjs";
const batches=[1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31,32,33,34,35,36,37,38,39,40,41,42,43,44,45,46,47,48,49,50,51,52,53,54,55,56,57,58,59,60,61,62,63,64,65,66,67,68,69,70,71,72,73,74,75,76,77,78,79,80,81,82,83,84,85,86,87,88,89,90,91,92,93,94,95,96,97,98,99,100,101,102,103,104,105,106,107,108,109,110,111,112,113,114,115,116,117,118,119,120,121,122,123,124,125,126,127,128,129,130,131,132,133,134,135,136];
const remainingBatches=new Set([1,2,3,5,20,21,22,23,24,25,26,44,46,47,48,55,71,72,73,83,84,85,86,93,94,96,127,128,129,130,131,132,133,134,135,136]);
const coreBatches=new Set([8,14,57,58,59,60,61,62,63,89,90,91,16,64,65,67,95,15,68,69,70,17,74,75,76]);
const placementBatches=new Set([10,19,37,38,39,40,41,42,43,45,12,49,50,51,52,13,53,54,56,121,122,123,124,125,126]);
const newDSABatches=new Set([6,18,30,31,32,33,34,36,80,81,82,98,100,107,108,109,110,111,112,113,114,115,118,119,120]);
const root=new URL("../app/data/intake/cresnel_v1/",import.meta.url);
const file=(kind,n)=>new URL(kind+"/batch_"+String(n).padStart(2,"0")+".json",root);
test("all 2720 walkthrough drafts regenerate from exact committed source batches",()=>{
 const ids=new Set(),families=new Set();let frames=0;
 for(const n of batches){
  const raw=readFileSync(file("parametric",n)),sha=createHash("sha1").update("blob "+raw.length+"\0").update(raw).digest("hex");
  const source=JSON.parse(raw.toString("utf8")),stored=JSON.parse(readFileSync(file("walkthroughs",n),"utf8"));
  const actual=buildBatch(source,sha);
  assert.deepEqual(actual,stored);
  families.add(actual.family);
  for(const [i,item] of actual.items.entries()){
   assert.ok(!ids.has(item.id));ids.add(item.id);
   const w=item.proposed_practice_walkthrough;
   assert.equal(w.review_status,"UNVERIFIED");
   assert.equal(w.answer,source.questions[i].correct_answer);
   assert.ok(w.frames.length>=2&&w.frames.length<=80);
   if(newDSABatches.has(n)){
    assert.ok(w.complexity?.time&&w.complexity?.space&&w.complexity?.assumptions);
    assert.match(w.frames.at(-1).caption,/^Edge case to remember:/);
    assert.equal(w.frames.at(-1).cells.find(c=>c.label==="answer").value,w.answer);
   }
   if(placementBatches.has(n)){
    assert.match(w.frames.at(-1).caption,/^Edge case to remember:/);
    assert.equal(w.frames.at(-1).cells.find(c=>c.label==="answer").value,w.answer);
    if(n>=121)assert.ok(w.complexity?.time&&w.complexity?.space&&w.complexity?.assumptions);
   }
   if(coreBatches.has(n)){
    assert.match(w.frames.at(-1).caption,/^Edge case to remember:/);
    assert.equal(w.frames.at(-1).cells.find(c=>c.label==="answer").value,w.answer);
    if(n===91)assert.match(w.complexity.assumptions,/not an actual SQL execution plan/);
   }
   if(remainingBatches.has(n)){
    assert.match(w.frames.at(-1).caption,/^Edge case to remember:/);
    assert.equal(w.frames.at(-1).cells.find(c=>c.label==="answer").value,w.answer);
   }
   frames+=w.frames.length;
  }
 }
 assert.equal(ids.size,2720);assert.equal(families.size,136);assert.equal(frames,19558);
});


test("220 recent candidates have source-bound deterministic walkthroughs",()=>{
 const ids=new Set(),families=new Set();
 for(let n=176;n<=186;n++){
  const raw=readFileSync(file("parametric",n));
  const source=JSON.parse(raw.toString("utf8"));
  const sha=createHash("sha1").update("blob "+raw.length+"\0").update(raw).digest("hex");
  const out=buildBatch(source,sha);
  assert.equal(out.release_status,"UNVERIFIED_UNPUBLISHED");
  assert.equal(out.source_blob,sha);
  assert.deepEqual(out,buildBatch(source,sha));
  assert.deepEqual(out,JSON.parse(readFileSync(file("walkthroughs",n),"utf8")));
  families.add(out.family);
  for(const [i,item] of out.items.entries()){
   assert.ok(!ids.has(item.id));ids.add(item.id);
   const w=item.proposed_practice_walkthrough;
   assert.equal(w.review_status,"UNVERIFIED");
   assert.equal(w.answer,source.questions[i].correct_answer);
   assert.match(w.frames.at(-1).caption,/^Edge case to remember:/);
   if(n>=180)assert.ok(w.complexity?.time&&w.complexity?.space);
  }
 }
 assert.equal(ids.size,220);assert.equal(families.size,11);assert.equal(FAMILIES.length,186);
});


test("780 gap candidates have source-pinned authored walkthroughs",()=>{
 const ids=new Set(),families=new Set();let frames=0;
 for(let n=137;n<=175;n++){
  const raw=readFileSync(file("parametric",n));
  const source=JSON.parse(raw.toString("utf8"));
  const sha=createHash("sha1").update("blob "+raw.length+"\0").update(raw).digest("hex");
  const out=buildBatch(source,sha);families.add(out.family);
  assert.deepEqual(out,JSON.parse(readFileSync(file("walkthroughs",n),"utf8")));
  assert.equal(out.release_status,"UNVERIFIED_UNPUBLISHED");
  for(const [i,item] of out.items.entries()){
   assert.ok(!ids.has(item.id));ids.add(item.id);
   const w=item.proposed_practice_walkthrough;
   assert.equal(w.review_status,"UNVERIFIED");assert.equal(w.answer,source.questions[i].correct_answer);
   assert.ok(w.complexity?.time&&w.complexity?.space);assert.match(w.frames.at(-1).caption,/^Edge case to remember:/);frames+=w.frames.length;
  }
 }
 assert.equal(ids.size,780);assert.equal(families.size,39);assert.equal(frames,8184);
});
