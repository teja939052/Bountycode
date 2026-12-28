import { useRef, useState } from "react";
import CallFrameVisualizer, {
  type CallFrameEvent,
  type RuntimeCallFrame,
} from "./CallFrameVisualizer";

type View = Record<string, unknown>;

export interface ExecutionStepperLabProps {
  parameters?: Record<string, unknown>;
  simulationView?: View | null;
  callFrames?: RuntimeCallFrame[];
  runtimeEvent?: CallFrameEvent | null;
  onAction?: (action: string, payload: Record<string, unknown>) => void | Promise<void>;
  onComplete?: (correct: boolean) => void;
  className?: string;
}

function expression(value: unknown): string {
  if (!value || typeof value !== "object") return "?";
  const e = value as View;
  switch (e.kind) {
    case "literal": return JSON.stringify(e.value) ?? "?";
    case "variable": return String(e.name);
    case "binary": return `(${expression(e.left)} ${String(e.operator)} ${expression(e.right)})`;
    case "array_access": return `${String(e.array)}[${expression(e.index)}]`;
    case "length": return `length(${String(e.array)})`;
    default: return "Unsupported expression";
  }
}

function instruction(value: unknown): string {
  if (!value || typeof value !== "object") return "Unsupported instruction";
  const i = value as View;
  switch (i.op) {
    case "assign": return `${String(i.variable)} = ${expression(i.expression)}`;
    case "array_assign": return `${String(i.array)}[${expression(i.index)}] = ${expression(i.value)}`;
    case "print": return `print(${expression(i.expression)})`;
    case "branch": return `if ${expression(i.condition)} → ${Number(i.if_true) + 1}; else → ${Number(i.if_false) + 1}`;
    case "jump": return `go to line ${Number(i.target) + 1}`;
    case "call": return `${String(i.function || "method")}(${Object.keys((i.arguments as Record<string, unknown>) || {}).join(", ")})`;
    case "return": return `return ${i.expression ? expression(i.expression) : "void"}`;
    case "halt": return "stop";
    default: return "Unsupported instruction";
  }
}

/** The server's bounded teaching IR is the only source of trace values. */
export default function ExecutionStepperLab({
  parameters,
  simulationView,
  callFrames,
  runtimeEvent,
  onAction,
  onComplete,
  className,
}: ExecutionStepperLabProps) {
  const [busy, setBusy] = useState(false);
  const [prediction, setPrediction] = useState<number | null>(null);
  const pending = useRef(false);
  const program = Array.isArray(parameters?.program) ? parameters.program : [];
  const view = simulationView;
  const allowed = Array.isArray(view?.allowed_actions) ? view.allowed_actions : [];
  const predictionOptions = Array.isArray(parameters?.prediction_options)
    ? parameters.prediction_options.filter((option): option is string => typeof option === "string" && Boolean(option.trim()))
    : [];
  const predictionPrompt = typeof parameters?.prediction_prompt === "string" ? parameters.prediction_prompt : "";
  const waitingForPrediction = parameters?.prediction_required === true && predictionPrompt &&
    predictionOptions.length > 1 && prediction === null && view?.step === 0;
  const variables = view?.variables && typeof view.variables === "object" ? Object.entries(view.variables) : [];
  const output = Array.isArray(view?.output) ? view.output : [];
  const event = view?.event && typeof view.event === "object" ? view.event as View : null;
  const changed = Array.isArray(event?.changed) ? event.changed : [];
  const frames = callFrames ?? (Array.isArray(view?.call_frames) ? view.call_frames as RuntimeCallFrame[] : undefined);
  const frameEvent = runtimeEvent ?? (event && typeof event.kind === "string" ? event as CallFrameEvent : null);

  const run = async (action: string) => {
    if (pending.current || !onAction || !allowed.includes(action) || (waitingForPrediction && action === "step_forward")) return;
    pending.current = true;
    setBusy(true);
    try { await onAction(action, {}); }
    finally { pending.current = false; setBusy(false); }
  };

  return (
    <section className={`rounded-xl border border-[var(--bc-border)] bg-[var(--bc-workspace)] p-4 ${className ?? ""}`} aria-label="Deterministic program trace">
      <h3 className="text-base font-semibold">Follow the program state</h3>
      <p className="mt-1 text-sm text-text-secondary">Step through the verified teaching program, observe changed variables and inspect the live method stack.</p>
      {!view && <p role="status" className="mt-3 text-sm">Verified trace state is unavailable. No execution values are shown.</p>}
      <div className="mt-4 grid gap-4 lg:grid-cols-2">
        <ol aria-label="Program" className="space-y-1 rounded-lg border border-[var(--bc-border)] p-2 font-mono text-sm">
          {program.length ? program.map((item, index) => (
            <li key={index} aria-current={view?.status === "running" && view.pc === index ? "step" : undefined} className={`flex gap-3 rounded px-2 py-2 ${view?.status === "running" && view.pc === index ? "bg-[var(--bc-brand-soft)] font-semibold" : ""}`}>
              <span className="text-text-secondary">{index + 1}</span><span className="break-all">{instruction(item)}</span>
            </li>
          )) : <li>Authored program listing unavailable.</li>}
        </ol>
        <div className="space-y-3" aria-live="polite">
          <p className="text-sm font-semibold">{view ? `Step ${String(view.step ?? 0)} · ${String(view.status ?? "unknown")}` : "Waiting for engine"}</p>
          <div className="flex flex-wrap gap-2">
            {variables.map(([name, value]) => (
              <div key={name} className={`rounded-lg border p-3 motion-safe:transition-colors ${changed.includes(name) ? "border-orange-500 bg-orange-50" : "border-[var(--bc-border)]"}`}>
                <span className="block text-xs text-text-secondary">{name}</span><strong className="font-mono text-lg">{JSON.stringify(value)}</strong>
              </div>
            ))}
          </div>
          <p className="text-xs font-semibold">Output</p>
          <pre className="min-h-12 whitespace-pre-wrap rounded-lg bg-slate-900 p-3 text-sm text-white">{output.map(x => typeof x === "string" ? x : JSON.stringify(x)).join("\n") || "(no output)"}</pre>
          {typeof event?.error === "string" && <p role="alert" className="text-sm text-rose-700">{event.error}</p>}
        </div>
      </div>
      {(frames !== undefined || frameEvent?.kind === "method_entry" || frameEvent?.kind === "method_return") && (
        <CallFrameVisualizer frames={frames} event={frameEvent} className="mt-4" />
      )}
      {waitingForPrediction && (
        <fieldset className="mt-4 rounded-lg border border-[var(--bc-border)] p-3">
          <legend className="px-1 text-sm font-semibold">{predictionPrompt}</legend>
          <div className="flex flex-wrap gap-2">
            {predictionOptions.map((option, index) => (
              <button key={`${index}-${option}`} type="button" onClick={() => setPrediction(index)} className="min-h-11 rounded-lg border border-[var(--bc-border)] px-3 text-sm">{option}</button>
            ))}
          </div>
        </fieldset>
      )}
      {prediction !== null && <p className="mt-3 text-sm text-text-secondary">Your prediction: {predictionOptions[prediction]}</p>}
      <div className="mt-4 flex flex-wrap gap-2">
        {[['step_backward', 'Previous'], ['step_forward', 'Next line'], ['reset', 'Reset']].map(([action, label]) => (
          <button key={action} type="button" disabled={busy || !onAction || !allowed.includes(action) || Boolean(waitingForPrediction && action === "step_forward")} onClick={() => void run(action)} className="min-h-11 rounded-lg border border-[var(--bc-border)] px-3 py-2 text-sm disabled:opacity-40">{label}</button>
        ))}
        {view?.status === "halted" && onComplete && <button type="button" onClick={() => onComplete(true)} className="min-h-11 rounded-lg bg-[var(--bc-brand-soft)] px-4 py-2 text-sm font-semibold">Finish trace</button>}
      </div>
    </section>
  );
}
