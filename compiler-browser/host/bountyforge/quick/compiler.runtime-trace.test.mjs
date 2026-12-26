import test from "node:test";
import assert from "node:assert/strict";
import { quickResult } from "./compiler.mjs";

const cases = {
  c: ['#include <stdio.h>\nint main(){ int x; scanf("%d", &x); printf("%d", x + 1); return 0; }', "41"],
  cpp: ['#include <iostream>\nint main(){ std::cout << 9; }', ""],
  python: ["x = 2\nprint(x)", ""],
  java: ['import java.util.Scanner;\npublic class Main { public static void main(String[] args) { Scanner scanner = new Scanner(System.in); System.out.println(scanner.nextInt() + 1); } }', "41"],
};

test("bounded Quick execution emits actual runtime evidence for all four languages", () => {
  for (const [language, [source, stdin]] of Object.entries(cases)) {
    const result = quickResult(language, source, stdin, true);
    assert.equal(result.success, true, language);
    assert.equal(result.trace.evidence, "runtime-trace", language);
    assert.equal(result.trace.complete, true, language);
    assert.ok(result.trace.events.some((event) => event.evidence === "runtime-trace"), language);
    assert.ok(result.trace.events.every((event) => Number.isInteger(event.line) && event.line >= 1), language);
  }
});

test("runtime evidence maps observable output back to the original source line", () => {
  for (const [language, [source, stdin]] of Object.entries(cases)) {
    const result = quickResult(language, source, stdin, true);
    const outputEvents = result.trace.events.filter((event) => event.kind === "output");
    assert.ok(outputEvents.length > 0, language);
    assert.ok(outputEvents.every((event) => event.line === 2), language);
  }
});

test("C++ range loops expose bounded per-iteration evidence without changing output", () => {
  const source = '#include <iostream>\n#include <vector>\nint main(){ std::vector<int> values{4,1,3}; for(int value : values) std::cout << value << \' \'; }';
  const result = quickResult("cpp", source, "", true);
  assert.equal(result.stdout, "4 1 3 ");
  assert.equal(result.trace.complete, true);
  assert.deepEqual(result.trace.events.filter((event) => event.kind === "loop-check").map((event) => event.payload.index), [0, 1, 2]);
  assert.deepEqual(result.trace.events.filter((event) => event.kind === "variable-write" && event.payload.name === "value").map((event) => event.payload.value), [4, 1, 3]);
  assert.equal(result.trace.events.filter((event) => event.kind === "output").length, 3);
});

test("Quick runtime failures return source-linked diagnostic evidence", () => {
  const source = '#include <stdio.h>\nint main(){ printf("%d", 8/0); }';
  const result = quickResult("c", source, "", true);
  assert.equal(result.success, false);
  assert.equal(result.trace.complete, true);
  assert.equal(result.trace.events[0].kind, "diagnostic");
  assert.ok(result.trace.events[0].line >= 2);
  assert.match(result.trace.events[0].label, /zero/i);
});

test("runtime evidence is bounded and reports truncation instead of growing without limit", () => {
  const source = Array.from({ length: 100 }, () => "print(1)").join("\n");
  const result = quickResult("python", source, "", true);
  assert.equal(result.trace.events.length, 256);
  assert.equal(result.trace.complete, false);
  assert.equal(result.trace.truncated, true);
});
