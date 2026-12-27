import { useMemo, useState } from "react";

type NetworkLabProps = {
  onAction?: (action: string, payload: Record<string, unknown>) => void;
  onComplete?: (correct: boolean) => void;
  parameters?: Record<string, unknown>;
};

const DEFAULT_HOPS = ["Browser", "DNS", "Router", "Server"];

/** A bounded reference model for request routing; it never claims live network evidence. */
export default function NetworkLab({ onAction, onComplete, parameters }: NetworkLabProps) {
  const hops = useMemo(() => {
    const raw = Array.isArray(parameters?.hops) ? parameters.hops as unknown[] : [];
    const configured = raw.filter((hop): hop is string => typeof hop === "string" && Boolean(hop.trim())).slice(0, 8);
    return configured.length >= 2 ? configured : DEFAULT_HOPS;
  }, [parameters?.hops]);
  const [position, setPosition] = useState(0);
  const [protocol, setProtocol] = useState("HTTP");
  const complete = position === hops.length - 1;

  function advance() {
    const next = Math.min(position + 1, hops.length - 1);
    setPosition(next);
    onAction?.("advance_packet", { hop: next, protocol, route: hops });
    if (next === hops.length - 1) onComplete?.(true);
  }

  function reset() {
    setPosition(0);
    onAction?.("reset_packet", { protocol, route: hops });
  }

  return (
    <section className="space-y-4 rounded-xl border border-slate-200 bg-white p-4" aria-label="Network request laboratory">
      <header>
        <p className="text-xs font-semibold uppercase tracking-widest text-brand-sky">Reference model · request route</p>
        <h3 className="mt-1 text-lg font-semibold text-text-primary">Follow one request across the network</h3>
        <p className="mt-1 text-sm text-text-secondary">Step through the path to connect DNS, routing and the server response. This is a deterministic teaching model, not a live network measurement.</p>
      </header>
      <label className="flex items-center gap-2 text-sm text-text-secondary">
        Protocol
        <select value={protocol} onChange={(event) => { setProtocol(event.target.value); reset(); }} className="rounded border border-slate-300 bg-white px-2 py-1 text-text-primary">
          <option>HTTP</option>
          <option>HTTPS</option>
          <option>DNS</option>
        </select>
      </label>
      <div className="flex items-center gap-2 overflow-x-auto pb-1" aria-label={`Packet at ${hops[position]}`}>
        {hops.map((hop, index) => (
          <div key={`${hop}-${index}`} className="flex shrink-0 items-center gap-2">
            <div className={`rounded-lg border px-3 py-2 text-sm transition-colors ${index === position ? "border-brand-sky bg-brand-sky/10 font-semibold text-brand-sky" : index < position ? "border-emerald-200 bg-emerald-50 text-emerald-800" : "border-slate-200 bg-slate-50 text-text-secondary"}`}>
              {hop}
            </div>
            {index < hops.length - 1 && <span aria-hidden="true" className="text-slate-400">→</span>}
          </div>
        ))}
      </div>
      <div className="flex flex-wrap items-center gap-2">
        <button type="button" onClick={advance} disabled={complete} className="rounded-lg bg-brand-sky px-3 py-2 text-sm font-semibold text-white disabled:opacity-40">Next hop</button>
        <button type="button" onClick={reset} className="rounded-lg border border-slate-300 px-3 py-2 text-sm">Reset</button>
        <span className="text-xs text-text-secondary">{position + 1}/{hops.length} · {complete ? "response reached the server" : `packet at ${hops[position]}`}</span>
      </div>
    </section>
  );
}
