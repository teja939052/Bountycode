import test from "node:test";
import assert from "node:assert/strict";
import {contextFacts,answerDoubt,guideFocus,routeWindow,routeMotion,practiceContextFacts} from "./cresnelContext.mjs";
test("private answer fields and unrevealed hints never enter contextual facts",()=>{
 const facts=contextFacts({content:"A loop checks its condition.",example:"for x in values",correct_index:2,expected_output:"secret",explanation:"secret",hints:["secret"]});
 assert.deepEqual(facts.map(f=>f.id),["concept","example"]);
 assert.equal(JSON.stringify(facts).includes("secret"),false);
 assert.equal(answerDoubt(facts,"loop condition").status,"authored_reference");
 assert.equal(answerDoubt(facts,"astronomy telescope").status,"unavailable");
 assert.equal(answerDoubt(facts,"what is it").status,"unavailable");
 assert.equal(answerDoubt(facts,"", "feedback").status,"unavailable");
});
test("current displayed feedback is the only feedback fact",()=>{
 assert.equal(answerDoubt(contextFacts({},"Try the boundary again."),"","feedback").message,"Try the boundary again.");
});
test("personalization is cautious and does not establish mastery",()=>{
 assert.equal(guideFocus(null).mode,"foundation");
 assert.equal(guideFocus({status:"preview_only"}).mode,"preview");
 assert.equal(guideFocus({mastery:{level:"level_5",recorded_attempts:1}}).mode,"foundation");
 assert.equal(guideFocus({mastery:{level:"level_3",recorded_attempts:8},open_repair_count:1}).mode,"repair");
 assert.equal(guideFocus({mastery:{level:"level_3",recorded_attempts:8}}).mode,"apply");
 assert.equal(guideFocus(null,false).mode,"review");
});
test("navigation reports only neighboring stages across all lesson lengths",()=>{
 for(let count=1;count<=200;count++){
  const titles=Array.from({length:count},(_,i)=>"Step "+i);
  for(let i=0;i<count;i++){
   const route=routeWindow(titles,i);
   assert.equal(route.current,titles[i]);assert.equal(route.previous,titles[i-1]??null);assert.equal(route.next,titles[i+1]??null);
   assert.ok(route.progress>=0&&route.progress<=100);
  }
  assert.equal(routeWindow(titles,count),null);
 }
});

test("only adjacent route changes animate in the correct direction",()=>{
 for(let total=1;total<=50;total++)for(let from=0;from<total;from++)for(let to=0;to<total;to++){
  const motion=routeMotion(from,to,total);assert.equal(motion.animate,Math.abs(to-from)===1);
  assert.equal(motion.direction,to-from===1?"forward":to-from===-1?"backward":"still");
 }
 assert.equal(routeMotion(-1,0,5).animate,false);
});
test("revealed hints are queryable without exposing remaining hints",()=>{
 const facts=contextFacts({content:"The loop moves forward.",hints:["hidden sentinel"]},undefined,["Check the last valid index."]);
 assert.equal(answerDoubt(facts,"","hint").message,"Check the last valid index.");
 assert.equal(answerDoubt(facts,"hidden sentinel").status,"unavailable");
 assert.equal(JSON.stringify(facts).includes("hidden sentinel"),false);
});

test("practice guide exposes only confirmed formative facts",()=>{
 const view={mode:"formative",question:{prompt:"Count loop iterations",context:"Read the bound",correct_answer:"PRIVATE"},hints:["Check termination"],hidden_hints:["PRIVATE"],review:{correct:{text:"PRIVATE"},option_feedback:"PRIVATE"},result:null};
 const before=practiceContextFacts(view);
 assert.equal(JSON.stringify(before).includes("PRIVATE"),false);
 assert.equal(answerDoubt(before,"","hint").message,"Check termination");
 assert.equal(answerDoubt(before,"","concept").message,"Count loop iterations");
 const rejected=practiceContextFacts({...view,result:{status:"rejected",feedback:"PRIVATE"}});
 assert.equal(JSON.stringify(rejected).includes("PRIVATE"),false);
 const done=practiceContextFacts({...view,result:{status:"accepted",feedback:"Compare the final bound."},review:{correct:{text:"Three"},option_feedback:"The last condition fails."}});
 assert.equal(answerDoubt(done,"","feedback").message,"Compare the final bound.");
 assert.equal(answerDoubt(done,"","example").message,"Three");
 assert.ok(done.some(f=>f.text==="The last condition fails."));
 assert.ok(!done.some(f=>f.text==="Read the bound"));
 assert.deepEqual(practiceContextFacts({...view,mode:"assessment"}),[]);
 assert.deepEqual(practiceContextFacts({prompt:"Public preview"}),[]);
});

test("formative practice prompt is available to deterministic reference lookup",()=>{
 const facts=contextFacts({prompt:"Count the visited indices",correct_index:1,explanation:"PRIVATE",hints:["PRIVATE"]});
 assert.equal(answerDoubt(facts,"","concept").message,"Count the visited indices");
 assert.equal(JSON.stringify(facts).includes("PRIVATE"),false);
});

test("Cresnel sees only unlocked visual context, never later hints or premature solution pages",()=>{
 const frame=(caption,value)=>({caption,cells:[{label:"State",value}]});
 const q={mode:"formative",question:{prompt:"Reason about the sequence"},hints:["First hint"],result:null,
  visuals:{neutral_sequence:[frame("Given","1")],hint_sequences:[[frame("Revealed","2")],[frame("LOCKED","SECRET")]],solution_sequence:[frame("AFTER ANSWER","RESULT")]}};
 const before=JSON.stringify(practiceContextFacts(q));
 assert.ok(before.includes("Given")&&before.includes("Revealed"));
 assert.ok(!before.includes("SECRET")&&!before.includes("RESULT"));
 const after=JSON.stringify(practiceContextFacts({...q,result:{status:"accepted"}}));
 assert.ok(after.includes("RESULT")&&!after.includes("SECRET"));
 assert.ok(!JSON.stringify(practiceContextFacts({...q,result:{status:"rejected"}})).includes("RESULT"));
});
