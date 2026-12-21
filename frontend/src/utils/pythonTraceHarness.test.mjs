import test from "node:test";
import assert from "node:assert/strict";
import {spawnSync} from "node:child_process";
import {buildPythonTraceProgram,parsePythonTrace} from "./pythonTraceHarness.mjs";
import {normalizeBrowserObservation} from "./runtimeEvidence.mjs";
const nonce="a".repeat(32);
// Only these fixed authored fixtures run locally; never call this from an API or execute user input on a host.
function fixture(code,input=""){
 const p=spawnSync("python3",["-I","-c",buildPythonTraceProgram(code,nonce)],{input,encoding:"utf8",timeout:5000,maxBuffer:100000});
 assert.equal(p.status,0,p.stderr);
 const result=normalizeBrowserObservation({success:true,stdout:p.stdout,stderr:p.stderr,exit_code:0,execution_time:0});
 return {result,trace:parsePythonTrace(result,nonce,code.split("\n").length)};
}
test("observes actual loop and function events with stdin and source lines",()=>{
 const code="def add(n):\n    s=0\n    for i in range(n):\n        s+=i\n    return s\nprint(add(int(input())))";
 const {trace}=fixture(code,"4\n");
 assert.equal(trace.source,"browser_instrumented");assert.equal(trace.execution_verified,false);assert.equal(trace.stdout,"6\n");
 assert.ok(trace.steps.filter(s=>s.line===4).length===4);assert.ok(trace.steps.some(s=>s.variables.s==="6"));
});
test("records errors without implying successful guest execution",()=>{
 const {trace}=fixture("x=1\nprint(x)\nraise ValueError('fixture')");
 assert.equal(trace.guest_error,"ValueError");assert.equal(trace.stdout,"1\n");assert.ok(trace.steps.some(s=>s.action==="Exception event"));
});
test("caps events and stdout and rejects envelope mismatch",()=>{
 const {result,trace}=fixture("for i in range(100):\n    print('x'*40)");
 assert.equal(trace.truncated,true);assert.equal(trace.steps.length,80);assert.ok(trace.stdout.length<=3000);
 assert.equal(parsePythonTrace(result,"b".repeat(32),2).success,false);
 assert.equal(parsePythonTrace({...result,verified:true},nonce,2).success,false);
 assert.equal(parsePythonTrace({...result,output_truncated:true},nonce,2).success,false);
});
test("does not call user repr for captured objects",()=>{
 const {trace}=fixture("class X:\n    def __repr__(self):\n        raise RuntimeError('should not run')\nx=X()\nprint(1)");
 assert.equal(trace.guest_error,null);assert.equal(trace.stdout,"1\n");assert.ok(trace.steps.some(s=>s.variables.x==="<object>"));
});

test("recursive activations and caught exceptions carry bounded distinct frame identities",()=>{
 const code="def f(n):\n    if n == 0:\n        raise ValueError('caught')\n    try:\n        return f(n-1)\n    except ValueError:\n        return 9\nprint(f(3))";
 const {trace}=fixture(code);
 assert.equal(trace.guest_error,null);assert.equal(trace.stdout,"9\n");
 const failed=trace.steps.find(s=>s.observed_exception==="ValueError");
 assert.ok(failed);assert.ok(failed.observed_stack.length>=4);
 assert.equal(new Set(failed.observed_stack.map(f=>f.id)).size,failed.observed_stack.length);
 assert.equal(failed.observed_stack.at(-1).id,failed.observed_frame);
});
