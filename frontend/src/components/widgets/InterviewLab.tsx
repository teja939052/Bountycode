import { useState } from "react";

type InterviewLabProps = {
  onAction?: (action: string, payload: Record<string, unknown>) => void;
  onComplete?: (correct: boolean) => void;
  parameters?: Record<string, unknown>;
};

const DEFAULT_OPTIONS = ["Clarify the requirement", "Start coding immediately", "List trade-offs and constraints"];

/** A deterministic interview-thinking scaffold; it is practice, never an employer verdict. */
export default function InterviewLab({ onAction, parameters }: InterviewLabProps) {
  const prompt = typeof parameters?.prompt === "string" ? parameters.prompt : "A service is slow under load. What do you do first?";
  const options = Array.isArray(parameters?.options) && parameters.options.every((item) => typeof item === "string")
    ? parameters.options as string[]
    : DEFAULT_OPTIONS;
  const [selected, setSelected] = useState<number | null>(null);
  const [submitted, setSubmitted] = useState(false);

  function choose(index: number) {
    setSelected(index);
    setSubmitted(false);
    onAction?.("select_reasoning_step", { index, option: options[index] });
  }

  function submit() {
    if (selected === null) return;
    setSubmitted(true);
    onAction?.("submit_reasoning", { index: selected, option: options[selected] });
  }

  return (
    <section className="space-y-4 rounded-xl border border-slate-200 bg-white p-4" aria-label="Interview reasoning laboratory">
      <header>
        <p className="text-xs font-semibold uppercase tracking-widest text-brand-sky">Practice lens · reasoning</p>
        <h3 className="mt-1 text-lg font-semibold text-text-primary">Make your thinking visible</h3>
        <p className="mt-2 text-sm text-text-secondary">{prompt}</p>
      </header>
      <div className="space-y-2">
        {options.map((option, index) => (
          <button key={`${option}-${index}`} type="button" onClick={() => choose(index)} aria-pressed={selected === index} className={`w-full rounded-lg border px-3 py-3 text-left text-sm transition-colors ${selected === index ? "border-brand-sky bg-brand-sky/10 text-brand-sky" : "border-slate-200 hover:border-brand-sky/40"}`}>
            <span className="mr-2 font-mono text-xs">{String.fromCharCode(65 + index)}.</span>{option}
          </button>
        ))}
      </div>
      <div className="flex items-center gap-3">
        <button type="button" onClick={submit} disabled={selected === null || submitted} className="rounded-lg bg-brand-sky px-3 py-2 text-sm font-semibold text-white disabled:opacity-40">Record reasoning</button>
        {submitted && <span role="status" className="text-xs text-emerald-700">Practice response recorded for this visual.</span>}
      </div>
      <p className="text-xs leading-5 text-text-secondary">This practice visual records your reasoning but does not issue a correctness or employer-readiness verdict.</p>
    </section>
  );
}
