import test from "node:test";
import assert from "node:assert/strict";
import {normalizeBrowserObservation,canCompareObservation,normalizeRuntimePhase,runtimeProfile,runIdentity,diagnoseObservation,MAX_OUTPUT,normalizeRuntimeTrace,MAX_RUNTIME_EVENTS,traceForActiveDraft,observedLinePath,capturePracticeRun,compareCapturedRuns} from "./runtimeEvidence.mjs";
import {normalizeTrace} from "./tracePresentation.mjs";
const sample={success:true,stdout:"42",stderr:"",exit_code:0,execution_time:.1};
test("bounds output and strips untrusted verdicts",()=>{
 const result=normalizeBrowserObservation({...sample,verified:true,xp:200});
 assert.equal(result.verified,false);assert.equal("xp" in result,false);assert.ok(canCompareObservation(result));
 const long=normalizeBrowserObservation({...sample,stdout:"x".repeat(MAX_OUTPUT+1)});
 assert.equal(long.stdout.length,MAX_OUTPUT);assert.equal(long.output_truncated,true);assert.equal(canCompareObservation(long),false);
 assert.equal(canCompareObservation(normalizeBrowserObservation({...sample,output_truncated:true})),false);
 assert.throws(()=>normalizeBrowserObservation({...sample,execution_time:NaN}));
});
test("sanitizes phase/profile and exact run identity",()=>{
 assert.equal(normalizeRuntimePhase("running"),"executing");assert.equal(normalizeRuntimePhase("fake"),null);
 assert.deepEqual(runtimeProfile({language:"c",phases:{compileMs:9}},"c"),{language:"c",phases:{compileMs:9}});
 for(const message of [{language:"java",phases:{}},{language:"c",phases:{ms:-1}},{language:"c",phases:{ms:Infinity}},{language:"c",phases:[]}])assert.equal(runtimeProfile(message,"c"),null);
 assert.notEqual(runIdentity("c","x",""),runIdentity("c","x"," "));
 assert.notEqual(runIdentity("c","x","",[{expected:"1"}]),runIdentity("c","x","",[{expected:"2"}]));
});
test("does not confuse a header or arbitrary error text with the student source",()=>{
 const fail={...sample,success:false,exit_code:1,compile_error:"lib.h:2:1: error\nmain.c:3:1: error"};
 assert.equal(diagnoseObservation(fail,"c","a\nb\nc").line,3);
 assert.equal(diagnoseObservation({...fail,compile_error:"lib.h:2:1: error"},"c","a\nb\nc").line,null);
 assert.equal(diagnoseObservation({...fail,compile_error:"main.c:99:1: error"},"c","a\nb\nc").line,null);
 assert.equal(diagnoseObservation({...fail,exit_code:124},"c","a").kind,"timeout");
});
test("observed trace never becomes recorded grading evidence or static variables",()=>{
 const raw={success:true,source:"browser_instrumented",execution_verified:false,steps:[{line:1,variables:{x:"2"}}],stdout:"2",guest_error:"ValueError"};
 const r=normalizeTrace(raw,1);assert.equal(r.kind,"observed");assert.equal(r.output,"2");assert.equal(r.guestError,"ValueError");
 assert.equal(normalizeTrace({...raw,execution_verified:true},1).kind,"unavailable");
 const lexical=normalizeTrace({...raw,source:"static_lexical"},1);
 assert.equal(lexical.kind,"static");assert.equal(lexical.output,null);assert.deepEqual(lexical.steps[0].cells,[]);
});

test("diagnostic report keeps Java guest stack and Python actual exception without inventing locations",()=>{
 const java=diagnoseObservation({...sample,success:false,exit_code:1,stderr:'Exception in thread "main" java.lang.NullPointerException\n at Main.f(Main.java:2)\n at Main.main(Main.java:4)'},"java","a\nb\nc\nd");
 assert.equal(java.reportedType,"java.lang.NullPointerException");
 assert.deepEqual(java.locations,[{line:2,column:null},{line:4,column:null}]);
 assert.match(java.hint,/reference/);
 const py=diagnoseObservation({...sample,success:false,exit_code:1,stderr:'Traceback (most recent call last):\n File "main.py", line 3, in <module>\nZeroDivisionError: division by zero'},"python","a\nb\nc");
 assert.equal(py.line,3);assert.match(py.hint,/divisor/);
});

const observedEvent=(id="e1",line=1)=>({id,kind:"operation",line,label:"Executed operation",evidence:"runtime-trace",payload:{value:2}});
const traceEnvelope=(events,overrides={})=>({...sample,trace:{version:"bountyforge-runtime-v1",evidence:"runtime-trace",complete:true,truncated:false,executionMs:2,events,...overrides}});
test("runtime projection preserves order and exact valid source coordinates",()=>{
 const events=[observedEvent("a",1),observedEvent("b",2),{id:"done",kind:"complete",label:"Done",evidence:"runtime-trace"}];
 const original=traceEnvelope(events);
 const result=normalizeRuntimeTrace(original,"x=1\r\nprint(x)");
 assert.deepEqual(result.events,events);
 assert.equal(result.complete,true);
 assert.equal(result.truncated,false);
 assert.equal(original.trace.events.length,3);
});
test("runtime projection rejects invalid, mixed, duplicate and out-of-source events",()=>{
 for(const events of [
   [],[observedEvent("x",0)],[observedEvent("x",3)],[observedEvent("x",1.5)],
   [observedEvent("x",Infinity)],[observedEvent("")],[observedEvent("x".repeat(121))],
   [observedEvent(),observedEvent()],
   [observedEvent(),{...observedEvent("two"),evidence:"static-analysis"}],
   [{...observedEvent(),kind:"unsupported"}],[null]
 ]) assert.equal(normalizeRuntimeTrace(traceEnvelope(events),"a\nb"),undefined);
 assert.equal(normalizeRuntimeTrace(traceEnvelope([observedEvent()],{executionMs:-1}),"a"),undefined);
});
test("runtime projection makes clipping visible and never claims the clipped prefix is complete",()=>{
 const events=Array.from({length:MAX_RUNTIME_EVENTS+1},(_,index)=>observedEvent("event-"+index));
 const bounded=normalizeRuntimeTrace(traceEnvelope(events),"a");
 assert.equal(bounded.events.length,MAX_RUNTIME_EVENTS);
 assert.equal(bounded.events.at(-1).id,"event-"+(MAX_RUNTIME_EVENTS-1));
 assert.equal(bounded.complete,false);
 assert.equal(bounded.truncated,true);
 const producerLimited=normalizeRuntimeTrace(traceEnvelope([observedEvent()],{truncated:true}),"a");
 assert.equal(producerLimited.complete,false);
 assert.equal(producerLimited.truncated,true);
 const partial=normalizeRuntimeTrace(traceEnvelope([observedEvent()],{complete:false}),"a");
 assert.equal(partial.complete,false);
 assert.equal(partial.truncated,false);
});
test("runtime projection retains safe payload values and marks any discarded data incomplete",()=>{
 const event={...observedEvent(),label:"x".repeat(181),payload:JSON.parse('{"value":2,"nested":{"private":"drop"},"__proto__":{"polluted":true},"huge":"'+ "x".repeat(241)+'"}')};
 const result=normalizeRuntimeTrace(traceEnvelope([event]),"a");
 assert.deepEqual(result.events[0].payload,{value:2});
 assert.equal(result.events[0].label.length,180);
 assert.equal(result.complete,false);
 assert.equal(result.truncated,true);
 assert.equal({}.polluted,undefined);
});

test("execution replay attaches only to its exact active draft revision",()=>{
 const result=traceEnvelope([observedEvent("recorded",2)]);
 assert.equal(traceForActiveDraft(result,"a\nb",5,5).events[0].line,2);
 assert.equal(traceForActiveDraft(result,"a\nb",5,6),undefined);
 assert.equal(traceForActiveDraft(result,"a\nb",5,7),undefined);
 assert.equal(traceForActiveDraft(result,"a",5,5),undefined);
 assert.equal(traceForActiveDraft(result,"a\nb",NaN,NaN),undefined);
 assert.equal(traceForActiveDraft(sample,"a\nb",5,5),undefined);
});

test("diagnostics retain actual <student> filename coordinates from Full Python",()=>{
 const code="x=0\n1/x\n";
 const result={success:false,exit_code:1,stderr:'Traceback (most recent call last):\n  File "<student>", line 2, in <module>\nZeroDivisionError: division by zero',stdout:"",execution_time:0.1,output_truncated:false};
 const diagnostic=diagnoseObservation(result,"python",code);
 assert.equal(diagnostic.line,2);
 assert.equal(diagnostic.reportedType,"ZeroDivisionError");
});

test("parsed AST is exact-draft structural evidence, never an observed event",()=>{
 const source='x="🙂"';
 let hash=2166136261;for(let i=0;i<source.length;i++){hash^=source.charCodeAt(i);hash=Math.imul(hash,16777619);}
 const ast={version:"bountyforge-parsed-ast-v1",evidence:"parsed-ast",language:"python",parser:"CPython ast",sourceHash:(hash>>>0).toString(16).padStart(8,"0"),sourceLength:source.length,truncated:false,
  nodes:[{id:0,parent:null,kind:"Module",field:"root"},{id:1,parent:0,kind:"Constant",field:"body[0]",span:{startLine:1,startColumn:3,endLine:1,endColumn:7}}]};
 const value=traceEnvelope([observedEvent("actual",1)],{parsedSyntax:ast});
 assert.deepEqual(normalizeRuntimeTrace(value,source).parsedSyntax,ast);
 assert.equal(normalizeRuntimeTrace(value,source).events.length,1);
 assert.equal(normalizeRuntimeTrace(value,'y="🙂"').parsedSyntax,undefined);
 assert.equal(traceForActiveDraft(value,source,1,2),undefined);
 for(const override of [
  {evidence:"runtime-trace"},{language:"java"},{sourceHash:"00000000"},{sourceLength:0},
  {nodes:[ast.nodes[0],{...ast.nodes[1],parent:1}]},
  {nodes:[ast.nodes[0],{...ast.nodes[1],span:{...ast.nodes[1].span,startColumn:5}}]}, // splits surrogate pair
  {nodes:[ast.nodes[0],{...ast.nodes[1],span:{...ast.nodes[1].span,endColumn:8}}]},
 ]){const result=normalizeRuntimeTrace(traceEnvelope([observedEvent("actual",1)],{parsedSyntax:{...ast,...override}}),source);
  assert.equal(result.parsedSyntax,undefined);assert.equal(result.events.length,1);}
});


test("observed line path is prefix-bounded, isolates activations, and never joins separate resume segments",()=>{
 const callback=(frame,fn,line,phase="line-before")=>({kind:phase==="call-or-resume"?"call":"operation",evidence:"runtime-trace",line,payload:{frame,function:fn,phase}});
 const events=[
  callback("outer","f",1,"call-or-resume"),callback("outer","f",2),
  callback("inner","f",1,"call-or-resume"),callback("inner","f",2),
  callback("inner","f",3),callback("inner","f",3,"return-or-yield"),
  callback("outer","f",3),callback("outer","f",2),callback("outer","f",3),
  callback("outer","f",3,"return-or-yield"),callback("outer","f",3,"call-or-resume"),
  callback("outer","f",4),{...callback("outer","f",5),evidence:"authored-conceptual"},
  callback("outer","f",6,"local-observation")
 ];
 assert.deepEqual(observedLinePath(events,-1),{visits:[],edges:[]});
 const prefix=observedLinePath(events,5);
 assert.deepEqual(prefix.visits.map(v=>[v.frame,v.line,v.fromLine]),[["outer",2,undefined],["inner",2,undefined],["inner",3,2]]);
 assert.equal(prefix.edges.length,1);
 const full=observedLinePath(events,events.length);
 assert.deepEqual(full.visits.map(v=>[v.frame,v.line,v.fromLine]),[
  ["outer",2,undefined],["inner",2,undefined],["inner",3,2],["outer",3,2],["outer",2,3],["outer",3,2],["outer",4,undefined]
 ]);
 assert.deepEqual(full.edges.map(e=>[e.frame,e.fromLine,e.toLine,e.count,e.lastStep]),[
  ["outer",2,3,2,8],["outer",3,2,1,7],["inner",2,3,1,4]
 ]);
 assert.deepEqual(observedLinePath([{kind:"output",line:1,evidence:"runtime-trace",payload:{value:"x"}}],0),{visits:[],edges:[]});
});

test("captured run comparison preserves exact streams, Unicode code points, status, and input boundaries",()=>{
 const capture=(stdout,extra={},code="print(1)",stdin="3\n")=>capturePracticeRun("python",code,stdin,{...sample,source:"browser-practice",verified:false,output_truncated:false,stdout,...extra});
 const reference=capture("🙂\nAda Rao\n");
 const current=capture("🙂\nAda  Rao\n",{},"print(2)");
 assert.deepEqual(compareCapturedRuns(reference,current),{kind:"stream-difference",stream:"stdout",line:2,column:5,offset:6,reference:"R",current:" "});
 assert.deepEqual(compareCapturedRuns(capture("🙂x"),capture("🙂y")),{kind:"stream-difference",stream:"stdout",line:1,column:2,offset:1,reference:"x",current:"y"});
 assert.deepEqual(compareCapturedRuns(capture("x"),capture("x\n")),{kind:"stream-difference",stream:"stdout",line:1,column:2,offset:1,reference:null,current:"\n"});
 assert.equal(compareCapturedRuns(capture("x"),capture("x",{},"print(9)","4\n")).kind,"different-input");
 assert.equal(compareCapturedRuns(capture("x"),capture("x",{stderr:"error",success:false,exit_code:1})).stream,"stderr");
 assert.equal(compareCapturedRuns(capture(""),capture("",{compile_error:"SyntaxError",success:false,exit_code:1})).stream,"compiler diagnostic");
 assert.deepEqual(compareCapturedRuns(capture("x"),capture("x",{exit_code:1,success:false})),{kind:"status-difference",reference:"success (exit 0)",current:"failure (exit 1)"});
 assert.equal(compareCapturedRuns(reference,capture("🙂\nAda Rao\n",{},"print(9)")).kind,"match");
 for(const bad of [{exit_code:124},{output_truncated:true},{verified:true},{engine:"quick"},{engine:"server"},{source:"server"}])assert.equal(capture("",bad),null);
 assert.equal(compareCapturedRuns(reference,null).kind,"unavailable");
});
