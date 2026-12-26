export type VisualLanguage = "c" | "cpp" | "python" | "java";

export type VisualEvidence = "static-analysis" | "runtime-trace" | "authored-conceptual";

export type VisualEventKind = "allocation" | "loop-check" | "memory-read" | "variable-write" | "output" | "operation" | "call" | "diagnostic" | "complete";

export type CompilerRuntimeTrace = {
  version: "bountyforge-runtime-v1";
  evidence: "runtime-trace";
  complete: boolean;
  truncated: boolean;
  events: VisualEvent[];
  executionMs: number;
};

export type VisualEvent = {
  id: string;
  kind: VisualEventKind;
  line?: number;
  label: string;
  evidence: VisualEvidence;
  payload?: Record<string, string | number>;
};

export type SyntaxNode = {
  id: string;
  kind: "program" | "function" | "loop" | "branch" | "declaration" | "access" | "unsupported";
  label: string;
  line: number;
  parentId: string;
  parser?: "python-v1" | "c-v1" | "cpp-v1" | "java-v1";
  confidence?: "high" | "bounded";
};

export type CausalLink = {
  id: string;
  title: string;
  detail: string;
  line?: number;
  dependsOn?: string;
  evidence: VisualEvidence;
};

export type VisualFrame = {
  id: string;
  line?: number;
  title: string;
  detail: string;
  variables: Record<string, string | number>;
  array?: { name: string; values: number[]; activeIndex?: number };
  kind: "state" | "warning" | "error" | "complete";
  event?: VisualEvent;
};

export type VisualSuggestion = {
  title: string;
  detail: string;
  code: string;
};

export type CompilerVisualTrace = {
  version: "bountyforge-visual-v1";
  runId: string;
  language: VisualLanguage;
  codeHash: string;
  evidence: VisualEvidence;
  complete: boolean;
  frames: VisualFrame[];
  diagnostics: string[];
  events: VisualEvent[];
  syntaxNodes: SyntaxNode[];
  causalChain: CausalLink[];
  suggestion?: VisualSuggestion;
};

export type CompilerVisualRequest = {
  language: VisualLanguage;
  source: string;
  runId?: string;
};

const MAX_SOURCE = 120_000;
const MAX_FRAMES = 40;

export function compilerVisualCodeHash(source: string): string {
  // Fast, deterministic cache key. This is an identity for the visual lens,
  // not a security or grading hash.
  let hash = 2166136261;
  for (let index = 0; index < source.length; index += 1) {
    hash ^= source.charCodeAt(index);
    hash = Math.imul(hash, 16777619);
  }
  return (hash >>> 0).toString(16).padStart(8, "0");
}

function lineOf(source: string, index: number): number {
  return source.slice(0, Math.max(0, index)).split("\n").length;
}

function frame(
  id: string,
  line: number | undefined,
  title: string,
  detail: string,
  variables: Record<string, string | number> = {},
  options: Partial<Pick<VisualFrame, "array" | "kind" | "event">> = {},
): VisualFrame {
  return { id, line, title, detail, variables, kind: "state", ...options };
}

function event(id: string, kind: VisualEventKind, line: number | undefined, label: string, payload?: Record<string, string | number>): VisualEvent {
  return { id, kind, line, label, evidence: "static-analysis", payload };
}

const PARSER_LIMIT = 80;

function syntaxNode(
  language: VisualLanguage,
  line: number,
  kind: SyntaxNode["kind"],
  label: string,
  parentId = "program",
): SyntaxNode {
  return {
    id: `${kind}-${line}-${Math.abs(label.length)}`,
    kind,
    label: label.slice(0, 72),
    line,
    parentId,
    parser: `${language}-v1`,
    confidence: kind === "unsupported" ? "bounded" : "high",
  };
}

function maskedSourceLine(text: string): string {
  return text
    .replace(/"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'/g, (match) => " ".repeat(match.length))
    .replace(/\/\/.*$/g, "")
    .replace(/\/\*.*?\*\//g, "");
}

function parsePythonSyntax(source: string): SyntaxNode[] {
  const nodes: SyntaxNode[] = [syntaxNode("python", 1, "program", "PYTHON program")];
  const stack: Array<{ indent: number; id: string }> = [{ indent: -1, id: "program" }];
  source.split("\n").forEach((text, index) => {
    const line = index + 1;
    const trimmed = text.trim();
    if (!trimmed || trimmed.startsWith("#")) return;
    const indent = text.length - text.trimStart().length;
    while (stack.length > 1 && indent <= stack.at(-1)!.indent) stack.pop();
    const parentId = stack.at(-1)!.id;
    const add = (kind: SyntaxNode["kind"], label: string, nest = false) => {
      const node = syntaxNode("python", line, kind, label, parentId);
      nodes.push(node);
      if (nest) stack.push({ indent, id: node.id });
    };
    if (/^(?:async\s+)?def\s+([A-Za-z_]\w*)\s*\(/.test(trimmed)) add("function", trimmed, true);
    else if (/^(?:for|while)\b/.test(trimmed)) add("loop", trimmed, true);
    else if (/^(?:if|elif|else)\b/.test(trimmed)) add("branch", trimmed, true);
    else if (/^(?:try|except|finally|with|match|case|class|async|yield|lambda)\b/.test(trimmed)) add("unsupported", `Parser boundary: ${trimmed}`);
    if (/^[A-Za-z_]\w*\s*=|\b(?::=)\b/.test(trimmed)) add("declaration", trimmed);
    if (/[A-Za-z_]\w*\s*\[.+\]/.test(trimmed)) add("access", trimmed);
  });
  return nodes.slice(0, PARSER_LIMIT);
}

function parseCLikeSyntax(source: string, language: Exclude<VisualLanguage, "python">): SyntaxNode[] {
  const nodes: SyntaxNode[] = [syntaxNode(language, 1, "program", `${language.toUpperCase()} program`)];
  const lines = source.split("\n");
  let parentId = "program";
  lines.forEach((text, index) => {
    const line = index + 1;
    const trimmed = maskedSourceLine(text).trim();
    if (!trimmed || trimmed.startsWith("#")) return;
    const add = (kind: SyntaxNode["kind"], label: string) => {
      const node = syntaxNode(language, line, kind, label, parentId);
      nodes.push(node);
      if (kind === "function") parentId = node.id;
    };
    const functionMatch = trimmed.match(/^(?:[A-Za-z_][\w:<>*&]*\s+)+([A-Za-z_]\w*)\s*\([^;]*\)\s*\{?/);
    if (functionMatch && !/^(?:if|for|while|switch)\b/.test(trimmed)) add("function", `function ${functionMatch[1]}`);
    if (/\b(?:for|while)\b/.test(trimmed)) add("loop", trimmed);
    if (/\b(?:if|else|switch|case|catch)\b/.test(trimmed)) add("branch", trimmed);
    if (/\b(?:int|long|short|float|double|char|bool|boolean|String|size_t|auto|var|const)\b/.test(trimmed) || /^\w+\s*=/.test(trimmed)) add("declaration", trimmed);
    if (/\w+\s*\[\s*[^\]]+\s*\]/.test(trimmed)) add("access", trimmed);
    if (/\b(?:class|struct|namespace|template|lambda|try|catch|goto|synchronized|interface|enum)\b/.test(trimmed)) add("unsupported", `Parser boundary: ${trimmed}`);
    if (/^}/.test(trimmed)) parentId = "program";
  });
  return nodes.slice(0, PARSER_LIMIT);
}

/** Deterministic, language-specific bounded parser adapters. Unsupported
 * constructs are represented explicitly so the UI never implies a complete
 * AST when the adapter only recognized a safe subset. */
export function buildSyntaxMap(source: string, language: VisualLanguage): SyntaxNode[] {
  if (language === "python") return parsePythonSyntax(source);
  return parseCLikeSyntax(source, language);
}

function parseNumbers(value: string): number[] {
  return value
    .split(",")
    .map((item) => Number(item.trim()))
    .filter((item) => Number.isFinite(item))
    .slice(0, 20);
}

function detectUnbalancedBraces(source: string, language: VisualLanguage): VisualFrame | null {
  if (language === "python") return null;
  const withoutStrings = source.replace(/"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'/g, "");
  let depth = 0;
  for (let index = 0; index < withoutStrings.length; index += 1) {
    if (withoutStrings[index] === "{") depth += 1;
    if (withoutStrings[index] === "}") depth -= 1;
    if (depth < 0) {
      return frame("unbalanced-brace", lineOf(source, index), "Unexpected closing brace", "The structure closes before an opening block is available.", {}, { kind: "error" });
    }
  }
  if (depth > 0) {
    return frame("unbalanced-brace", undefined, "A block is still open", "Check the braces around the last function, loop or conditional.", {}, { kind: "warning" });
  }
  return null;
}

function buildArrayLoopTrace(request: CompilerVisualRequest, source: string, codeHash: string): CompilerVisualTrace | null {
  const arrayMatch = source.match(/\b(?:int|long|short|float|double)\s+([A-Za-z_]\w*)\s*(?:\[[^\]]*\])?\s*=\s*\{([^{}]*)\}/m)
    || source.match(/\b([A-Za-z_]\w*)\s*=\s*\[([^\[\]]*)\]/m);
  if (!arrayMatch) return null;
  const arrayName = arrayMatch[1];
  const values = parseNumbers(arrayMatch[2]);
  if (!values.length) return null;

  const access = new RegExp(`\\b${arrayName.replace(/[.*+?^${}()|[\\]\\]/g, "\\$&")}\\s*\\[\\s*([A-Za-z_]\\w*)\\s*\\]`);
  const accessMatch = source.match(access);
  if (!accessMatch) return null;
  const indexName = accessMatch[1];
  const loopPattern = new RegExp(`for\\s*\\([^;]*\\b${indexName}\\s*=\\s*(\\d+)\\s*;\\s*${indexName}\\s*(<=|<)\\s*([A-Za-z_]\\w*|\\d+)`, "m");
  const loopMatch = source.match(loopPattern);
  if (!loopMatch) return null;
  const start = Number(loopMatch[1]);
  const operator = loopMatch[2];
  const boundToken = loopMatch[3];
  const boundMatch = source.match(new RegExp(`\\b(?:int|long|short|size_t)?\\s*${boundToken}\\s*=\\s*(\\d+)`));
  const bound = /^\\d+$/.test(boundToken) ? Number(boundToken) : Number(boundMatch?.[1] ?? values.length);
  const loopLine = lineOf(source, source.indexOf(loopMatch[0]));
  const accessLine = lineOf(source, source.indexOf(accessMatch[0]));
  const frames: VisualFrame[] = [
    frame("array-declared", lineOf(source, arrayMatch.index ?? 0), "Memory allocated", `${arrayName} contains ${values.length} values. Valid indices are 0 through ${values.length - 1}.`, { [arrayName]: `${values.length} cells` }, { array: { name: arrayName, values }, event: event("array-declared", "allocation", lineOf(source, arrayMatch.index ?? 0), `Allocate ${arrayName}`, { cells: values.length }) }),
  ];
  frames.push(frame("loop-check", loopLine, "Loop condition evaluated", `${indexName} starts at ${start} and is checked with ${operator} ${bound}.`, { [indexName]: start, bound }, { array: { name: arrayName, values }, event: event("loop-check", "loop-check", loopLine, `Check ${indexName} ${operator} ${bound}`, { [indexName]: start, bound }) }));
  const limit = Math.min(MAX_FRAMES - 3, Math.max(0, bound - start + (operator === "<=" ? 1 : 0)));
  for (let offset = 0; offset < limit; offset += 1) {
    const index = start + offset;
    if (index >= values.length) {
      frames.push(frame(`array-oob-${index}`, accessLine, "Memory boundary crossed", `${indexName} = ${index} satisfies the loop condition, but ${arrayName}[${index}] is outside the ${values.length}-cell array.`, { [indexName]: index, [arrayName]: "out of bounds" }, { array: { name: arrayName, values, activeIndex: index }, kind: "error", event: event(`array-oob-${index}`, "diagnostic", accessLine, `Reject ${arrayName}[${index}]`, { [indexName]: index }) }));
      break;
    }
    frames.push(frame(`array-read-${index}`, accessLine, `Read ${arrayName}[${index}]`, `The program reads the value ${values[index]} from cell ${index}.`, { [indexName]: index, value: values[index] }, { array: { name: arrayName, values, activeIndex: index }, event: event(`array-read-${index}`, "memory-read", accessLine, `Read ${arrayName}[${index}]`, { [indexName]: index, value: values[index] }) }));
  }
  const hasBoundaryRisk = operator === "<=" && bound >= values.length;
  const suggestion = hasBoundaryRisk
    ? { title: "Use the exclusive upper bound", detail: `An array of length ${values.length} stops at index ${values.length - 1}.`, code: source.replace(loopMatch[0], loopMatch[0].replace(`${indexName} <=`, `${indexName} <`)) }
    : undefined;
  if (!frames.some((item) => item.kind === "error")) frames.push(frame("trace-complete", loopLine, "Loop completed safely", "Every observed array access stayed inside the allocated memory.", { [arrayName]: "safe" }, { array: { name: arrayName, values }, kind: "complete", event: event("trace-complete", "complete", loopLine, "Loop completed") }));
  const causalChain: CausalLink[] = hasBoundaryRisk ? [
    { id: "cause-allocation", title: "The array has a fixed boundary", detail: `${arrayName} has ${values.length} cells, so its final valid index is ${values.length - 1}.`, line: lineOf(source, arrayMatch.index ?? 0), evidence: "static-analysis" },
    { id: "cause-bound", title: "The loop admits the boundary value", detail: `${indexName} <= ${bound} permits ${indexName} = ${values.length}, one step beyond the last valid index.`, line: loopLine, dependsOn: "cause-allocation", evidence: "static-analysis" },
    { id: "cause-access", title: "The access consumes the invalid index", detail: `${arrayName}[${values.length}] is the first evidenced failure point in this static lens.`, line: accessLine, dependsOn: "cause-bound", evidence: "static-analysis" },
  ] : [];
  return { version: "bountyforge-visual-v1", runId: request.runId ?? `visual-${codeHash}`, language: request.language, codeHash, evidence: "static-analysis", complete: true, frames: frames.slice(0, MAX_FRAMES), diagnostics: hasBoundaryRisk ? ["The loop condition may permit one access past the last valid index."] : [], events: frames.flatMap((item) => item.event ? [item.event] : []), syntaxNodes: buildSyntaxMap(source, request.language), causalChain, suggestion };
}

function buildCausalRiskTrace(request: CompilerVisualRequest, source: string, codeHash: string): CompilerVisualTrace | null {
  const syntaxNodes = buildSyntaxMap(source, request.language);
  const candidates: Array<{
    id: string;
    match: RegExpMatchArray;
    title: string;
    detail: string;
    diagnostic: string;
    kind: "warning" | "error";
  }> = [];
  const division = source.match(/(?:\/|%)\s*0+(?![\d.])/m);
  if (division) candidates.push({
    id: "division-by-zero",
    match: division,
    title: "A zero divisor is visible",
    detail: "This operation has a zero denominator. If this path executes, the result is invalid or the runtime will raise an error.",
    diagnostic: "Static analysis found division or remainder by zero on a visible code path.",
    kind: "error",
  });
  const infiniteLoop = request.language === "python"
    ? source.match(/\bwhile\s+True\s*:/m)
    : source.match(/\bwhile\s*\(\s*(?:true|1)\s*\)/m);
  if (infiniteLoop && !/\bbreak\b/.test(source.slice((infiniteLoop.index ?? 0)))) candidates.push({
    id: "unbounded-loop",
    match: infiniteLoop,
    title: "The loop has no visible exit",
    detail: "The condition is always true and this static lens found no break after the loop starts. The program may run until its time limit.",
    diagnostic: "Static analysis found a potentially unbounded loop.",
    kind: "warning",
  });
  let nullAccess = request.language === "python"
    ? source.match(/\bNone\s*\./m)
    : source.match(/\bnull\s*(?:\.|->)/m);
  if (!nullAccess) {
    const nullAssignment = source.match(/\b([A-Za-z_]\w*)\s*=\s*(?:null|None)\b/m);
    if (nullAssignment) {
      const escapedName = nullAssignment[1].replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
      nullAccess = source.match(new RegExp(`\\b${escapedName}\\s*(?:\\.|->)`, "m"));
    }
  }
  if (nullAccess) candidates.push({
    id: "null-access",
    match: nullAccess,
    title: "A null-like value is dereferenced",
    detail: "The receiver is visibly null-like at this source location. If it remains null at runtime, the member access will fail.",
    diagnostic: "Static analysis found a member access on a null-like literal.",
    kind: "error",
  });
  if (!candidates.length) return null;

  const frames: VisualFrame[] = candidates.slice(0, MAX_FRAMES).map((candidate, index) => {
    const line = lineOf(source, candidate.match.index ?? 0);
    return frame(`${candidate.id}-${index}`, line, candidate.title, candidate.detail, {}, {
      kind: candidate.kind,
      event: event(`${candidate.id}-${index}`, "diagnostic", line, candidate.title),
    });
  });
  const causalChain: CausalLink[] = candidates.slice(0, MAX_FRAMES).map((candidate, index) => {
    const line = lineOf(source, candidate.match.index ?? 0);
    return {
      id: `cause-${candidate.id}-${index}`,
      title: candidate.title,
      detail: candidate.detail,
      line,
      dependsOn: index ? `cause-${candidates[index - 1].id}-${index - 1}` : undefined,
      evidence: "static-analysis" as const,
    };
  });
  return {
    version: "bountyforge-visual-v1",
    runId: request.runId ?? `visual-${codeHash}`,
    language: request.language,
    codeHash,
    evidence: "static-analysis",
    complete: true,
    frames,
    diagnostics: candidates.map((candidate) => candidate.diagnostic),
    events: frames.flatMap((item) => item.event ? [item.event] : []),
    syntaxNodes,
    causalChain,
  };
}

export function buildCompilerVisualTrace(request: CompilerVisualRequest): CompilerVisualTrace {
  const source = request.source.slice(0, MAX_SOURCE);
  const codeHash = compilerVisualCodeHash(source);
  const runId = request.runId ?? `visual-${codeHash}`;
  const structuralIssue = detectUnbalancedBraces(source, request.language);
  const syntaxNodes = buildSyntaxMap(source, request.language);
  if (structuralIssue) {
    return { version: "bountyforge-visual-v1", runId, language: request.language, codeHash, evidence: "static-analysis", complete: true, frames: [structuralIssue], diagnostics: [structuralIssue.detail], events: [], syntaxNodes, causalChain: [] };
  }
  const trace = buildArrayLoopTrace({ ...request, source, runId }, source, codeHash);
  if (trace) return trace;
  const causalRisk = buildCausalRiskTrace({ ...request, source, runId }, source, codeHash);
  if (causalRisk) return causalRisk;
  return {
    version: "bountyforge-visual-v1", runId, language: request.language, codeHash,
    evidence: "static-analysis", complete: true,
    frames: [frame("no-supported-lens", undefined, "Code lens ready", "Run the program for authoritative output. Visualize currently exposes deterministic array and loop evidence for this draft.", {}, { kind: "complete", event: event("no-supported-lens", "complete", undefined, "Lens ready") })],
    diagnostics: [],
    events: [event("no-supported-lens", "complete", undefined, "Lens ready")],
    syntaxNodes,
    causalChain: [],
  };
}

export function analyzeCompilerVisualTrace(request: CompilerVisualRequest, signal?: AbortSignal): Promise<CompilerVisualTrace> {
  return new Promise((resolve, reject) => {
    if (signal?.aborted) { reject(new DOMException("Analysis cancelled", "AbortError")); return; }
    if (typeof Worker === "function") {
      try {
        const worker = new Worker(new URL("./compilerVisualization.worker.ts", import.meta.url), { type: "module" });
        const cancel = () => { worker.terminate(); reject(new DOMException("Analysis cancelled", "AbortError")); };
        worker.onmessage = (event: MessageEvent<CompilerVisualTrace>) => { worker.terminate(); resolve(event.data); };
        worker.onerror = () => { worker.terminate(); reject(new Error("Visual analysis worker failed")); };
        signal?.addEventListener("abort", cancel, { once: true });
        worker.postMessage(request);
        return;
      } catch {
        // Older browsers and test environments can use the same bounded
        // deterministic reducer on the event loop as a safe fallback.
      }
    }
    const timer = setTimeout(() => {
      if (signal?.aborted) { reject(new DOMException("Analysis cancelled", "AbortError")); return; }
      resolve(buildCompilerVisualTrace(request));
    }, 0);
    signal?.addEventListener("abort", () => { clearTimeout(timer); reject(new DOMException("Analysis cancelled", "AbortError")); }, { once: true });
  });
}
