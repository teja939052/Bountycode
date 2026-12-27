import test from "node:test";
import assert from "node:assert/strict";
import {normalizeBrowserObservation,canCompareObservation,normalizeRuntimePhase,runtimeProfile,runIdentity,diagnoseObservation,MAX_OUTPUT} from "./runtimeEvidence.mjs";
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
 assert.deepEqual(runtimeProfile({language:"cpp",phases:{pchBytes:20000000,pchCacheHit:1}},"cpp"),{language:"cpp",phases:{pchBytes:20000000,pchCacheHit:1}});
 assert.equal(runtimeProfile({language:"cpp",phases:{pchBytes:64*1024*1024+1}},"cpp"),null);
 assert.equal(runtimeProfile({language:"cpp",phases:{compileMs:3600001}},"cpp"),null);
 assert.deepEqual(runtimeProfile({language:"java",phases:{"executionStage_pristine-vm-claimed":12}},"java"),{language:"java",phases:{"executionStage_pristine-vm-claimed":12}});
 assert.equal(runtimeProfile({language:"java",phases:{"invalid key":12}},"java"),null);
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
