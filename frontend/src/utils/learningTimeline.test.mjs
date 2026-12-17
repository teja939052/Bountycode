import test from "node:test";
import assert from "node:assert/strict";
import {clampCursor,nextCursor,revealHints,changedCells,snapshotDelta,validGuidedLab,diagnosticHints} from "./learningTimeline.mjs";
import {normalizeTrace} from "./tracePresentation.mjs";
test("cursor clamping and reversible navigation",()=>{
 for(let length=0;length<100;length++){
  for(let p=-2;p<=length+2;p++){
   const n=clampCursor(p,length);
   assert.ok(n>=0&&n<=Math.max(0,length-1));
   if(n>0&&n<length-1)assert.equal(nextCursor(nextCursor(n,length,1),length,-1),n);
  }
 }
 assert.equal(clampCursor(NaN,3),0);
 assert.equal(clampCursor(1,0),0);
});
test("hints reveal cumulatively without modifying source",()=>{
 const hints=["first","second","third"];
 assert.deepEqual(revealHints(hints,2),["first","second"]);
 assert.deepEqual(revealHints(hints,0),[]);
 assert.deepEqual(revealHints([null,"","one"],100),["one"]);
 assert.equal(hints.length,3);
});
test("duplicate cell labels match by occurrence",()=>{
 const before=[{label:"key",value:"1"},{label:"key",value:"2"}];
 const after=[{label:"key",value:"1"},{label:"key",value:"3"}];
 assert.deepEqual(changedCells(before,after).map(c=>c.active),[false,true]);
 assert.equal(after[1].active,undefined);
});
test("invalid guided experiments fail closed",()=>{
 const step={prompt:"What next?",explanation:"Explanation",options:["a","b"],correct_index:1,state:[],next_state:[]};
 const lab={version:"guided-trace-v1",title:"T",goal:"G",scenarios:[{label:"A",setup:"S",steps:[step]}]};
 assert.ok(validGuidedLab(lab));
 for(const v of [null,{}, {...lab,scenarios:[]},{...lab,scenarios:[{label:"A",setup:"S",steps:[]}]},{...lab,scenarios:[{label:"A",setup:"S",steps:[{...step,correct_index:2}]}]}])assert.equal(validGuidedLab(v),false);
});
test("static structure and AI output never masquerade as measured results",()=>{
 const base={success:true,steps:[{line:1,variables:{x:1}}],stdout:"fake"};
 const s=normalizeTrace({...base,source:"static_ast",execution_verified:false},1);
 assert.equal(s.kind,"static");assert.equal(s.output,null);assert.deepEqual(s.steps[0].cells,[]);
 const ai=normalizeTrace({...base,source:"ai_trace",execution_verified:false},1);
 assert.equal(ai.kind,"illustrative");assert.equal(ai.output,null);
 assert.equal(normalizeTrace({...base,source:"static_ast",execution_verified:true},1).kind,"unavailable");
 assert.equal(normalizeTrace({...base,source:"ast_trace"},1).kind,"unavailable");
 const recorded=normalizeTrace({...base,source:"runtime_trace",execution_verified:true},1);
 assert.equal(recorded.kind,"recorded");assert.equal(recorded.output,"fake");
});
test("syntax diagnostic bounds, missing output and truncation",()=>{
 const d=normalizeTrace({success:false,error:"Parse error",diagnostic:{kind:"syntax",line:4,message:"missing colon"}},2);
 assert.deepEqual(d.diagnostic,{line:null,message:"missing colon"});
 const r=normalizeTrace({success:true,source:"runtime_trace",execution_verified:true,complete:true,truncated:true,steps:[{line:1}]},1);
 assert.equal(r.output,null);assert.equal(r.truncated,true);assert.match(r.message,/completeness/);
 assert.equal(normalizeTrace({success:true,source:"ai_trace",steps:[null]},1).kind,"unavailable");
});

test("diagnostic suggestions require an explicit reported category",()=>{
 assert.equal(diagnosticHints("unknown").length,0);
 assert.equal(diagnosticHints("analysis").length,0);
 assert.equal(diagnosticHints("syntax").length,2);
 assert.match(diagnosticHints("network")[1],/not evidence of a code defect/);
});


test("snapshot deltas include additions, changes and omissions by occurrence",()=>{
 const before=[{label:"x",value:"1"},{label:"x",value:"2"},{label:"y",value:"3"}];
 const after=[{label:"x",value:"1"},{label:"x",value:"4"},{label:"z",value:"5"}];
 assert.deepEqual(snapshotDelta(before,after),[
  {label:"x",kind:"changed",before:"2",after:"4"},
  {label:"z",kind:"added",before:null,after:"5"},
  {label:"y",kind:"removed",before:"3",after:null}
 ]);
 assert.deepEqual(snapshotDelta(before,before),[]);
 assert.equal(snapshotDelta([],after).length,3);
 assert.equal(snapshotDelta(before,[]).length,3);
 assert.equal(before[1].value,"2");
});

test("lexical structure is bounded and not attached to recorded or AI events",()=>{
 const structure={depth:1,end_line:4,parent_line:1,parent_kind:"If"};
 const base={success:true,source:"static_ast",execution_verified:false,steps:[{line:2,source_structure:structure}]};
 assert.deepEqual(normalizeTrace(base,4).steps[0].structure,{depth:1,endLine:4,parentLine:1,parentKind:"If"});
 for(const invalid of [{...structure,depth:-1},{...structure,end_line:5},{...structure,parent_line:3},{...structure,parent_kind:""},{...structure,depth:0}]){
  assert.equal(normalizeTrace({...base,steps:[{line:2,source_structure:invalid}]},4).steps[0].structure,undefined);
 }
 for(const [source,execution_verified] of [["ai_trace",false],["runtime_trace",true]]){
  assert.equal(normalizeTrace({...base,source,execution_verified},4).steps[0].structure,undefined);
 }
});


test("guided predictions reject ambiguous choices and oversized labels",()=>{
 const step={prompt:"What next?",explanation:"Explanation",options:["a","b"],correct_index:1,state:[],next_state:[]};
 const scenario={label:"A",setup:"S",steps:[step]};
 const lab={version:"guided-trace-v1",title:"T",goal:"G",scenarios:[scenario]};
 assert.ok(validGuidedLab(lab));
 for(const options of [["same  text"," Same text "],["","b"],["a".repeat(181),"b"]]){
  assert.equal(validGuidedLab({...lab,scenarios:[{...scenario,steps:[{...step,options}]}]}),false);
 }
 assert.equal(validGuidedLab({...lab,scenarios:[scenario,scenario]}),false);
 assert.equal(validGuidedLab({...lab,scenarios:[{...scenario,steps:[{...step,state:[{label:"x".repeat(81),value:"1"}]}]}]}),false);
});
