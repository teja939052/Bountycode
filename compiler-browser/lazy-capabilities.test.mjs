import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const compiler = readFileSync(new URL("../frontend/src/services/browserCompiler.ts", import.meta.url), "utf8");
const publicCompiler = readFileSync(new URL("../frontend/src/pages/PublicCompiler.tsx", import.meta.url), "utf8");

test("normal browser compiler loading does not eagerly pull optional adapters", () => {
  assert.doesNotMatch(compiler, /import\s+\{[^}]*buildPythonTraceProgram/);
  assert.doesNotMatch(compiler, /import\s+\{[^}]*buildFunctionProgram/);
  assert.match(compiler, /await import\("\.\.\/utils\/pythonTraceHarness\.mjs"\)/);
  assert.match(compiler, /await import\("\.\/browserFunctionHarness"\)/);
});

test("normal Run cancels an in-flight visual analysis before acquiring the runtime", () => {
  const run = publicCompiler.indexOf("const run = async () =>");
  const cancel = publicCompiler.indexOf("cancelVisualAnalysis();", run);
  assert.ok(run >= 0 && cancel > run && cancel < publicCompiler.indexOf("// A pending prefetch", run));
});
