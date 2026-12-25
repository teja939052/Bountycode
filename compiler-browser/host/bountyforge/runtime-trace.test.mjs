import test from "node:test";
import assert from "node:assert/strict";
import { terminalRuntimeTrace } from "./runtime-trace.mjs";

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
