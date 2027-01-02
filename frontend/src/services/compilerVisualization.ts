export type VisualLanguage = "c" | "cpp" | "python" | "java";

export type VisualEvidence = "static-analysis" | "runtime-trace" | "authored-conceptual";

export type VisualEventKind = "allocation" | "loop-check" | "memory-read" | "variable-write" | "output" | "operation" | "call" | "diagnostic" | "complete";

// Parsed structural evidence is separate from observed execution events.
export type ParsedSyntaxEvidence = {
  version: "bountyforge-parsed-ast-v1";
  evidence: "parsed-ast";
  language: "python";
  parser: "CPython ast";
  sourceHash: string;
  sourceLength: number;
  truncated: boolean;
  nodes: Array<{id:number;parent:number|null;field:string;kind:string;span?:{startLine:number;startColumn:number;endLine:number;endColumn:number}}>;
};
export type CompilerRuntimeTrace = {
  version: "bountyforge-runtime-v1";
  evidence: "runtime-trace";
  complete: boolean;
  truncated: boolean;
  events: VisualEvent[];
  executionMs: number;
  parsedSyntax?: ParsedSyntaxEvidence;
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
  // 1-based UTF-16 coordinates, end-exclusive, for the recognized lexical line (not an AST span).
  sourceSpan?: { startLine: number; startColumn: number; endLine: number; endColumn: number };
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

/** Connect the rendered state to the exact event, not a shared source line.
 * Iterations often execute the same line with different indices. */
export function frameForVisualEvent(frames: VisualFrame[], event?: VisualEvent): VisualFrame | undefined {
  if (!event || event.evidence === "runtime-trace") return undefined;
  return frames.find(frame => frame.event?.id === event.id && frame.event.evidence === event.evidence);
}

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
  return source.slice(0, Math.max(0, index)).split(/\r\n|\r|\n/).length;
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
    id: kind === "program" ? "program" : `${kind}-${line}-${Math.abs(label.length)}`,
    kind,
    label: label.slice(0, 72),
    line,
    parentId,
    parser: `${language}-v1`,
    confidence: "bounded",
  };
}

/** Lexical exclusion only, not a parser. Keep source positions unchanged so a
 * comment, string or text block cannot be interpreted as an executed statement. */
function maskedSource(source: string, language: VisualLanguage): string {
  const chars = source.split("");
  const mask = (start: number, end: number) => {
    for (let i = start; i < end; i += 1) if (chars[i] !== "\n" && chars[i] !== "\r") chars[i] = " ";
  };
  const lineEnd = (start: number) => {
    let i = start;
    while (i < source.length && !/[\r\n]/.test(source[i])) i += 1;
    return i;
  };
  for (let i = 0; i < source.length;) {
    if ((language === "python" && source[i] === "#") || (language !== "python" && source.startsWith("//", i))) {
      const end = lineEnd(i); mask(i, end); i = end; continue;
    }
    if (language !== "python" && source.startsWith("/*", i)) {
      const close = source.indexOf("*/", i + 2);
      const end = close < 0 ? source.length : close + 2;
      mask(i, end); i = end; continue;
    }
    if (language === "cpp" && source.startsWith('R"', i)) {
      const delimiter = source.slice(i + 2, i + 19).match(/^([^\s()\\]{0,16})\(/);
      if (delimiter) {
        const marker = ")" + delimiter[1] + '"';
        const close = source.indexOf(marker, i + 3 + delimiter[1].length);
        const end = close < 0 ? source.length : close + marker.length;
        mask(i, end); i = end; continue;
      }
    }
    const quote = source[i];
    if (quote === '"' || quote === "'") {
      const triple = (language === "python" || language === "java") && source.startsWith(quote.repeat(3), i);
      const marker = triple ? quote.repeat(3) : quote;
      let end = i + marker.length;
      while (end < source.length) {
        if (source[end] === "\\") { end = Math.min(source.length, end + 2); continue; }
        if (source.startsWith(marker, end)) { end += marker.length; break; }
        end += 1;
      }
      mask(i, end); i = end; continue;
    }
    i += 1;
  }
  return chars.join("");
}

function parsePythonSyntax(source: string): SyntaxNode[] {
  const nodes: SyntaxNode[] = [syntaxNode("python", 1, "program", "PYTHON program")];
  const stack: Array<{ indent: number; id: string }> = [{ indent: -1, id: "program" }];
  maskedSource(source, "python").split(/\r\n|\r|\n/).forEach((text, index) => {
    const line = index + 1;
    const trimmed = text.trim();
    if (!trimmed || trimmed.startsWith("#")) return;
    const indent = text.length - text.trimStart().length;
    while (stack.length > 1 && indent <= stack.at(-1)!.indent) stack.pop();
    const parentId = stack.at(-1)!.id;
    const add = (kind: SyntaxNode["kind"], label: string, nest = false) => {
      const node = syntaxNode("python", line, kind, label, parentId);
      node.sourceSpan = { startLine: line, startColumn: indent + 1, endLine: line, endColumn: text.trimEnd().length + 1 };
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
  const lines = maskedSource(source, language).split(/\r\n|\r|\n/);
  let parentId = "program";
  lines.forEach((text, index) => {
    const line = index + 1;
    const trimmed = text.trim();
    if (!trimmed || trimmed.startsWith("#")) return;
    const add = (kind: SyntaxNode["kind"], label: string) => {
      const node = syntaxNode(language, line, kind, label, parentId);
      node.sourceSpan = { startLine: line, startColumn: text.length - text.trimStart().length + 1, endLine: line, endColumn: text.trimEnd().length + 1 };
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

/** A bounded lexical syntax overview, not an AST or syntax validator.
 * Recognition does not prove that a program compiles or any branch executes. */
export function buildSyntaxMap(source: string, language: VisualLanguage): SyntaxNode[] {
  const bounded = source.slice(0, MAX_SOURCE);
  if (language === "python") return parsePythonSyntax(bounded);
  return parseCLikeSyntax(bounded, language);
}

function parseNumbers(value: string): number[] | null {
  // A safe, bounded integer teaching example only. Never drop expressions or
  // truncate an initializer, which would change the inferred array length.
  const parts = value.split(",").map(item => item.trim());
  if (!parts.length || parts.length > 20 || parts.some(item => !/^-?(?:0|[1-9]\d*)$/.test(item))) return null;
  const values = parts.map(Number);
  return values.every(item => Number.isSafeInteger(item) && item >= -32767 && item <= 32767) ? values : null;
}

function detectUnbalancedBraces(source: string, language: VisualLanguage): VisualFrame | null {
  if (language === "python") return null;
  const code = maskedSource(source, language);
  let depth = 0;
  for (let index = 0; index < code.length; index += 1) {
    if (code[index] === "{") depth += 1;
    if (code[index] === "}") depth -= 1;
    if (depth < 0) {
      return frame("unbalanced-brace", lineOf(source, index), "Unexpected closing brace", "The lexical lens found a closing brace without a matching opening brace. Compile for authoritative diagnostics.", {}, { kind: "error" });
    }
  }
  if (depth > 0) {
    return frame("unbalanced-brace", undefined, "A block is still open", "The lexical lens found an unmatched opening brace. Compile for authoritative diagnostics.", {}, { kind: "warning" });
  }
  return null;
}

function buildArrayLoopTrace(request: CompilerVisualRequest, source: string, codeHash: string): CompilerVisualTrace | null {
  if (request.language === "python") return null;
  const code = maskedSource(source, request.language);
  // Recognize a deliberately narrow teaching shape: integer array, optional
  // literal bound declaration, monotonic +1 loop, one direct output read.
  // It is a conditional static model, not a statement about runtime behavior.
  const declaration = code.match(/\bint\s+([A-Za-z_]\w*)\s*\[\s*(\d*)\s*\]\s*=\s*\{([^{}]*)\}\s*;/);
  if (!declaration) return null;
  const values = parseNumbers(declaration[3]);
  if (!values || (declaration[2] && (request.language === "java" || Number(declaration[2]) !== values.length))) return null;
  const arrayName = declaration[1];
  const afterDeclaration = (declaration.index ?? 0) + declaration[0].length;
  const rest = code.slice(afterDeclaration);
  const loop = rest.match(/^\s*(?:(?:int\s+([A-Za-z_]\w*)\s*=\s*(0|[1-9]\d*)\s*;)\s*)?(for\s*\(\s*int\s+([A-Za-z_]\w*)\s*=\s*(0|[1-9]\d*)\s*;\s*\4\s*(<=|<)\s*([A-Za-z_]\w*|0|[1-9]\d*)\s*;\s*(?:\4\s*\+\+|\+\+\s*\4|\4\s*\+=\s*1)\s*\))/);
  if (!loop) return null;
  const [, boundName, boundValue, header, indexName, initial, operator, boundToken] = loop;
  if (arrayName === indexName || boundName === indexName || boundName === arrayName) return null;
  const start = Number(initial);
  const bound = /^\d+$/.test(boundToken) ? Number(boundToken) : (boundToken === boundName ? Number(boundValue) : NaN);
  if (!Number.isSafeInteger(start) || !Number.isSafeInteger(bound) || start > 32767 || bound > 32767) return null;

  const bodyOffset = afterDeclaration + loop[0].length;
  const body = code.slice(bodyOffset);
  const access = arrayName + "\\s*\\[\\s*" + indexName + "\\s*\\]";
  const statement = request.language === "cpp"
    ? "(?:std::)?cout\\s*<<\\s*" + access + "(?:\\s*<<\\s*(?:std::)?endl)?\\s*;"
    : request.language === "java"
      ? "System\\.out\\.println\\s*\\(\\s*" + access + "\\s*\\)\\s*;"
      : "printf\\s*\\(\\s*,\\s*" + access + "\\s*\\)\\s*;";
  const bodyMatch = body.match(new RegExp("^\\s*(?:\\{\\s*(" + statement + ")\\s*\\}|(" + statement + "))"));
  if (!bodyMatch) return null;
  const accessMatch = bodyMatch[0].match(new RegExp(access));
  if (!accessMatch) return null;
  const loopOffset = afterDeclaration + loop[0].indexOf(header);
  const loopLine = lineOf(source, loopOffset);
  const allocationLine = lineOf(source, declaration.index ?? 0);
  const accessLine = lineOf(source, bodyOffset + (accessMatch.index ?? 0));
  const frames: VisualFrame[] = [
    frame("array-declared", allocationLine, "Model allocation", "If this declaration is reached, the initializer contains " + values.length + " cells. This static teaching model assumes unchanged values and the displayed loop is entered.", { [arrayName]: values.length + " cells" }, { array: { name: arrayName, values }, event: event("array-declared", "allocation", allocationLine, "Model allocation", { cells: values.length }) }),
    frame("loop-check", loopLine, "Model loop condition", "The modeled index begins at " + start + " and is checked with " + operator + " " + bound + ".", { [indexName]: start, bound }, { array: { name: arrayName, values }, event: event("loop-check", "loop-check", loopLine, "Model loop check", { [indexName]: start, bound }) }),
  ];
  let invalidIndex: number | undefined;
  for (let index = start; operator === "<=" ? index <= bound : index < bound; index += 1) {
    if (index >= values.length) {
      invalidIndex = index;
      frames.push(frame("array-oob-" + index, accessLine, "Modeled memory boundary crossed", indexName + " = " + index + " satisfies the loop condition, but " + arrayName + "[" + index + "] lies outside the modeled " + values.length + "-cell array.", { [indexName]: index, [arrayName]: "out of bounds" }, { array: { name: arrayName, values, activeIndex: index }, kind: "error", event: event("array-oob-" + index, "diagnostic", accessLine, "Model detects invalid index", { [indexName]: index }) }));
      break;
    }
    frames.push(frame("array-read-" + index, accessLine, "Model read " + arrayName + "[" + index + "]", "Under the stated assumptions this cell contains " + values[index] + ".", { [indexName]: index, value: values[index] }, { array: { name: arrayName, values, activeIndex: index }, event: event("array-read-" + index, "memory-read", accessLine, "Model read", { [indexName]: index, value: values[index] }) }));
  }
  // Changing <= to < is a repair only when the upper bound is exactly the
  // extent. Replace the exact comparison in the original source, never a
  // matching comment/string or an unrelated expression.
  const hasBoundaryRisk = invalidIndex !== undefined;
  const compareOffset = loopOffset + header.indexOf("<=");
  const suggestion = hasBoundaryRisk && operator === "<=" && bound === values.length
    ? { title: "Use the exclusive upper bound", detail: "The modeled valid indices stop at " + (values.length - 1) + ". Compile and test the proposed change.", code: source.slice(0, compareOffset) + "<" + source.slice(compareOffset + 2) }
    : undefined;
  if (!hasBoundaryRisk) frames.push(frame("model-complete", loopLine, "Modeled accesses stay in bounds", "The bounded model has no invalid access under its stated assumptions. Run the actual program to verify its behavior.", {}, { array: { name: arrayName, values }, kind: "complete", event: event("model-complete", "complete", loopLine, "Static model complete") }));
  const causalChain: CausalLink[] = hasBoundaryRisk ? [
    { id: "cause-allocation", title: "The array has a fixed boundary", detail: arrayName + " has " + values.length + " modeled cells.", line: allocationLine, evidence: "static-analysis" },
    { id: "cause-bound", title: "The loop admits the boundary value", detail: indexName + " " + operator + " " + bound + " permits index " + invalidIndex + " in the model.", line: loopLine, dependsOn: "cause-allocation", evidence: "static-analysis" },
    { id: "cause-access", title: "The access consumes the invalid index", detail: arrayName + "[" + invalidIndex + "] is the first modeled invalid access, not an observed runtime failure.", line: accessLine, dependsOn: "cause-bound", evidence: "static-analysis" },
  ] : [];
  return { version: "bountyforge-visual-v1", runId: request.runId ?? "visual-" + codeHash, language: request.language, codeHash, evidence: "static-analysis", complete: true, frames, diagnostics: hasBoundaryRisk ? ["The loop condition may permit an access past the last valid index in the static teaching model."] : [], events: frames.flatMap(item => item.event ? [item.event] : []), syntaxNodes: buildSyntaxMap(source, request.language), causalChain, suggestion };
}

function buildCausalRiskTrace(request: CompilerVisualRequest, source: string, codeHash: string): CompilerVisualTrace | null {
  const syntaxNodes = buildSyntaxMap(source, request.language);
  const code = maskedSource(source, request.language);
  const candidates: Array<{
    id: string;
    match: RegExpMatchArray;
    title: string;
    detail: string;
    diagnostic: string;
    kind: "warning" | "error";
  }> = [];
  const division = code.match(/(?:\/|%)\s*0(?![\w.])/m);
  if (division) candidates.push({
    id: "division-by-zero",
    match: division,
    title: "A possible zero divisor is visible",
    detail: "A literal zero divisor appears in this expression. The actual consequence depends on language, operand types and whether the path executes.",
    diagnostic: "Static analysis found division or remainder by zero on a visible code path.",
    kind: "warning",
  });
  const infiniteLoop = request.language === "python"
    ? code.match(/\bwhile\s+True\s*:/m)
    : code.match(/\bwhile\s*\(\s*(?:true|1)\s*\)/m);
  if (infiniteLoop && !/\bbreak\b/.test(code.slice((infiniteLoop.index ?? 0)))) candidates.push({
    id: "unbounded-loop",
    match: infiniteLoop,
    title: "The loop has no visible exit",
    detail: "The condition is always true and this static lens found no break after the loop starts. The program may run until its time limit.",
    diagnostic: "Static analysis found a potentially unbounded loop.",
    kind: "warning",
  });
  let nullAccess = request.language === "python"
    ? code.match(/\bNone\s*\./m)
    : code.match(/\bnull\s*(?:\.|->)/m);
  if (!nullAccess) {
    const nullAssignment = code.match(/\b([A-Za-z_]\w*)\s*=\s*(?:null|None)\b/m);
    if (nullAssignment) {
      const escapedName = nullAssignment[1].replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
      const after = (nullAssignment.index ?? 0) + nullAssignment[0].length;
      nullAccess = code.slice(after).match(new RegExp(`\\b${escapedName}\\s*(?:\\.|->)`, "m"));
      if (nullAccess?.index !== undefined) nullAccess.index += after;
    }
  }
  if (nullAccess) candidates.push({
    id: "null-access",
    match: nullAccess,
    title: "Possible null-like receiver",
    detail: "The lexical lens found a null-like literal or prior assignment. It does not establish whether the receiver remains null at this access.",
    diagnostic: "Static analysis found a member access on a null-like literal.",
    kind: "warning",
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
      // Independent lexical risks do not establish causality between them.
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
  const source = request.source;
  const codeHash = compilerVisualCodeHash(source);
  const runId = request.runId ?? `visual-${codeHash}`;
  if (source.length > MAX_SOURCE) {
    return { version: "bountyforge-visual-v1", runId, language: request.language, codeHash, evidence: "static-analysis", complete: false,
      frames: [frame("source-limit", undefined, "Visual analysis unavailable", "The source exceeds the visual analysis limit. No partial-source state is inferred.", {}, { kind: "warning" })],
      diagnostics: ["Source exceeds visual analysis limit."], events: [], syntaxNodes: [], causalChain: [] };
  }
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
    evidence: "static-analysis", complete: false,
    frames: [frame("no-supported-lens", undefined, "Code lens ready", "Run the program for authoritative output. No supported static execution model was recognized for this draft; the syntax overview is lexical only.", {}, { kind: "complete", event: event("no-supported-lens", "complete", undefined, "Lens ready") })],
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
