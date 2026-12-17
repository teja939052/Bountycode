import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {createHash} from "node:crypto";
import {buildBatch,FAMILIES} from "./parametric_walkthroughs.mjs";
const batches=[4,7,9,11,27,28,29,35,66,77,78,79,87,88,92,97,99,101,102,103,104,105,106,116,117];
const root=new URL("../app/data/intake/cresnel_v1/",import.meta.url);
const file=(kind,n)=>new URL(kind+"/batch_"+String(n).padStart(2,"0")+".json",root);
test("all 500 walkthrough drafts regenerate from exact committed source batches",()=>{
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
   frames+=w.frames.length;
  }
 }
 assert.equal(ids.size,500);assert.equal(families.size,FAMILIES.length);assert.equal(frames,4270);
});
