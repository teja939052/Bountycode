import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {createHash} from "node:crypto";
import {buildBatch,FAMILIES} from "./parametric_walkthroughs.mjs";
const batches=[4,6,7,8,9,10,11,12,13,14,15,16,17,18,19,27,28,29,30,31,32,33,34,35,36,37,38,39,40,41,42,43,45,49,50,51,52,53,54,56,57,58,59,60,61,62,63,64,65,66,67,68,69,70,74,75,76,77,78,79,80,81,82,87,88,89,90,91,92,95,97,98,99,100,101,102,103,104,105,106,107,108,109,110,111,112,113,114,115,116,117,118,119,120,121,122,123,124,125,126];
const coreBatches=new Set([8,14,57,58,59,60,61,62,63,89,90,91,16,64,65,67,95,15,68,69,70,17,74,75,76]);
const placementBatches=new Set([10,19,37,38,39,40,41,42,43,45,12,49,50,51,52,13,53,54,56,121,122,123,124,125,126]);
const newDSABatches=new Set([6,18,30,31,32,33,34,36,80,81,82,98,100,107,108,109,110,111,112,113,114,115,118,119,120]);
const root=new URL("../app/data/intake/cresnel_v1/",import.meta.url);
const file=(kind,n)=>new URL(kind+"/batch_"+String(n).padStart(2,"0")+".json",root);
test("all 2000 walkthrough drafts regenerate from exact committed source batches",()=>{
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
   frames+=w.frames.length;
  }
 }
 assert.equal(ids.size,2000);assert.equal(families.size,FAMILIES.length);assert.equal(frames,15668);
});
