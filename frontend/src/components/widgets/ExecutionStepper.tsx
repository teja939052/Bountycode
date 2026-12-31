import { useId, useState } from "react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";

type Instruction = Record<string, unknown>;
type Props = {
  skillId?: string;
  program?: Instruction[];
  parameters?: Record<string, unknown>;
  view?: Record<string, unknown> | null;
  busy?: boolean;
  allowPrediction?: boolean;
  onAction?: (action: string, payload: Record<string, unknown>) => void;
  onComplete?: (correct: boolean) => void;
};

function object(value: unknown): value is Record<string, unknown> {
  return value !== null && typeof value === "object" && !Array.isArray(value);
}
function operand(value: unknown): unknown {
  return typeof value === "string" ? {kind:"variable",name:value} : typeof value === "number" ? {kind:"literal",value} : value;
}
function expression(value: unknown): string {
  if (!object(value)) return "?";
  if (value.kind === "literal") return JSON.stringify(value.value) ?? "?";
  if (value.kind === "variable") return String(value.name);
  if (value.kind === "arithmetic") return `(${expression(operand(value.left))} ${value.op} ${expression(operand(value.right))})`;
  if (value.kind === "binary" || value.kind === "binary_op") return `(${expression(value.left)} ${value.operator} ${expression(value.right)})`;
  return "?";
}
function supportedExpr(value: unknown): boolean {
  if (!object(value)) return false;
  if (value.kind === "literal") return typeof value.value === "number" && Number.isFinite(value.value);
  if (value.kind === "variable") return typeof value.name === "string";
  if (value.kind === "arithmetic") return supportedExpr({kind:"binary",operator:value.op,left:operand(value.left),right:operand(value.right)});
  return (value.kind === "binary" || value.kind === "binary_op") && ["+", "-", "*", "/", "%", "==", "!=", "<", ">", "<=", ">="].includes(String(value.operator)) &&
    supportedExpr(value.left) && supportedExpr(value.right);
}
export function supportsProgrammingTrace(program: unknown): program is Instruction[] {
  return Array.isArray(program) && program.length > 0 && program.length <= 100 &&
    program.every(line => object(line) && ((line.op === "halt") || (line.op === "branch" && supportedExpr(line.condition) && [line.if_true,line.if_false].every(t => Number.isInteger(t) && Number(t) >= 0 && Number(t) < program.length)) || (line.op === "while" && supportedExpr(line.condition) && Number.isInteger(line.exit_line) && Number(line.exit_line) >= 0 && Number(line.exit_line) <= program.length) || (line.op === "jump" && Number.isInteger(line.target) && Number(line.target) >= 0 && Number(line.target) <= program.length) || (line.op === "if" && supportedExpr(line.condition) && [line.then_line,line.else_line].every(t => Number.isInteger(t) && Number(t) >= 0 && Number(t) <= program.length)) || (line.op === "assign" && typeof line.variable === "string" && supportedExpr(line.expression)) ||
      (line.op === "print" && (typeof line.variable === "string" || supportedExpr(line.expression)))));
}
function format(line: Instruction): string {
  if (line.op === "assign") return `${line.variable} = ${expression(line.expression)}`;
  if (line.op === "print") return `print(${line.variable ?? expression(line.expression)})`;
  if (line.op === "halt") return "halt";
  if (line.op === "branch") return `if ${expression(line.condition)} → ${Number(line.if_true)+1}, else → ${Number(line.if_false)+1}`;
  if (line.op === "while" || line.op === "if") return `${line.op} ${expression(line.condition)}:`;
  if (line.op === "jump") return `jump to instruction ${Number(line.target) + 1}`;
  return String(line.op ?? "unsupported instruction");
}

/** Displays only server-owned simulation snapshots. Never fabricates output or starts a second session. */
export default function ExecutionStepper({ program, parameters, view, busy = false, allowPrediction = true, onAction }: Props) {
  const authored = program ?? parameters?.program;
  const safeProgram = Array.isArray(authored) && authored.every(object) ? authored : [];
  const supported = supportsProgrammingTrace(authored);
  const line = typeof view?.current_line === "number" && Number.isInteger(view.current_line) && view.current_line >= 0 && view.current_line <= safeProgram.length ? view.current_line : null;
  const variables = object(view?.variables) ? view.variables : null;
  const output = Array.isArray(view?.output) && view.output.every(v => typeof v === "string") ? view.output : null;
  const completed = view?.completed === true;
  const traceError = typeof view?.error === "string" ? view.error : "";
  const connected = supported && !!onAction;
  const id = useId();
  const [prediction, setPrediction] = useState("");
  return (
    <Card hover={false} className="space-y-4 !p-4 sm:!p-6">
      <div>
        <h3 className="text-lg font-semibold">Execution notebook</h3>
        <p className="text-sm text-text-secondary">Teaching simulation, not compiler execution. Code, variables and output share one server snapshot.</p>
      </div>
      {!supported && <p role="status" className="rounded-lg border border-border p-3 text-sm">This program uses instructions the current simulation engine cannot verify. Execution is unavailable; the source is shown for reference.</p>}
      {supported && !connected && <p role="status" className="rounded-lg border border-border p-3 text-sm">A verified lesson session is required to step through this model. No execution output is available.</p>}
      <div className="grid gap-4 md:grid-cols-2">
        <section aria-label="Program instructions" className="min-w-0 rounded-xl border border-border p-3">
          <h4 className="font-semibold mb-2">Code</h4>
          {safeProgram.length ? <ol className="space-y-1">
            {safeProgram.map((instruction, index) => <li key={index} aria-current={line === index ? "step" : undefined} className={`rounded p-2 break-words font-mono text-sm ${line === index ? "border-l-4 border-blue-700 bg-blue-50 text-slate-900" : ""}`}>
              <span className="mr-2 text-text-secondary">{index + 1}.</span>{format(instruction)}
              {line === index && <span className="block font-sans text-xs font-semibold">Next instruction</span>}
            </li>)}
          </ol> : <p className="text-sm text-text-secondary">No structured program supplied.</p>}
        </section>
        <div className="min-w-0 space-y-3">
          <section aria-label="Variables" className="rounded-xl border border-border p-3">
            <h4 className="font-semibold mb-2">Variables</h4>
            {variables ? Object.keys(variables).length ? <dl className="grid gap-2">
              {Object.entries(variables).map(([name, value]) => <div key={name} className="flex flex-wrap justify-between gap-2 rounded-lg bg-surface-elevated p-2"><dt className="font-mono break-all">{name}</dt><dd className="font-mono break-all">{JSON.stringify(value)}</dd></div>)}
            </dl> : <p className="text-sm">No variables yet.</p> : <p className="text-sm">Awaiting server state.</p>}
          </section>
          <section aria-label="Simulation output" className="rounded-xl border border-border p-3">
            <h4 className="font-semibold mb-2">Output</h4>
            <pre className="text-sm whitespace-pre-wrap break-words">{output ? output.length ? output.join("\n") : "No output yet." : "Awaiting server state."}</pre>
          </section>
        </div>
      </div>
      <p role="status" className="text-sm">{traceError || (completed ? "Trace finished. This is formative exploration only." : line === null ? "No server frame loaded." : `Frame ${String(view?.frame ?? line)} · next instruction ${line + 1}.`)}</p>
      <div className="flex flex-wrap gap-2">
        <Button variant="outline" disabled={!connected || busy || line === null || Number(view?.frame ?? line) === 0} onClick={() => onAction?.("step_backward", {})}>Step back</Button>
        <Button disabled={!connected || busy || completed || !!traceError} onClick={() => onAction?.("step_forward", {})}>Step forward</Button>
        <Button variant="ghost" disabled={!connected || busy} onClick={() => onAction?.("reset", {})}>Reset simulation</Button>
      </div>
      {connected && allowPrediction && <form className="space-y-2" onSubmit={e => { e.preventDefault(); if (prediction.trim() && !busy) onAction?.("predict_variable", { predicted_value: prediction.trim() }); }}>
        <label className="block text-sm font-medium" htmlFor={id}>Enter your prediction for the authored question</label>
        <div className="flex flex-wrap gap-2">
          <input className="flex-1 min-w-0 rounded-lg border border-border bg-surface p-2" id={id} value={prediction} onChange={e => setPrediction(e.target.value)} disabled={busy} />
          <Button type="submit" disabled={busy || !prediction.trim()}>Submit prediction</Button>
        </div>
      </form>}
    </Card>
  );
}
