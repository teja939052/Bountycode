import test from "node:test";
import assert from "node:assert/strict";
import {spawnSync} from "node:child_process";
import {mkdtempSync,writeFileSync,rmSync,readFileSync} from "node:fs";
import {tmpdir} from "node:os";
import {join} from "node:path";
import {javaScannerCursor} from "./javaScannerCursor.mjs";

const defaults={token:"3",label:"Ada Rao",layout:"following",mode:"remainder",separator:"lf"};
const run=overrides=>javaScannerCursor({...defaults,...overrides});
test("models the exact source example and the corrected contract",()=>{
 const a=run({}),b=run({mode:"next"});
 assert.equal(a.stdin,"3\nAda Rao\n");
 assert.equal(a.stdout,"[]\n");assert.equal(a.result,"[]");assert.equal(a.modeledReadCalls,2);
 assert.equal(b.stdout,"[Ada Rao]\n");assert.equal(b.modeledReadCalls,3);
 assert.equal(a.frames[1].cells[0].value,"1");
 assert.equal(b.frames[2].cells[0].value,"2");
 assert.equal(b.provenance,"authored-conceptual");
});
test("distinguishes empty label, same-line remainder, missing line and CRLF",()=>{
 assert.equal(run({mode:"next",label:""}).result,"[]");
 assert.equal(run({layout:"same"}).result,"[ Ada Rao]");
 assert.equal(run({layout:"same",mode:"next"}).error,"NoSuchElementException");
 assert.equal(run({layout:"missing"}).error,"NoSuchElementException");
 assert.equal(run({mode:"next",separator:"crlf",label:"  Ada  "}).result,"[  Ada  ]");
 assert.equal(run({mode:"next",separator:"crlf"}).frames[2].cells[0].value,"3");
});
test("handles signed Java int bounds and malformed tokens without pretending to execute",()=>{
 assert.equal(run({token:"-2147483648"}).frames[1].cells[1].value,"-2147483648");
 assert.equal(run({token:"2147483647"}).error,null);
 for(const token of ["2147483648","-2147483649","abc","12x","+"]) {
  const failure=run({token});assert.equal(failure.error,"InputMismatchException");
  assert.equal(failure.stdout,"");assert.equal(failure.modeledReadCalls,1);
 }
 assert.throws(()=>run({token:"3 4"}),/single bounded/);
 assert.throws(()=>run({label:"line\nline"}),/single label/);
 assert.throws(()=>run({mode:"unknown"}),/remainder or next/);
});
const javaAvailable=spawnSync("java",["-version"],{encoding:"utf8"}).status===0;
test("generated bounded examples agree with native Java source execution",{skip:!javaAvailable},()=>{
 const dir=mkdtempSync(join(tmpdir(),"bounty-java-scanner-"));
 try {
  for(const input of [
   {},{mode:"next"},{mode:"next",label:""},{layout:"same"},{layout:"same",mode:"next"},
   {layout:"missing"},{mode:"next",separator:"crlf",label:"  Ada  "},{token:"-2147483648"},
   {token:"2147483648"},{token:"abc"},
  ]){
   const model=run(input),file=join(dir,"Main.java");writeFileSync(file,model.source);
   const oracle=spawnSync("java",[file],{input:model.stdin,encoding:"utf8",timeout:15000});
   assert.equal(oracle.error,undefined);assert.equal(oracle.stdout,model.stdout,oracle.stderr);
   if(model.error){assert.notEqual(oracle.status,0);assert.match(oracle.stderr,new RegExp(model.error));}
   else assert.equal(oracle.status,0,oracle.stderr);
   assert.ok(model.frames.every(frame=>frame.source_line>=1&&frame.source_line<=model.source.split("\n").length));
  }
 }finally{rmSync(dir,{recursive:true,force:true});}
});

test("matches both exact existing source teaching cases without reading assessment keys",()=>{
 const source=JSON.parse(readFileSync(new URL("../../../../../backend/app/data/intake/experience_v1/consolidated/kinetic_java_v2_application.json",import.meta.url),"utf8"));
 const candidates=source.filter(row=>row.lesson_id==="kinetic.java.application.07.v2");
 assert.equal(candidates.length,1);
 const lesson=candidates[0];
 assert.equal(lesson.version,"1.1.0");
 assert.equal(lesson.skill_id,"coding.input_output");
 assert.equal(lesson.worked_example.stdin,run({}).stdin);
 const cases=lesson.worked_example.teaching_cases;
 assert.equal(cases.length,2);
 for(const [index,mode] of ["remainder","next"].entries()){
  const model=run({mode});
  assert.equal(cases[index].code,model.source);
  assert.equal(cases[index].illustrative_output,model.stdout);
 }
});
