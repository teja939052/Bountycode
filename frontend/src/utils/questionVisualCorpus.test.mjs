// Verify renderer contracts against actual draft content without serving or approving it.
import test from "node:test";
import assert from "node:assert/strict";
import {readdirSync,readFileSync} from "node:fs";
import {validGuidedLab} from "./learningTimeline.mjs";
import {labRuns,reviewedRun} from "./dryRunModel.mjs";
const root=new URL("../../../backend/app/data/intake/cresnel_v1/",import.meta.url);
test("all existing authored question visual models are replayable by the shared renderer",()=>{
 let labs=0,single=0,walkthroughs=0;
 for(const name of readdirSync(new URL("parametric/",root)).filter(n=>/^batch_\d+\.json$/.test(n))){
  const pack=JSON.parse(readFileSync(new URL("parametric/"+name,root)));
  const walks=JSON.parse(readFileSync(new URL("walkthroughs/"+name,root)));
  for(const q of pack.questions){
   if(q.id==="bc-g20-param-java-builder-delete-insert-012")continue;
   const lab=q.proposed_practice_visuals.solution;
   if(lab){
    assert.ok(validGuidedLab(lab),q.id);
    assert.ok(labRuns(lab),q.id);
    labs++;
    if(lab.scenarios.length===1)single++;
   }
  }
  for(const item of walks.items){
   if(item.id==="bc-g20-param-java-builder-delete-insert-012")continue;
   const {version,title,frames,complexity}=item.proposed_practice_walkthrough;
   // Test display shape only: not a HUMAN_REVIEWED or release assertion.
   assert.ok(reviewedRun({version,title,frames,complexity,provenance:"authored_model",execution_verified:false}),item.id);
   walkthroughs++;
  }
 }
 assert.equal(labs,4849);
 assert.equal(single,1129);
 assert.equal(walkthroughs,4969);
});

test("the source-derived private draft bundle is compatible with the visual model contract",async()=>{
 const {gunzipSync}=await import("node:zlib");
 const bundle=JSON.parse(gunzipSync(readFileSync(new URL("question_visual_drafts/rollout_v1.json.gz",root))));
 let items=0,replays=0;
 for(const b of bundle.batches)for(const item of b.items){
  assert.equal(item.review_status,"UNVERIFIED");
  assert.equal(item.publication_authorized,false);
  assert.equal(item.execution_verified,false);
  items++;
  if(item.solution_frames.length>=2){
   const run=reviewedRun({version:"practice-walkthrough-v1",title:"Draft explanation",frames:item.solution_frames,
    complexity:null,provenance:"authored_model",execution_verified:false});
   assert.ok(run,item.id);replays++;
  }
 }
 assert.equal(items,5156);
 assert.equal(replays,4383);
});

test("all sixty bounded pseudocode teaching drafts render synchronized source lines",async()=>{
 const {gunzipSync}=await import("node:zlib");
 const bundle=JSON.parse(gunzipSync(readFileSync(new URL("question_visual_drafts/pseudocode_trace_v1.json.gz",root))));
 assert.equal(bundle.items.length,60);
 for(const item of bundle.items){
  const w=item.proposed_practice_walkthrough;
  assert.equal(w.review_status,"UNVERIFIED");
  const run=reviewedRun({version:w.version,title:w.title,frames:w.frames,source:w.source,complexity:w.complexity,provenance:"authored_model",execution_verified:false});
  assert.ok(run,item.id);
  assert.ok(run.scenarios[0].frames.every(f=>f.sourceLine>=1&&f.sourceLine<=run.source.code.split("\n").length));
 }
});

test("all 493 DSA workbook drafts replay source-synchronized state without granting release authority",async()=>{
 const {gunzipSync}=await import("node:zlib");
 const bundle=JSON.parse(gunzipSync(readFileSync(new URL("question_visual_drafts/dsa_workbook_trace_v1.json.gz",root))));
 assert.equal(bundle.publication_authorized,false);
 assert.equal(bundle.items.length,493);
 assert.equal(bundle.blocked.length,7);
 let count=0;
 for(const item of bundle.items){
  const w=item.proposed_practice_walkthrough;
  assert.equal(w.review_status,"UNVERIFIED");
  assert.equal(item.execution_verified,false);
  const run=reviewedRun({version:w.version,title:w.title,frames:w.frames,source:w.source,complexity:w.complexity,provenance:"authored_model",execution_verified:false});
  assert.ok(run,item.id);
  for(const f of run.scenarios[0].frames){
   assert.ok(f.sourceLine>=1&&f.sourceLine<=run.source.code.split("\n").length);
   count++;
  }
 }
 assert.equal(count,25586);
});

test("all five 2000-item review packets preserve v2 geometry and no publication authority",async()=>{
 const {gunzipSync}=await import("node:zlib");
 const {reviewedVisualRun}=await import("./dryRunModel.mjs");
 const ids=new Set();let candidate=0,existing=0,hints=0,solutionFrames=0;
 for(let i=1;i<=5;i++){
  const b=JSON.parse(gunzipSync(readFileSync(new URL("question_visual_drafts/v2/batch_0"+i+".json.gz",root))));
  assert.equal(b.items.length,2000);
  assert.equal(b.publication_authorized,false);
  for(const row of b.items){
   assert.equal(row.publication_authorized,false);
   assert.equal(row.execution_verified,false);
   assert.ok(!ids.has(row.id));ids.add(row.id);
   if(row.visual_binding==="existing_v1"){existing++;continue}
   const v=row.proposed_practice_visuals;
   assert.equal(v.review_status,"UNVERIFIED");
   assert.ok(reviewedVisualRun(v.neutral),row.id);
   for(const h of v.hints){if(h){assert.ok(reviewedVisualRun(h),row.id);hints+=h.length}}
   assert.ok(reviewedVisualRun(v.solution_sequence),row.id);solutionFrames+=v.solution_sequence.length;
   candidate++;
  }
 }
 assert.equal(ids.size,10000);assert.equal(existing,4844);assert.equal(candidate,5156);
 assert.equal(hints,9529);assert.equal(solutionFrames,14039);
});
