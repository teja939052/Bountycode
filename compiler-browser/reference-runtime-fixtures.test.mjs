import test from "node:test";
import assert from "node:assert/strict";
import {spawnSync} from "node:child_process";
import {mkdtempSync,writeFileSync,rmSync} from "node:fs";
import {tmpdir} from "node:os";
import {join} from "node:path";
import {scannerReferenceFixtures,triangularReferenceFixtures} from "./reference-runtime-fixtures.mjs";
import {instrumentSource,terminalRuntimeTrace} from "./host/bountyforge/runtime-trace.mjs";
import {PYTHON_TRACE_SETUP,projectPythonTrace} from "./host/bountyforge/python-trace.mjs";
import {PYTHON_AST_SOURCE,projectPythonAst} from "./host/bountyforge/python-ast.mjs";
import {observedLinePath} from "../frontend/src/utils/runtimeEvidence.mjs";

test("real reference browser fixtures retain source contracts and fail closed for unsupported Java line tracing",()=>{
 const fixtures=scannerReferenceFixtures();assert.equal(fixtures.length,3);
 for(const [label,source,stdin,,precompile,trace] of fixtures){
  assert.ok(label.startsWith("reference:java "));assert.ok(stdin);
  assert.equal(precompile,false);assert.equal(trace,true);
  const result=instrumentSource("java",source);
  assert.equal(result.instrumented,false);assert.equal(result.source,source);
 }
});
const javaAvailable=spawnSync("java",["-version"],{encoding:"utf8"}).status===0;
test("native Java verifies exact teaching source output and whitespace transfer; terminal evidence only",{skip:!javaAvailable},()=>{
 const dir=mkdtempSync(join(tmpdir(),"bounty-reference-scanner-"));
 try{
  for(const [label,source,stdin,check] of scannerReferenceFixtures()){
   const file=join(dir,"Main.java");writeFileSync(file,source);
   const run=spawnSync("java",[file],{input:stdin,encoding:"utf8",timeout:15000});
   assert.equal(run.status,0,run.stderr);
   const result={success:true,exit_code:0,stdout:run.stdout,trace:terminalRuntimeTrace({language:"java",stdout:run.stdout,stderr:run.stderr,exitCode:run.status})};
   check(result);
   assert.throws(()=>check({...result,stdout:"incorrect\n"}),undefined,label+" must reject wrong output");
  }
 }finally{rmSync(dir,{recursive:true,force:true});}
});
test("native CPython actual AST and observed count-line state match both reference cases",()=>{
 const wrapper=`
import contextlib, io, json, sys
source=sys.stdin.read()
__bf_ast_source = source
${PYTHON_AST_SOURCE.replace("__bf_parse_ast(__bf_ast_source)\n","parsed_evidence = __bf_parse_ast(__bf_ast_source)\n")}
out=io.StringIO()
${PYTHON_TRACE_SETUP}
try:
    with contextlib.redirect_stdout(out):
        exec(compile(source,'<student>','exec'),{'__name__':'__main__'})
finally:
    sys.settrace(None)
print(json.dumps({'raw':json.dumps(__bf_trace_events,allow_nan=False),'traceTruncated':__bf_trace_truncated,'stdout':out.getvalue(),'exitCode':0,'parsedEvidence':parsed_evidence},allow_nan=False))
`;
 const fixtures=triangularReferenceFixtures();assert.equal(fixtures.length,2);
 for(const [label,source,stdin,check,precompile,trace] of fixtures){
  assert.equal(stdin,"");assert.equal(precompile,false);assert.equal(trace,true);
  const run=spawnSync("python3",["-I","-S","-c",wrapper],{input:source,encoding:"utf8",timeout:5000});
  assert.equal(run.status,0,run.stderr);
  const data=JSON.parse(run.stdout);
  const result={success:true,exit_code:0,stdout:data.stdout,trace:{...projectPythonTrace(data),parsedSyntax:projectPythonAst(data.parsedEvidence,source)}};
  check(result);
  const path=observedLinePath(result.trace.events,result.trace.events.length-1);
  const n=source.startsWith("n = 4")?6:0;
  assert.equal(path.visits.filter(v=>v.line===5).length,n);
  assert.equal(path.edges.filter(e=>e.fromLine===4&&e.toLine===5).reduce((sum,e)=>sum+e.count,0),n);
  assert.throws(()=>check({...result,trace:{...result.trace,events:result.trace.events.filter(e=>e.payload?.phase!=="local-observation")}}),undefined,label+" must reject missing observed locals");
 }
});
