import test from "node:test";
import assert from "node:assert/strict";
import {spawnSync} from "node:child_process";
import {mkdtempSync,writeFileSync,rmSync} from "node:fs";
import {tmpdir} from "node:os";
import {join} from "node:path";
import { instrumentedRuntimeTrace, instrumentSource, terminalRuntimeTrace } from "./runtime-trace.mjs";

test("terminal trace preserves actual output and completion without inventing source state", () => {
  const trace = terminalRuntimeTrace({ language: "cpp", stdout: "42\n", stderr: "", exitCode: 0, executionMs: 12.5 });
  assert.equal(trace.evidence, "runtime-trace");
  assert.equal(trace.complete, true);
  assert.deepEqual(trace.events.map((event) => event.kind), ["output", "complete"]);
  assert.equal(trace.events[0].payload.value, "42\n");
  assert.equal("line" in trace.events[0], false);
  assert.equal("variables" in trace.events[0], false);
});

test("terminal trace labels an observed non-zero runtime exit", () => {
  const trace = terminalRuntimeTrace({ language: "java", stdout: "", stderr: "boom", exitCode: 1, executionMs: 8 });
  assert.deepEqual(trace.events.map((event) => event.kind), ["diagnostic", "complete"]);
  assert.match(trace.events[0].label, /status 1/);
  assert.equal(trace.events[0].payload.message, "boom");
});

test("terminal trace remains bounded and reports truncation", () => {
  const trace = terminalRuntimeTrace({ language: "c", stdout: "x".repeat(1000), exitCode: 0, executionMs: 2, truncated: true });
  assert.equal(trace.events.length, 2);
  assert.equal(trace.truncated, true);
  assert.equal(trace.complete, false);
  assert.ok(trace.events[0].payload.value.length <= 240);
});

test("native source instrumentation reports only observed primitive writes", () => {
  const source = instrumentSource("c", "int main() {\n  int total = 2;\n  total += 3;\n  return 0;\n}\n");
  assert.equal(source.instrumented, true);
  assert.deepEqual(source.supported, [1, 2, 3, 4]);
  const observed = instrumentedRuntimeTrace({
    instrumented:true,language: "c",
    stdout: "",
    stderr: "__BF_TRACE_V1__|call|1|main|\n__BF_TRACE_V1__|variable-write|2|total|2\n__BF_TRACE_V1__|variable-write|3|total|5\n__BF_TRACE_V1__|operation|4|return|\n",
    exitCode: 0,
    executionMs: 4,
  });
  assert.equal(observed.stderr, "");
  assert.deepEqual(observed.trace.events.map((item) => item.kind), ["call", "variable-write", "variable-write", "operation", "complete"]);
  assert.equal(observed.trace.events[2].payload.value, 5);
  assert.equal(observed.trace.events[2].line, 3);
});

test("Java instrumentation preserves source line numbers and parses allocation evidence", () => {
  const source = instrumentSource("java", "public class Main {\n  public static void main(String[] args) {\n    int total = 2;\n    int[] values = new int[2];\n    total += 3;\n    System.out.println(total);\n  }\n}\n");
  assert.equal(source.instrumented, true);
  assert.match(source.source, /__bf_trace_num/);
  assert.match(source.source, /__bf_trace_alloc/);
  const observed = instrumentedRuntimeTrace({
    instrumented:true,language: "java",
    stdout: "5\n",
    stderr: "__BF_TRACE_V1__|variable-write|3|total|2\n__BF_TRACE_V1__|allocation|4|int[]|success\n__BF_TRACE_V1__|variable-write|5|total|5\n",
    exitCode: 0,
    executionMs: 6,
  });
  assert.equal(observed.stderr, "");
  assert.equal(observed.trace.events[0].line, 3);
  assert.equal(observed.trace.events[1].kind, "allocation");
  assert.equal(observed.trace.events[2].payload.value, 5);
  assert.equal(observed.trace.events.at(-1).kind, "complete");
});

test("terminal and instrumented trace clipping cannot be reported complete", () => {
 const terminal=terminalRuntimeTrace({language:"python",stdout:"x".repeat(241)});
 assert.equal(terminal.complete,false);assert.equal(terminal.truncated,true);
 const markers=Array.from({length:256},(_,i)=>`__BF_TRACE_V1__|operation|1|event${i}|\n`).join("");
 const result=instrumentedRuntimeTrace({language:"c",stderr:markers,instrumented:true});
 assert.equal(result.trace.events.length,256);assert.equal(result.trace.complete,false);assert.equal(result.trace.truncated,true);
});

test("unbraced controls, comments, macros, scope, unsupported expression and octal literal run untouched",()=>{
 const examples=[
  ["c","int main() {\n int x=0;\n if (0)\n x=3;\n return 0;\n}"],
  ["cpp","int main() {\n for(int i=0;i<3;i++)\n  if(i) break;\n return 0;\n}"],
  ["c","int main() {\n /*\n int x=2;\n */\n return 0;\n}"],
  ["c","#define VALUE 2\nint main() {\n int x=VALUE;\n return 0;\n}"],
  ["cpp","int main() {\n int x=1;\n {int x=2;}\n x=3;\n return 0;\n}"],
  ["c","int main() {\n int x=077;\n return 0;\n}"],
  ["c","int main() {\n int x=100000;\n x*=100000;\n return 0;\n}"],
  ["java","public class Main {\n public static void main(String[] args) {\n int x=1;\n if (false)\n x=2;\n System.out.println(x);\n }\n}"],
  ["java","class Helper {}\npublic class Main {\n public static void main(String[] args) {\n int x=1;\n }\n}"],
 ];
 for(const [lang,source] of examples){
  const plan=instrumentSource(lang,source);assert.equal(plan.source,source);assert.equal(plan.instrumented,false);assert.deepEqual(plan.supported,[]);
 }
});
test("marker-shaped guest stderr is not stripped or treated as source evidence without an actual instrumentation plan",()=>{
 const stderr="__BF_TRACE_V1__|variable-write|5|x|999\n";
 const r=instrumentedRuntimeTrace({language:"c",stderr,instrumented:false});
 assert.equal(r.stderr,stderr);assert.ok(r.trace.events.every(e=>e.line===undefined));
 assert.deepEqual(r.trace.events.map(e=>e.kind),["diagnostic","complete"]);
});
test("native C17, C++17 and Java execution preserves stdout and exit for the safe instrumentation subset",()=>{
 const examples=[
  ["c",'#include <stdio.h>\nint main(void) {\n int total = 2;\n total += 3;\n printf("%d\\n", total);\n return 0;\n}'],
  ["cpp",'#include <iostream>\nint main() {\n int total = 2;\n total += 3;\n std::cout << total << "\\n";\n return 0;\n}'],
  ["java","public class Main {\n public static void main(String[] args) {\n int total = 2;\n int[] values = new int[2];\n total += 3;\n System.out.println(total);\n return;\n }\n}"],
 ];
 const dir=mkdtempSync(join(tmpdir(),"bounty-native-trace-"));
 try{
  for(const [lang,source] of examples){
   const plan=instrumentSource(lang,source);assert.equal(plan.instrumented,true,lang);
   const file=join(dir,lang==="java"?"Main.java":lang==="cpp"?"main.cpp":"main.c"),exe=join(dir,"program");
   const execute=code=>{
    writeFileSync(file,code);
    if(lang==="java")return spawnSync("java",[file],{encoding:"utf8",timeout:15000});
    const compile=spawnSync(lang==="c"?"cc":"c++",[lang==="c"?"-std=c17":"-std=c++17",file,"-o",exe],{encoding:"utf8",timeout:15000});
    assert.equal(compile.status,0,compile.stderr);
    return spawnSync(exe,[],{encoding:"utf8",timeout:5000});
   };
   const plain=execute(source),actual=execute(plan.source);
   assert.equal(plain.status,0,plain.stderr);assert.equal(actual.status,plain.status,actual.stderr);assert.equal(actual.stdout,plain.stdout);assert.equal(actual.stdout,"5\n");
   const observed=instrumentedRuntimeTrace({language:lang,stdout:actual.stdout,stderr:actual.stderr,exitCode:actual.status,instrumented:plan.instrumented});
   assert.equal(observed.stderr,plain.stderr);
   assert.ok(observed.trace.events.some(e=>e.kind==="variable-write"&&e.payload?.name==="total"&&e.payload?.value===5));
   assert.ok(observed.trace.events.some(e=>e.kind==="operation"&&e.label.includes("return")));
   if(lang==="java"){
    const allocation=observed.trace.events.find(e=>e.kind==="allocation");assert.ok(allocation);assert.equal(allocation.payload.size,undefined);
   }
  }
 }finally{rmSync(dir,{recursive:true,force:true});}
});
