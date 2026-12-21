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
