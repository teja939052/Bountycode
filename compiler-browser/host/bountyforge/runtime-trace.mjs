const TRACE_LIMIT = 256;
const PAYLOAD_LIMIT = 240;
const TRACE_MARKER = "__BF_TRACE_V1__";

const primitiveType = /(?:const\s+)?(?:(?:unsigned|signed)\s+)?(?:char|short|int|long|float|double|bool|size_t)/;
const javaPrimitiveType = /(?:final\s+)?(?:byte|short|int|long|float|double|boolean|char)/;

function markerField(value) {
  return String(value).replace(/[|\r\n]/g, " ").slice(0, PAYLOAD_LIMIT);
}

function nativeTracePrelude(language) {
  return `#include <stdio.h>\n#include <stdlib.h>\n#include <stddef.h>\n` +
    `static void __bf_trace_line(int line, const char* label) { fprintf(stderr, "${TRACE_MARKER}|operation|%d|%s|\\n", line, label); }\n` +
    `static void __bf_trace_num(const char* name, int line, long double value) { fprintf(stderr, "${TRACE_MARKER}|variable-write|%d|%s|%.17Lg\\n", line, name, value); }\n` +
    `static void __bf_trace_call(int line, const char* name) { fprintf(stderr, "${TRACE_MARKER}|call|%d|%s|\\n", line, name); }\n` +
    `#line 1 "main.${language}"\n`;
}

function javaTracePrelude() {
  return `
  static void __bf_trace_line(int line, String label) {
    System.err.println("${TRACE_MARKER}|operation|" + line + "|" + label + "|");
  }
  static void __bf_trace_num(String name, int line, Object value) {
    System.err.println("${TRACE_MARKER}|variable-write|" + line + "|" + name + "|" + String.valueOf(value));
  }
  static void __bf_trace_alloc(int line, String type) {
    System.err.println("${TRACE_MARKER}|allocation|" + line + "|" + type + "|success");
  }
  static void __bf_trace_call(int line, String name) {
    System.err.println("${TRACE_MARKER}|call|" + line + "|" + name + "|");
  }
`;
}

function isCommentOrPreprocessor(line) {
  const trimmed = line.trim();
  return !trimmed || trimmed.startsWith("//") || trimmed.startsWith("/*") || trimmed.startsWith("*") || trimmed.startsWith("#");
}

function instrumentNativeLine(line, lineNumber, language, variables) {
  if (isCommentOrPreprocessor(line) || line.includes(TRACE_MARKER) || line.includes("__bf_trace_")) return null;
  const trimmed = line.trim();
  const functionMatch = trimmed.match(/^(?:[A-Za-z_][\w:<>*&]*\s+)+([A-Za-z_]\w*)\s*\([^;]*\)\s*\{\s*$/);
  if (functionMatch && !/^(?:if|for|while|switch|catch)\b/.test(trimmed)) return `__bf_trace_call(${lineNumber}, "${functionMatch[1]}");`;
  if (/^\s*(?:for|while|if|else\s+if|else|switch|case|default)\b/.test(trimmed) || /\breturn\b/.test(trimmed)) {
    return `__bf_trace_line(${lineNumber}, "${/\breturn\b/.test(trimmed) ? "return" : "control"}");`;
  }
  const declaration = trimmed.match(new RegExp(`^${primitiveType.source}\\s+([A-Za-z_]\\w*)\\s*=\\s*([^;]+);\\s*(?://.*)?$`));
  if (declaration && !trimmed.includes("(") && !trimmed.includes("[")) {
    variables.add(declaration[1]);
    return `__bf_trace_num("${declaration[1]}", ${lineNumber}, (long double)${declaration[1]});`;
  }
  const assignment = trimmed.match(/^([A-Za-z_]\w*)\s*(?:\+=|-=|\*=|\/=|%=|=)\s*[^;]+;\s*(?:\/\/.*)?$/);
  if (assignment && variables.has(assignment[1]) && !trimmed.includes("==")) {
    return `__bf_trace_num("${assignment[1]}", ${lineNumber}, (long double)${assignment[1]});`;
  }
  if (/\b(?:malloc|calloc|realloc)\s*\(|\bnew\s+/.test(trimmed)) {
    return `__bf_trace_line(${lineNumber}, "allocation");`;
  }
  if (/\b(?:printf|puts|cout|System\.out)\b/.test(trimmed)) {
    return `__bf_trace_line(${lineNumber}, "output");`;
  }
  return null;
}

function instrumentJavaLine(line, lineNumber, variables) {
  if (isCommentOrPreprocessor(line) || line.includes(TRACE_MARKER) || line.includes("__bf_trace_")) return null;
  const trimmed = line.trim();
  const functionMatch = trimmed.match(/^(?:(?:public|private|protected|static|final|synchronized|abstract)\s+)*(?:[A-Za-z_$][\w$.[\]]*\s+)+([A-Za-z_$][\w$]*)\s*\([^;]*\)\s*\{\s*$/);
  if (functionMatch && !/^(?:if|for|while|switch|catch)\b/.test(trimmed)) return `__bf_trace_call(${lineNumber}, "${functionMatch[1]}");`;
  const declaration = trimmed.match(new RegExp(`^${javaPrimitiveType.source}\\s+([A-Za-z_]\\w*)\\s*=\\s*([^;]+);\\s*(?://.*)?$`));
  if (declaration && !trimmed.includes("(")) {
    variables.add(declaration[1]);
    return `__bf_trace_num("${declaration[1]}", ${lineNumber}, ${declaration[1]});`;
  }
  const assignment = trimmed.match(/^([A-Za-z_]\w*)\s*(?:\+=|-=|\*=|\/=|%=|=)\s*[^;]+;\s*(?:\/\/.*)?$/);
  if (assignment && variables.has(assignment[1]) && !trimmed.includes("==")) {
    return `__bf_trace_num("${assignment[1]}", ${lineNumber}, ${assignment[1]});`;
  }
  if (/\bnew\s+[A-Za-z_$][\w$.[\]]*/.test(trimmed)) {
    const type = trimmed.match(/\bnew\s+([A-Za-z_$][\w$.[\]]*)/)?.[1] || "object";
    return `__bf_trace_alloc(${lineNumber}, "${type}");`;
  }
  if (/^\s*(?:for|while|if|else\s+if|else|switch|case|default)\b/.test(trimmed) || /\breturn\b/.test(trimmed)) {
    return `__bf_trace_line(${lineNumber}, "${/\breturn\b/.test(trimmed) ? "return" : "control"}");`;
  }
  if (/\bSystem\.(?:out|err)\b/.test(trimmed)) return `__bf_trace_line(${lineNumber}, "output");`;
  return null;
}

// A lexical append is only safe for a tightly bounded, single-main,
// straight-line grammar. Any other source runs unchanged. This is NOT an
// AST/parser claim. In particular, never inject between a control header and
// an unbraced body, into comments/macros, or into unrelated lexical scopes.
function safeTraceSource(language, source) {
  if (source.includes("__bf_trace_") || source.includes(TRACE_MARKER) || source.length > 120000 ||
      /\/\*|\/\/|\\\r?\n/.test(source)) return false;
  const lines=source.split(/\r?\n/).map(line=>line.trim()).filter(Boolean);
  if(lines.length>128)return false;
  const java=language==="java",cpp=language==="cpp",headers=new Set();
  let start=0,end=lines.length-1;
  if(java){
    if(!/^public class Main\s*\{$/.test(lines[0]||"")||
       !/^public static void main\(String\[\]\s+[A-Za-z_$][\w$]*\)\s*\{$/.test(lines[1]||"")||
       lines[end]!=="}"||lines[end-1]!=="}")return false;
    start=2;end--;
  }else{
    while(lines[start]?.startsWith("#")){
      const include=lines[start].match(/^#include\s*<(stdio\.h|cstdio|iostream)>$/);
      if(!include||(language==="c"&&include[1]!=="stdio.h"))return false;
      headers.add(include[1]);start++;
    }
    if(!/^int main\s*\(\s*(?:void)?\s*\)\s*\{$/.test(lines[start++]||"")||lines[end]!=="}")return false;
  }
  const integers=new Map(),arrays=new Set();
  const literal=text=>/^[+-]?(?:0|[1-9]\d{0,5})$/.test(text)&&Math.abs(Number(text))<=100000?Number(text):null;
  const identifier="[A-Za-z_]\\w*";
  const known=name=>integers.has(name);
  for(let i=start;i<end;i++){
    const line=lines[i];
    const declaration=line.match(new RegExp("^int\\s+("+identifier+")\\s*=\\s*([+-]?\\d+)\\s*;$"));
    if(declaration){
      const [,name,text]=declaration,x=literal(text);
      if(x===null||known(name)||arrays.has(name)||name.startsWith("__bf_"))return false;
      integers.set(name,x);continue;
    }
    if(java){
      const array=line.match(new RegExp("^int\\[\\]\\s+("+identifier+")\\s*=\\s*new int\\[(\\d{1,2})\\];$"));
      if(array){
        if(known(array[1])||arrays.has(array[1])||array[1].startsWith("__bf_")||Number(array[2])>32)return false;
        arrays.add(array[1]);continue;
      }
    }
    const assignment=line.match(new RegExp("^("+identifier+")\\s*(=|\\+=|-=|\\*=)\\s*([+-]?\\d+)\\s*;$"));
    if(assignment){
      const [,name,op,text]=assignment,x=literal(text),old=integers.get(name);
      if(x===null||old===undefined)return false;
      const next=op==="="?x:op==="+="?old+x:op==="-="?old-x:old*x;
      if(!Number.isSafeInteger(next)||next< -2147483648||next>2147483647)return false;
      integers.set(name,next);continue;
    }
    if(java){
      const print=line.match(/^System\.out\.println\(([A-Za-z_]\w*)\);$/);
      if(print&&known(print[1]))continue;
      if(line==="return;"&&i===end-1)continue;
    }else{
      const print=line.match(/^(?:std::)?printf\("%d(?:\\n)?",\s*([A-Za-z_]\w*)\);$/);
      if(print&&known(print[1])&&(headers.has("stdio.h")||(cpp&&headers.has("cstdio"))))continue;
      const cout=line.match(/^std::cout\s*<<\s*([A-Za-z_]\w*)\s*<<\s*"\\n"\s*;$/);
      if(cpp&&cout&&known(cout[1])&&headers.has("iostream"))continue;
      if(/^return\s+0\s*;$/.test(line)&&i===end-1)continue;
    }
    return false;
  }
  return true;
}

/**
 * Instrument only simple, source-preserving primitive statements. The
 * returned source is practice-only and never used for grading. Every emitted
 * value comes from the running program; unsupported statements simply remain
 * without a visual event.
 */
export function instrumentSource(language, source) {
  if ((language !== "c" && language !== "cpp" && language !== "java") || source.includes(TRACE_MARKER) || source.length > 120000) {
    return { source, instrumented: false, supported: [], unsupported: ["source"] };
  }
  if(!safeTraceSource(language,source))return {source,instrumented:false,supported:[],unsupported:["outside-safe-straight-line-subset"]};
  const lines = source.split("\n");
  const variables = new Set();
  const supported = [];
  const output = [];
  if (language === "java") {
    const classIndex = source.search(/\bclass\s+Main\b/);
    const open = classIndex < 0 ? -1 : source.indexOf("{", classIndex);
    if (open < 0) return { source, instrumented: false, supported: [], unsupported: ["java-class"] };
    for (let lineIndex = 0; lineIndex < lines.length; lineIndex += 1) {
      const line = lines[lineIndex];
      const lineNumber = lineIndex + 1;
      const marker = instrumentJavaLine(line, lineNumber, variables);
      const before=marker&&/^\s*return\b/.test(line);
      if(before)output.push(marker);
      output.push(line);
      if (marker) { if(!before)output.push(marker); supported.push(lineNumber); }
    }
    const rewritten = output.join("\n");
    const rewrittenOpen = rewritten.search(/\bclass\s+Main\b/) >= 0 ? rewritten.indexOf("{", rewritten.search(/\bclass\s+Main\b/)) : -1;
    const close = rewritten.lastIndexOf("}");
    if (rewrittenOpen < 0 || close <= rewrittenOpen) return { source, instrumented: false, supported: [], unsupported: ["java-class"] };
    const helper = javaTracePrelude();
    const result = rewritten.slice(0, close) + helper + rewritten.slice(close);
    return { source: supported.length ? result : source, instrumented: supported.length > 0, supported, unsupported: supported.length ? [] : ["java-statements"] };
  }
  for (let index = 0; index < lines.length; index += 1) {
    const lineNumber = index + 1;
    const line = lines[index];
    const marker = instrumentNativeLine(line, lineNumber, language, variables);
    const before=marker&&/^\s*return\b/.test(line);
    if(before)output.push(marker);
    output.push(`#line ${lineNumber} "main.${language}"`);
    output.push(line);
    if (marker) { if(!before)output.push(marker); supported.push(lineNumber); }
  }
  return { source: supported.length ? nativeTracePrelude(language) + output.join("\n") : source, instrumented: supported.length > 0, supported, unsupported: supported.length ? [] : ["native-statements"] };
}

function parseMarkerLine(line, language, index) {
  if (!line.startsWith(`${TRACE_MARKER}|`)) return null;
  const fields = line.split("|");
  const kind = fields[1];
  const lineNumber = Number(fields[2]);
  if (!Number.isInteger(lineNumber) || lineNumber < 1 || !["call", "operation", "variable-write", "allocation"].includes(kind)) return null;
  const id = `runtime-${language}-instrumented-${index}`;
  if (kind === "variable-write" && fields[3] && fields[4] !== undefined) {
    const numeric = Number(fields[4]);
    return { id, kind, line: lineNumber, label: `Observed ${fields[3]}`, evidence: "runtime-trace", payload: { name: fields[3].slice(0, 80), value: Number.isFinite(numeric) ? numeric : fields[4].slice(0, PAYLOAD_LIMIT) } };
  }
  if (kind === "allocation") {
    const size = Number(fields[3]);
    return { id, kind, line: lineNumber, label: `Observed allocation${fields[4] ? ` (${fields[4]})` : ""}`, evidence: "runtime-trace", payload: { ...(Number.isFinite(size)&&size>=0?{size}:{type:String(fields[3]??"object").slice(0,80)}), value: fields[4]?.slice(0, PAYLOAD_LIMIT) || "success" } };
  }
  return { id, kind: kind === "call" ? "call" : "operation", line: lineNumber, label: `Observed ${fields[3] || "operation"}`.slice(0, 180), evidence: "runtime-trace" };
}

export function instrumentedRuntimeTrace({ language, stdout = "", stderr = "", exitCode = 0, executionMs = 0, truncated = false, instrumented = false }) {
  if(!instrumented)return {trace:terminalRuntimeTrace({language,stdout,stderr,exitCode,executionMs,truncated}),stderr:String(stderr)};
  const events = [];
  const clean = [];
  let markerIndex = 0;
  for (const line of String(stderr).split(/(?<=\n)/)) {
    const withoutNewline = line.replace(/\r?\n$/, "");
    const parsed = parseMarkerLine(withoutNewline, language, markerIndex++);
    if (parsed) events.push(parsed); else clean.push(line);
  }
  const terminal = terminalRuntimeTrace({ language, stdout, stderr: clean.join(""), exitCode, executionMs, truncated });
  const merged = [...events, ...terminal.events.map((item, index) => ({ ...item, id: `${item.id}-${index}` }))];
  const clipped=terminal.truncated || merged.length>TRACE_LIMIT;
  return { trace: { ...terminal, complete:!clipped, truncated:clipped, events: merged.slice(0,TRACE_LIMIT) }, stderr: clean.join("") };
}

/**
 * Build the smallest honest trace available when an isolated runtime exposes
 * terminal streams but not source-level instrumentation. No source line or
 * variable state is inferred here; those fields remain absent until the
 * language engine can provide them from actual runtime evidence.
 */
export function terminalRuntimeTrace({ language, stdout = "", stderr = "", exitCode = 0, executionMs = 0, truncated = false }) {
  const events = [];
  truncated=Boolean(truncated)||String(stdout).length>PAYLOAD_LIMIT||String(stderr).length>PAYLOAD_LIMIT;
  if (stdout) events.push({
    id: `runtime-${language}-output`,
    kind: "output",
    label: "Program produced stdout",
    evidence: "runtime-trace",
    payload: { value: String(stdout).slice(0, PAYLOAD_LIMIT) },
  });
  if (stderr || exitCode !== 0) events.push({
    id: `runtime-${language}-diagnostic`,
    kind: "diagnostic",
    label: exitCode === 0 ? "Program produced stderr" : `Program exited with status ${exitCode}`,
    evidence: "runtime-trace",
    payload: { message: String(stderr || `exit code ${exitCode}`).slice(0, PAYLOAD_LIMIT) },
  });
  if (events.length < TRACE_LIMIT) events.push({
    id: `runtime-${language}-complete`,
    kind: "complete",
    label: `Execution completed with status ${exitCode}`,
    evidence: "runtime-trace",
    payload: { exit_code: exitCode },
  });
  return {
    version: "bountyforge-runtime-v1",
    evidence: "runtime-trace",
    complete: !truncated,
    truncated: Boolean(truncated),
    events: events.slice(0, TRACE_LIMIT),
    executionMs: Math.max(0, Number(executionMs) || 0),
  };
}
