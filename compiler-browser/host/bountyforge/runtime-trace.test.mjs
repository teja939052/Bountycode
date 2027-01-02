import test from "node:test";
import assert from "node:assert/strict";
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
    language: "c",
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
    language: "java",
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
 const result=instrumentedRuntimeTrace({language:"c",stderr:markers});
 assert.equal(result.trace.events.length,256);assert.equal(result.trace.complete,false);assert.equal(result.trace.truncated,true);
});
