import { describe, expect, it } from "vitest";
import { buildCompilerVisualTrace, buildSyntaxMap } from "./compilerVisualization";

describe("BountyForge deterministic visual lens", () => {
  it("shows the array boundary without pretending it executed the program", () => {
    const source = `int arr[] = {10, 20, 30, 40, 50};
int n = 5;
for (int i = 0; i <= n; i++) {
  cout << arr[i] << endl;
}`;
    const trace = buildCompilerVisualTrace({ language: "cpp", source });

    expect(trace.evidence).toBe("static-analysis");
    expect(trace.complete).toBe(true);
    expect(trace.events.map((item) => item.kind)).toContain("memory-read");
    expect(trace.syntaxNodes.some((item) => item.kind === "loop" && item.line === 3)).toBe(true);
    expect(trace.diagnostics[0]).toContain("past the last valid index");
    expect(trace.frames.some((item) => item.kind === "error" && item.detail.includes("arr[5]"))).toBe(true);
    expect(trace.causalChain.map((item) => item.title)).toEqual([
      "The array has a fixed boundary",
      "The loop admits the boundary value",
      "The access consumes the invalid index",
    ]);
    expect(trace.suggestion?.code).toContain("i < n");
  });

  it("keeps unsupported programs useful and bounded", () => {
    const trace = buildCompilerVisualTrace({ language: "python", source: "print('hello')" });

    expect(trace.frames).toHaveLength(1);
    expect(trace.frames[0].kind).toBe("complete");
    expect(trace.frames[0].detail).toContain("Run the program");
    expect(trace.evidence).not.toBe("runtime-trace");
  });

  it("detects an unclosed native block before building a misleading replay", () => {
    const trace = buildCompilerVisualTrace({ language: "c", source: "int main() {\n  return 0;" });

    expect(trace.frames[0].title).toBe("A block is still open");
    expect(trace.frames[0].kind).toBe("warning");
    expect(trace.frames.some((item) => item.id === "array-declared")).toBe(false);
  });

  it.each([
    ["c", "int main() { int x = 4 / 0; return x; }", "division or remainder by zero"],
    ["python", "while True:\n    print('waiting')", "potentially unbounded loop"],
    ["java", "class Main { void run() { String value = null; value.length(); } }", "null-like literal"],
  ] as const)("labels %s causal risks as static evidence", (language, source, diagnostic) => {
    const trace = buildCompilerVisualTrace({ language, source });

    expect(trace.evidence).toBe("static-analysis");
    expect(trace.causalChain.length).toBeGreaterThan(0);
    expect(trace.diagnostics.join(" ")).toContain(diagnostic);
    expect(trace.events.every((item) => item.evidence === "static-analysis")).toBe(true);
  });

  it.each([
    ["c", "int main() { int value = 1; for (int i = 0; i < 2; i++) value += i; }", "c-v1"],
    ["cpp", "int main() { std::vector<int> values; while (values.empty()) break; }", "cpp-v1"],
    ["python", "def total(items):\n    for item in items:\n        value = item\n    return value", "python-v1"],
    ["java", "class Main { static void main(String[] args) { int value = 1; if (value > 0) System.out.println(value); } }", "java-v1"],
  ] as const)("uses the %s parser adapter with explicit confidence", (language, source, parser) => {
    const nodes = buildSyntaxMap(source, language);
    expect(nodes[0]).toMatchObject({ kind: "program", parser, confidence: "high" });
    expect(nodes.some((node) => node.kind === "declaration" || node.kind === "function")).toBe(true);
    expect(nodes.every((node) => node.parser === parser)).toBe(true);
  });

  it("marks parser boundaries instead of presenting unsupported syntax as an AST", () => {
    const nodes = buildSyntaxMap("class Demo:\n    try:\n        return lambda x: x + 1\n    except Exception:\n        pass", "python");
    expect(nodes.some((node) => node.kind === "unsupported" && node.confidence === "bounded")).toBe(true);
  });
});
