import test from "node:test";
import assert from "node:assert/strict";
import {reviewedRun,labRuns,dryRunTable} from "./dryRunModel.mjs";
const frame=(caption,cells)=>({caption,layout:"relation",cells});
const cells=(value)=>[{label:"x",value}];
const raw={version:"practice-walkthrough-v1",title:"Increment",provenance:"authored_model",execution_verified:false,frames:[frame("Start",cells("1")),frame("End",cells("2"))],complexity:null};
test("walkthroughs remain immutable and explicitly non-executing",()=>{
 const run=reviewedRun(raw);assert.ok(run);
 run.scenarios[0].frames[0].cells[0].value="mutated";
 assert.equal(raw.frames[0].cells[0].value,"1");
 assert.equal(reviewedRun({...raw,execution_verified:true}),null);
 assert.equal(reviewedRun({...raw,provenance:"runtime"}),null);
 assert.equal(reviewedRun({...raw,frames:[]}),null);
});
test("table aligns changing labels, preserves zero, and distinguishes missing cells",()=>{
 const frames=[frame("Start",[{label:"x",value:"0"}]),frame("End",[{label:"y",value:"2"}])];
 const table=dryRunTable(frames);
 assert.deepEqual(table.columns,["x","y"]);
 assert.deepEqual(table.rows.map(r=>r.values),[["0",null],[null,"2"]]);
 assert.equal(table.rows[1].caption,"End");
});
test("guided labs become replayable only with contiguous authored states",()=>{
 const step={state:cells("1"),next_state:cells("2"),explanation:"Add one"};
 const next={state:cells("2"),next_state:cells("3"),explanation:"Add again"};
 const lab={version:"guided-trace-v1",title:"Trace",scenarios:[{label:"One",setup:"Read inputs",steps:[step,next]}]};
 assert.equal(labRuns(lab).scenarios[0].frames.length,3);
 assert.equal(labRuns({...lab,scenarios:[{...lab.scenarios[0],steps:[step,{...next,state:cells("9")}]}]}),null);
});
test("invalid nested fields, duplicate labels and unsupported complexity are rejected",()=>{
 const bad=frame("Start",[{label:"x",value:"1",correct_index:0}]);
 assert.equal(reviewedRun({...raw,frames:[bad,raw.frames[1]]}),null);
 assert.equal(reviewedRun({...raw,frames:[frame("Start",[...cells("1"),...cells("2")]),raw.frames[1]]}),null);
 assert.equal(reviewedRun({...raw,complexity:{time:"O(n)",space:"O(1)",assumptions:"known",grade:true}}),null);
});

test("reviewed source synchronized to valid line positions only",()=>{
 const code={language:"python",code:"x=1\nx+=1"};
 const linked={...raw,source:code,frames:raw.frames.map((f,i)=>({...f,source_line:i+1}))};
 assert.equal(reviewedRun(linked).source.code,code.code);
 assert.equal(reviewedRun(linked).scenarios[0].frames[1].sourceLine,2);
 assert.equal(reviewedRun({...linked,source:{...code,hidden_tests:[]}}),null);
 assert.equal(reviewedRun({...linked,source:{...code,code:"x=1"}}),null);
});
