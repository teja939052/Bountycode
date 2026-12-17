import test from "node:test";
import assert from "node:assert/strict";
import {contextFacts,answerDoubt,guideFocus,routeWindow,routeMotion} from "./cresnelContext.mjs";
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
