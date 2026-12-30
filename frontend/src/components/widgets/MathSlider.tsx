import { useId, useState } from "react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";

type Change = { before: number; after: number; factor: number; label: string };
type Props = {
  skillId?: string;
  sessionId?: string | null;
  sessionStudentId?: string | null;
  parameters?: Record<string, unknown>;
  view?: Record<string, unknown> | null;
  busy?: boolean;
  onAction?: (action: string, payload: Record<string, unknown>) => void;
};

const MAX_HISTORY = 40;
const display = (value: number) => new Intl.NumberFormat("en-IN", { maximumFractionDigits: 6 }).format(value);
const finite = (v: unknown): v is number => typeof v === "number" && Number.isFinite(v);

export function applyChange(before: number, factor: number): number | null {
  const next = before * factor;
  return finite(before) && before >= 0 && finite(factor) && factor >= 0 &&
    finite(next) && next <= 1e12 ? next : null;
}

/** Explicitly formative mathematical model. No session creation, submission or grade. */
export function MathSlider({ parameters = {}, view, busy = false, onAction }: Props) {
  const id = useId();
  const authoredBase = parameters.base_value;
  const base = finite(authoredBase) && authoredBase > 0 && authoredBase <= 1e12 ? authoredBase : 100;
  const authoredPercent = parameters.percentage ?? parameters.first_change;
  const initialPercent = finite(authoredPercent) && authoredPercent >= 0 && authoredPercent <= 100 ? authoredPercent : 20;
  const [percent, setPercent] = useState(initialPercent);
  const [localHistory, setHistory] = useState<Change[]>([]);
  const connected = !!onAction;
  const history = connected && Array.isArray(view?.history) ? view.history as Change[] : connected ? [] : localHistory;
  const [prediction, setPrediction] = useState("");
  const [predictionFeedback, setPredictionFeedback] = useState("");
  const [error, setError] = useState("");
  const current = connected && finite(view?.current_value) ? view.current_value : history.at(-1)?.after ?? base;
  const max = Math.max(base, current, ...history.map(h => h.after), 1);
  const net = (current / base - 1) * 100;
  const reset = () => { if (connected) onAction?.("reset", {}); else setHistory([]); setPercent(initialPercent); setPrediction(""); setPredictionFeedback(""); setError(""); };
  const apply = (factor: number, label: string) => {
    setPredictionFeedback("");
    if (connected) {
      if (!busy && view) onAction?.(label.endsWith("%") ? "apply_percentage" : "apply_ratio", label.endsWith("%") ? { percentage: label.startsWith("−") ? -percent : percent } : { ratio: factor });
      return;
    }
    setHistory(previous => {
      const before = previous.at(-1)?.after ?? base;
      const after = applyChange(before, factor);
      if (after === null || previous.length >= MAX_HISTORY) return previous;
      return [...previous, { before, after, factor, label }];
    });
    setError(applyChange(current, factor) === null || history.length >= MAX_HISTORY ? "Model limit reached. Undo a change or reset." : "");
  };
  const checkPrediction = () => {
    const value = Number(prediction);
    if (!prediction.trim() || !finite(value)) return;
    const expected = base * (1 + percent / 100) * (1 - percent / 100);
    const equal = Math.abs(value - expected) <= 1e-8 * Math.max(1, Math.abs(expected));
    setPredictionFeedback(equal ? "Matches this teaching model. Try changing the percentage." :
      "Reconsider the base of the decrease. First calculate the increased value, then apply the decrease to that new value.");
  };
  if (parameters.problem_type && !["percentage", "successive_percentage", "ratio"].includes(String(parameters.problem_type))) {
    return <p role="status" className="rounded-xl border border-border p-4">This model does not support the supplied mathematical relationship.</p>;
  }

  return (
    <Card hover={false} aria-busy={busy} className="space-y-5 !p-4 sm:!p-6">
      <div>
        <h3 className="text-lg font-semibold text-text-primary">Changing the base</h3>
        <p className="text-sm text-text-secondary">Each transformation uses the current amount, not the original amount. {connected ? "Changes are saved in your teaching session. This is not independent mastery." : "This is local exploration only; no progress or score is saved."}</p>
      </div>
      <div className="space-y-3" aria-label="Amount comparison">
        {[{ label: "Original amount", value: base }, { label: "Current amount", value: current }].map(row => (
          <div key={row.label}>
            <div className="flex justify-between gap-2 text-sm"><span>{row.label}</span><strong className="tabular-nums break-all">{display(row.value)}</strong></div>
            <div className="h-4 rounded bg-slate-100 overflow-hidden" aria-hidden="true">
              <div className={row.label === "Original amount" ? "h-full bg-slate-500" : "h-full bg-amber-700"} style={{ width: `${row.value / max * 100}%` }} />
            </div>
          </div>
        ))}
        <p role="status" className="text-sm font-medium">Net change: {net > 0 ? "+" : ""}{display(net)}%</p>
      </div>
      <div className="rounded-xl border border-border p-4 space-y-3">
        <label htmlFor={id + "-percent"} className="block font-medium">Percentage change: {percent}%</label>
        <input id={id + "-percent"} type="range" min={0} max={100} step={1} value={percent} onChange={e => { setPercent(Number(e.target.value)); setPredictionFeedback(""); }} className="w-full accent-amber-700" />
        <div className="flex flex-wrap gap-2">
          <Button disabled={busy || (connected && !view)} variant="outline" onClick={() => apply(1 + percent / 100, `+${percent}%`)}>Increase {percent}%</Button>
          <Button disabled={busy || (connected && !view)} variant="outline" onClick={() => apply(1 - percent / 100, `−${percent}%`)}>Decrease {percent}%</Button>
          <Button disabled={busy || (connected && !view)} variant="outline" onClick={() => apply(1.5, "× 1.5")}>× 1.5</Button>
          <Button disabled={busy || (connected && !view)} variant="outline" onClick={() => apply(.5, "÷ 2")}>÷ 2</Button>
        </div>
      </div>
      <section aria-label="Transformation history">
        <h4 className="font-medium">Transformation history</h4>
        {history.length === 0 ? <p className="text-sm text-text-secondary">Apply a change to see which base is used.</p> :
          <ol className="mt-2 space-y-2">
            {history.map((h, i) => <li key={i} className="rounded-lg border border-border p-3 text-sm break-words"><strong>{h.label}</strong> · {display(h.before)} × {display(h.factor)} = {display(h.after)}</li>)}
          </ol>}
        <div className="mt-3 flex flex-wrap gap-2">
          <Button variant="outline" disabled={busy || !history.length} onClick={() => { if (connected) onAction?.("undo", {}); else setHistory(h => h.slice(0, -1)); setError(""); setPredictionFeedback(""); }}>Undo change</Button>
          <Button disabled={busy || (connected && !view)} variant="ghost" onClick={reset}>Reset model</Button>
        </div>
        {error && <p role="alert" className="text-sm text-rose-700">{error}</p>}
      </section>
      <form onSubmit={e => { e.preventDefault(); checkPrediction(); }} className="border-t border-border pt-4 space-y-3">
        <h4 className="font-semibold">Predict before applying</h4>
        <label htmlFor={id + "-prediction"} className="block text-sm">Starting from {display(base)}, what is the result of increasing by {percent}% and then decreasing by {percent}%?</label>
        <div className="flex flex-wrap gap-2">
          <input id={id + "-prediction"} type="number" step="any" inputMode="decimal" value={prediction} onChange={e => { setPrediction(e.target.value); setPredictionFeedback(""); }} className="min-w-0 flex-1 rounded-lg border border-border bg-surface px-3 py-2" />
          <Button type="submit" disabled={!prediction.trim() || !Number.isFinite(Number(prediction))}>Check model prediction</Button>
        </div>
        {predictionFeedback && <p role="status" className="text-sm">{predictionFeedback}</p>}
      </form>
    </Card>
  );
}

export default MathSlider;
