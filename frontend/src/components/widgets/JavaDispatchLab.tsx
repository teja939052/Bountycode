import { useState } from "react";
import { motion } from "framer-motion";
import useReducedMotion from "../../hooks/useReducedMotion";

type ClassView = { name: string; super?: string | null; method_names: string[] };
type ObjectView = { id: string; class: string };
type Binding = { static_type: string; object_id: string };
type DispatchView = {
  classes?: Record<string, ClassView>;
  objects?: Record<string, ObjectView>;
  last_dispatch?: { object_id: string; object_class: string; method: string; resolved_in?: string; resolved: boolean } | null;
  can_complete?: boolean;
  completed?: boolean;
  error?: string;
};
type Props = {
  parameters?: { reference_bindings?: Record<string, Binding>; question?: string };
  simulationView?: DispatchView | null;
  sessionId?: string;
  onAction?: (action: string, payload: Record<string, unknown>) => void;
};

export default function JavaDispatchLab({ parameters, simulationView, sessionId, onAction }: Props) {
  const reducedMotion = useReducedMotion();
  const [prediction, setPrediction] = useState("");
  const bindings = Object.entries(parameters?.reference_bindings ?? {});
  const [bindingName, setBindingName] = useState("");
  const [methodName, setMethodName] = useState("");
  const [name, binding] = bindings.find(([key]) => key === bindingName) ?? bindings[0] ?? ["", undefined];
  const target = binding ? simulationView?.objects?.[binding.object_id] : undefined;
  const classes = simulationView?.classes ?? {};
  const methods: string[] = [];
  const seen = new Set<string>();
  let type = binding?.static_type;
  while (type && !seen.has(type)) {
    seen.add(type);
    const cls: ClassView | undefined = classes[type];
    if (!cls) break;
    for (const method of cls.method_names) if (!methods.includes(method)) methods.push(method);
    type = cls.super ?? undefined;
  }
  const method = methods.includes(methodName) ? methodName : methods[0];
  const result = simulationView?.last_dispatch;
  const ready = Boolean(sessionId && target && method && onAction);
  return (
    <section className="space-y-4 rounded-2xl border border-orange-200 bg-orange-50/40 p-4 text-slate-900" aria-label="Java dynamic dispatch laboratory">
      <p className="font-semibold">{parameters?.question ?? "Which method implementation runs?"}</p>
      {!simulationView && <p role="status" className="text-sm text-slate-600">Waiting for the saved simulation state.</p>}
      {bindings.length > 1 && <label className="block text-sm">Reference
        <select className="ml-2 rounded border p-2" value={name} onChange={e => { setBindingName(e.target.value); setPrediction(""); setMethodName(""); }}>
          {bindings.map(([key]) => <option key={key} value={key}>{key}</option>)}
        </select>
      </label>}
      <div className="grid gap-3 sm:grid-cols-2">
        <div className="rounded-xl border border-orange-200 bg-white p-3">
          <p className="text-xs font-semibold uppercase text-orange-800">Reference · declared type</p>
          <p className="mt-2 font-mono text-sm">{binding?.static_type ?? "—"} {name}</p>
          <label className="mt-3 block text-xs">Callable method
            <select value={method ?? ""} disabled={!methods.length} onChange={e => { setMethodName(e.target.value); setPrediction(""); }} className="ml-2 rounded border p-2">
              {methods.map(item => <option key={item}>{item}</option>)}
            </select>
          </label>
        </div>
        <motion.div animate={result?.resolved ? { scale: [1, 1.025, 1] } : { scale: 1 }} transition={{ duration: reducedMotion ? 0 : 0.35 }} className="rounded-xl border border-orange-200 bg-white p-3">
          <p className="text-xs font-semibold uppercase text-orange-800">Heap · actual object</p>
          <p className="mt-2 font-mono text-sm">{target ? target.class + " · " + target.id : "—"}</p>
          {result?.resolved && <p role="status" className="mt-3 rounded-lg bg-emerald-50 p-2 text-sm font-semibold text-emerald-900">Invoked {result.resolved_in}.{result.method}()</p>}
        </motion.div>
      </div>
      <label className="block text-sm">Predict which class supplies the implementation
        <select className="ml-2 rounded-lg border bg-white p-2" value={prediction} onChange={e => setPrediction(e.target.value)}>
          <option value="">Choose a class</option>
          {Object.keys(classes).map(item => <option key={item}>{item}</option>)}
        </select>
      </label>
      {result?.resolved && prediction && <p className="text-sm">Your prediction: {prediction}. Runtime result: {result.resolved_in}. The declared type controls callable methods; the actual object selects an override.</p>}
      {simulationView?.error && <p role="alert" className="text-sm text-red-800">{simulationView.error}</p>}
      <div className="flex flex-wrap gap-2">
        <button type="button" disabled={!ready || !prediction} onClick={() => onAction?.("invoke_method", {object_id: target?.id, method_name: method})} className="min-h-10 rounded-lg bg-orange-700 px-3 text-sm font-semibold text-white disabled:opacity-40">Invoke method</button>
        <button type="button" disabled={!simulationView?.can_complete || simulationView?.completed} onClick={() => onAction?.("complete", {})} className="min-h-10 rounded-lg border border-orange-700 bg-white px-3 text-sm font-semibold text-orange-800 disabled:opacity-40">Complete exploration</button>
        <button type="button" disabled={!sessionId} onClick={() => {setPrediction(""); onAction?.("reset", {});}} className="min-h-10 rounded-lg border bg-white px-3 text-sm">Reset</button>
      </div>
    </section>
  );
}
