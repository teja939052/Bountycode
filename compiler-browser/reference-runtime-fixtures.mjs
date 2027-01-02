// Operator-only reference browser checks. Only teaching records, not assessment
// answers, are read. Not imported by the browser runtime or learner bundle.
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {javaScannerCursor} from "../frontend/src/components/bc2/content_enrichment_v2/javaScannerCursor.mjs";
import {triangularPairLoops} from "../frontend/src/components/bc2/content_enrichment_v2/triangularPairLoops.mjs";

const sourceLesson=(file,id,version,skill)=>{
 const rows=JSON.parse(readFileSync(new URL("../backend/app/data/intake/experience_v1/consolidated/"+file,import.meta.url),"utf8"));
 const matches=rows.filter(r=>r.lesson_id===id);
 assert.equal(matches.length,1,id);
 const row=matches[0];
 assert.equal(row.version,version);assert.equal(row.skill_id,skill);
 return row.worked_example;
};
const scannerDefaults={token:"3",label:"Ada Rao",layout:"following",mode:"remainder",separator:"lf"};
const scenario=x=>javaScannerCursor({...scannerDefaults,...x});
const pair=p=>p===null?"None":`(${p[0]}, ${p[1]})`;
const traceOutput=(r,stdout)=>{
 assert.equal(r.success,true);assert.equal(r.exit_code,0);assert.equal(r.stdout,stdout);
 assert.equal(r.trace?.evidence,"runtime-trace");assert.equal(r.trace.complete,true);assert.equal(r.trace.truncated,false);
 assert.ok(r.trace.events.every(event=>event.evidence==="runtime-trace"));
 assert.deepEqual(r.trace.events.filter(e=>e.kind==="output").map(e=>[e.line,e.payload?.value]),[[undefined,stdout]]);
 assert.equal(r.trace.events.at(-1).kind,"complete");assert.equal(r.trace.events.at(-1).payload.exit_code,0);
};
const scannerCheck=(model,r)=>{
 traceOutput(r,model.stdout);
 // The actual Scanner source is outside the supported native instrumentation
 // subset. Logical cursor animation remains authored; never invent runtime
 // offsets, source events, or memory states to make the two timelines match.
 assert.deepEqual(r.trace.events.map(e=>e.kind),["output","complete"]);
 assert.ok(r.trace.events.every(e=>e.line===undefined));
 assert.equal(r.trace.parsedSyntax,undefined);
};
export function scannerReferenceFixtures(){
 const lesson=sourceLesson("kinetic_java_v2_application.json","kinetic.java.application.07.v2","1.1.0","coding.input_output");
 const original=scenario({}),repair=scenario({mode:"next"});
 assert.equal(lesson.stdin,original.stdin);
 assert.equal(lesson.teaching_cases.length,2);
 for(const [i,m] of [original,repair].entries()){
  assert.equal(lesson.teaching_cases[i].code,m.source);
  assert.equal(lesson.teaching_cases[i].illustrative_output,m.stdout);
  assert.equal(m.provenance,"authored-conceptual");
 }
 assert.notEqual(original.stdout,repair.stdout);
 const transfer=scenario({mode:"next",separator:"crlf",label:"  Ada  "});
 assert.equal(transfer.source,repair.source);
 assert.equal(transfer.stdout,"[  Ada  ]\n");
 return [
  ["reference:java exact original Scanner remainder",original.source,original.stdin,r=>scannerCheck(original,r),false,true],
  ["reference:java exact repair Scanner following line",repair.source,repair.stdin,r=>scannerCheck(repair,r),false,true],
  ["reference:java transfer repair preserves CRLF whitespace",transfer.source,transfer.stdin,r=>scannerCheck(transfer,r),false,true],
 ];
}
export function triangularReferenceFixtures(){
 const lesson=sourceLesson("kinetic_beginner_v2.json","kinetic.beginner.loops.19.v1","1.0.0","coding.nested_loops");
 assert.equal(lesson.problem,"For i=0..3 inclusive, for j=i+1..3 inclusive, visit (i,j).");
 assert.equal(lesson.explanation,"Inner counts are 3,2,1,0, totaling six.");
 return [4,0].map(n=>{
  const m=triangularPairLoops({n,mode:"distinct"});
  // The recovered teaching record specifies index ranges, not exact code.
  // This is the existing authored equivalent implementation.
  assert.equal(m.provenance,"authored-conceptual");
  const oracle=Array.from({length:n*n},(_,k)=>[Math.floor(k/n),k%n]).filter(([i,j])=>i<j);
  assert.deepEqual(m.pairs,oracle);
  const stdout=`${oracle.length} ${pair(oracle[0]??null)} ${pair(oracle.at(-1)??null)}\n`;
  const check=r=>{
   traceOutput(r,stdout);
   const scope=r.trace.parsedSyntax;
   assert.equal(scope?.evidence,"parsed-ast");assert.equal(scope.parser,"CPython ast");assert.equal(scope.truncated,false);
   const updates=scope.nodes.filter(x=>x.kind==="AugAssign");
   assert.equal(updates.length,1);assert.deepEqual(updates[0].span,{startLine:5,startColumn:9,endLine:5,endColumn:19});
   const observedPairs=[],finalStates=[],locals={};let active=null;
   // The trace records before-line and delta observations, not assignments,
   // physical memory, nor operation counts for unobserved expressions.
   const finish=()=>{
    if(active===5)observedPairs.push([Number(locals.i),Number(locals.j),Number(locals.total)]);
    if(active===8)finalStates.push([Number(locals.n),Number(locals.total)]);
    active=null;
   };
   for(const event of r.trace.events){
    const p=event.payload;
    if(["call-or-resume","line-before","return-or-yield"].includes(p?.phase)){
     finish();active=p.phase==="line-before"?event.line:null;
    }
    if(p?.phase==="local-observation")locals[p.name]=p.value;
    if(p?.phase==="local-removed")delete locals[p.name];
   }
   finish();
   assert.deepEqual(observedPairs,oracle.map(([i,j],k)=>[i,j,k]),"Actual count-line visits and observed pre-update state");
   assert.deepEqual(finalStates,[[n,oracle.length]],"Actual final print-line observed state");
  };
  return [`reference:python ${n===4?"recovered triangular visits":"zero-size transfer"}`,m.source,"",check,false,true];
 });
}
