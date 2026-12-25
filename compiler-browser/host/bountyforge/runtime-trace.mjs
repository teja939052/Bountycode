const TRACE_LIMIT = 256;
const PAYLOAD_LIMIT = 240;

/**
 * Build the smallest honest trace available when an isolated runtime exposes
 * terminal streams but not source-level instrumentation. No source line or
 * variable state is inferred here; those fields remain absent until the
 * language engine can provide them from actual runtime evidence.
 */
export function terminalRuntimeTrace({ language, stdout = "", stderr = "", exitCode = 0, executionMs = 0, truncated = false }) {
  const events = [];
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
