import type { NormalizedTrace } from "../../../utils/tracePresentation.mjs";
import type { EvidenceKind, EvidenceSubject, EvidenceTrace } from "./EvidenceTraceRenderer";

type CompilerTraceLanguage = "c" | "cpp" | "python" | "java" | string;

const EVIDENCE_KIND: Partial<Record<NormalizedTrace["kind"], EvidenceKind>> = {
  recorded: "runtime",
  observed: "observed",
  static: "static",
};

function subjectFor(trace: NormalizedTrace): EvidenceSubject {
  return trace.steps.some((step) => step.cells.length > 0) ? "variables" : "control-flow";
}

function traceFingerprint(trace: NormalizedTrace, sourceCode?: string): string {
  const identity = JSON.stringify([
    sourceCode ?? "",
    trace.steps.map((step) => [step.line, step.action, step.explanation, step.cells]),
    trace.output,
  ]);
  let hash = 2166136261;
  for (let index = 0; index < identity.length; index += 1) {
    hash ^= identity.charCodeAt(index);
    hash = Math.imul(hash, 16777619);
  }
  return (hash >>> 0).toString(16);
}

/**
 * Converts the canonical compiler response into the existing evidence renderer's
 * contract. Unsupported or illustrative responses return null so they cannot be
 * presented as observed execution.
 */
export function compilerTraceToEvidenceTrace(
  trace: NormalizedTrace,
  language: CompilerTraceLanguage,
  sourceCode?: string,
): EvidenceTrace | null {
  const evidenceKind = EVIDENCE_KIND[trace.kind];
  if (!evidenceKind || trace.steps.length === 0) return null;

  const frames = trace.steps.map((step, index) => ({
    ...(step.line ? { line: step.line } : {}),
    title: step.line ? `Line ${step.line}: ${step.action}` : step.action,
    narration: step.explanation || step.action,
    cells: step.cells.map((cell) => ({ ...cell, active: true })),
    ...(index === trace.steps.length - 1 && trace.output !== null ? { output: trace.output } : {}),
  }));

  return {
    id: `compiler:${language}:${trace.source}:${traceFingerprint(trace, sourceCode)}`,
    title: `${language.toUpperCase()} execution evidence`,
    subject: subjectFor(trace),
    frames,
    evidence: {
      kind: evidenceKind,
      source: trace.source,
      note: trace.message,
    },
    ...(sourceCode ? { sourceCode } : {}),
  };
}
