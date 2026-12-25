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
    assert.ok(outputEvents.every((event) => event.line === (language === "python" ? 2 : language === "java" ? 2 : 2)), language);
  }
});

test("runtime evidence is bounded and reports truncation instead of growing without limit", () => {
  const source = Array.from({ length: 100 }, () => "print(1)").join("\n");
  const result = quickResult("python", source, "", true);
  assert.equal(result.trace.events.length, 256);
  assert.equal(result.trace.complete, false);
  assert.equal(result.trace.truncated, true);
});
