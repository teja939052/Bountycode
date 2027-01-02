import { describe, expect, it } from "vitest";
import { buildCompilerVisualTrace, buildSyntaxMap, frameForVisualEvent } from "./compilerVisualization";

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
  ] as const)("uses the %s bounded lexical adapter with explicit confidence", (language, source, parser) => {
    const nodes = buildSyntaxMap(source, language);
    expect(nodes[0]).toMatchObject({ kind: "program", parser, confidence: "bounded" });
    expect(nodes.some((node) => node.kind === "declaration" || node.kind === "function")).toBe(true);
    expect(nodes.every((node) => node.parser === parser)).toBe(true);
  });

  it("marks parser boundaries instead of presenting unsupported syntax as an AST", () => {
    const nodes = buildSyntaxMap("class Demo:\n    try:\n        return lambda x: x + 1\n    except Exception:\n        pass", "python");
    expect(nodes.some((node) => node.kind === "unsupported" && node.confidence === "bounded")).toBe(true);
  });
});

describe("static lens evidence limits", () => {
  it.each([
    ["cpp", '// int arr[] = {1}; for (int i=0; i<=1; i++) { cout << arr[i]; }\nint main(){ /* } / 0 */ return 0; }'],
    ["java", 'class Main { String s = "while (true) { 5 / 0"; }'],
    ["python", 'text = """while True:\n    print(4 / 0)\n"""\n# x = None\n# x.foo()'],
    ["cpp", 'int main(){ const auto s = R"x( quote " } / 0 )x"; return 0; }'],
  ] as const)("does not turn %s comments and literals into evidence", (language, source) => {
    const trace = buildCompilerVisualTrace({language, source});
    expect(trace.diagnostics).toEqual([]);
    expect(trace.events.some(event => event.kind === "memory-read")).toBe(false);
  });

  it.each([
    'int arr[] = {1, 2}; for(int i=0;i<n;i++){cout << arr[i];}',
    'int arr[] = {1, 2}; for(int i=0;i<=2;i+=2){cout << arr[i];}',
    'int arr[] = {1, x, 2}; for(int i=0;i<=2;i++){cout << arr[i];}',
    'int arr[5] = {1, 2}; for(int i=0;i<=2;i++){cout << arr[i];}',
    'int arr[] = {1, 2}; for(int i=0;i<=2;i++){if(i==1) break;cout << arr[i];}',
    'int arr[] = {1, 2}; for(int i=0;i<=2;i++){arr[i]=9;cout << arr[i];}',
    'int arr[] = {1, 2}; for(int i=0;i<=2;i++){} cout << arr[i];',
    'int arr[] = {' + Array.from({length:21},()=>1).join(",") + '}; for(int i=0;i<=20;i++){cout << arr[i];}',
  ])("declines an unproven traversal instead of fabricating state: %s", source => {
    const trace = buildCompilerVisualTrace({language:"cpp", source});
    expect(trace.events.some(event => event.kind === "allocation" || event.kind === "memory-read")).toBe(false);
    expect(trace.suggestion).toBeUndefined();
    expect(trace.complete).toBe(false);
  });

  it("only offers the exclusive bound when it repairs the recognized pattern", () => {
    const exact = 'int a[] = {1,2};\nfor(int i=0;i/* <= ignore */<=2;++i){cout << a[i];}';
    const trace = buildCompilerVisualTrace({language:"cpp", source:exact});
    expect(trace.suggestion?.code).toContain('i/* <= ignore */<2');
    expect(trace.frames.find(frame=>frame.kind==="error")?.line).toBe(2);
    const wide = buildCompilerVisualTrace({language:"cpp",source:exact.replace('<=2','<4')});
    expect(wide.frames.some(frame=>frame.kind==="error")).toBe(true);
    expect(wide.suggestion).toBeUndefined();
    const fixed = buildCompilerVisualTrace({language:"cpp",source:trace.suggestion!.code});
    expect(fixed.diagnostics).toEqual([]);
    expect(fixed.frames.at(-1)?.title).toBe("Modeled accesses stay in bounds");
  });

  it("does not assert that independent lexical risks establish a causal sequence", () => {
    const trace = buildCompilerVisualTrace({language:"python",source:"x = 1 / 0\nwhile True:\n    pass"});
    expect(trace.causalChain.length).toBe(2);
    expect(trace.causalChain.every(link=>!link.dependsOn)).toBe(true);
  });

  it("keeps bounded recognized spans source-addressable and rejects oversized source", () => {
    const source = "# comment\n  for x in items:\n    print(x)";
    const nodes = buildSyntaxMap(source,"python");
    expect(nodes[0].id).toBe("program");
    expect(nodes.find(node=>node.kind==="loop")?.sourceSpan).toEqual({startLine:2,startColumn:3,endLine:2,endColumn:18});
    const oversized = buildCompilerVisualTrace({language:"python",source:"x".repeat(120001)});
    expect(oversized.complete).toBe(false);
    expect(oversized.events).toEqual([]);
  });
});

it("synchronizes repeated reads by event identity rather than their shared line", () => {
  const trace = buildCompilerVisualTrace({language:"cpp",source:"int a[]={1,2}; for(int i=0;i<2;i++){cout << a[i];}"});
  const reads = trace.events.filter(event=>event.kind==="memory-read");
  expect(reads).toHaveLength(2);
  expect(reads[0].line).toBe(reads[1].line);
  expect(reads.map(event=>frameForVisualEvent(trace.frames,event)?.array?.activeIndex)).toEqual([0,1]);
  expect(frameForVisualEvent(trace.frames,{...reads[0],id:"other"})).toBeUndefined();
  expect(frameForVisualEvent(trace.frames,{...reads[0],evidence:"runtime-trace"})).toBeUndefined();
});
it.each([
  ["c",'int a[]={1,2}; for(int i=0;i<2;i++){printf("%d",a[i]);}'],
  ["java",'int a[]={1,2}; for(int i=0;i<2;i++){System.out.println(a[i]);}'],
] as const)("recognizes the bounded %s direct-read teaching pattern", (language,source)=>{
  const trace=buildCompilerVisualTrace({language,source});
  expect(trace.evidence).toBe("static-analysis");
  expect(trace.events.filter(event=>event.kind==="memory-read")).toHaveLength(2);
});
