import { describe, expect, it } from "vitest";
import { normalizeTrace } from "../../../utils/tracePresentation.mjs";
import { compilerTraceToEvidenceTrace } from "./compilerTraceEvidence";

const response = {
  success: true,
  source: "runtime_trace",
  execution_verified: true,
  stdout: "7\n",
  steps: [
    { line: 1, action: "Assign x", explanation: "The runtime assigns x.", variables: { x: 7 } },
    { line: 2, action: "Print x", explanation: "The runtime writes x.", variables: { x: 7 } },
  ],
};

describe("compilerTraceToEvidenceTrace", () => {
  it("maps verified runtime events to the existing variable renderer contract", () => {
    const normalized = normalizeTrace(response, 2);
    const trace = compilerTraceToEvidenceTrace(normalized, "python", "x = 7\nprint(x)");

    expect(trace?.evidence.kind).toBe("runtime");
    expect(trace?.subject).toBe("variables");
    expect(trace?.frames[1].output).toBe("7\n");
    expect(trace?.frames[0].cells[0]).toMatchObject({ label: "x", value: "7", active: true });
    expect(trace?.frames[0].line).toBe(1);
    expect(trace?.sourceCode).toContain("print(x)");
  });

  it("keeps browser observations visibly distinct from verified grading evidence", () => {
    const normalized = normalizeTrace({
      ...response,
      source: "browser_instrumented",
      execution_verified: false,
    }, 2);
    const trace = compilerTraceToEvidenceTrace(normalized, "python");

    expect(trace?.evidence.kind).toBe("observed");
    expect(trace?.evidence.note).toContain("Not tamper-proof");
  });

  it("assigns different identities to different programs with the same step count", () => {
    const normalized = normalizeTrace(response, 2);
    const first = compilerTraceToEvidenceTrace(normalized, "python", "x = 7\\nprint(x)");
    const second = compilerTraceToEvidenceTrace(normalized, "python", "x = 9\\nprint(x)");

    expect(first?.frames).toHaveLength(second?.frames.length);
    expect(first?.id).not.toBe(second?.id);
  });

  it("does not adapt illustrative or unavailable responses", () => {
    expect(compilerTraceToEvidenceTrace(normalizeTrace({ ...response, source: "ai_trace", execution_verified: false }, 2), "python")).toBeNull();
    expect(compilerTraceToEvidenceTrace(normalizeTrace({ success: false, error: "offline" }, 2), "python")).toBeNull();
  });
});
