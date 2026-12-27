import { useEffect, useMemo, useState } from "react";
import { ChevronLeft, ChevronRight, Pause, Play, RotateCcw } from "lucide-react";

type Scalar = string | number | boolean | null;
type Params = Record<string, any>;

export type SimulationFrame = {
  label: string;
  detail: string;
  values?: Record<string, Scalar | unknown>;
  highlight?: number[];
  tone?: "orange" | "green" | "blue" | "rose";
};

export type ConceptSimulationProps = {
  params: Params;
  widgetId?: string;
  engineId?: string | null;
  reducedMotion?: boolean;
  onEvidence?: (event: { type: "frame" | "challenge"; index: number; label: string }) => void;
};

const palette = {
  ink: "#252b32",
  muted: "#6a5b4d",
  orange: "#e87524",
  orangeWash: "#fff0e3",
  border: "#ead9c6",
  canvas: "#fffaf4",
  green: "#267b52",
  greenWash: "#edf8f0",
  blue: "#256b87",
  blueWash: "#edf7fb",
  rose: "#a84455",
  roseWash: "#fff0f2",
};

function asText(value: unknown): string {
  if (typeof value === "string") return value;
  if (value === null || value === undefined) return "—";
  return JSON.stringify(value);
}

function numericArray(value: unknown): number[] {
  return Array.isArray(value) ? value.map(Number).filter(Number.isFinite) : [];
}

function arrayFrames(params: Params): SimulationFrame[] {
  const original = numericArray(params.array);
  if (!original.length) return [];
  const algorithm = String(params.algorithm || "traverse").toLowerCase();
  const frames: SimulationFrame[] = [{ label: "Initial state", detail: `The sequence starts as [${original.join(", ")}].`, values: { algorithm }, tone: "blue" }];
  const values = [...original];
  const push = (label: string, detail: string, highlight: number[], tone: SimulationFrame["tone"] = "orange") => frames.push({ label, detail, values: { array: [...values], algorithm }, highlight, tone });

  if (algorithm.includes("binary")) {
    let lo = 0;
    let hi = values.length - 1;
    const target = Number(params.target ?? values[Math.floor(values.length / 2)]);
    while (lo <= hi && frames.length < 12) {
      const mid = Math.floor((lo + hi) / 2);
      push(`Check index ${mid}`, `Compare target ${target} with ${values[mid]}; discard only the half that cannot contain it.`, [lo, mid, hi]);
      if (values[mid] === target) break;
      if (values[mid] < target) lo = mid + 1;
      else hi = mid - 1;
    }
    return frames;
  }
  if (algorithm.includes("window")) {
    const width = Math.max(1, Number(params.window_size || 3));
    for (let left = 0; left <= values.length - width; left += 1) {
      const right = left + width - 1;
      push(`Window ${left}–${right}`, `The active window moves without losing its fixed width. Sum = ${values.slice(left, right + 1).reduce((a, b) => a + b, 0)}.`, Array.from({ length: width }, (_, i) => left + i));
    }
    return frames;
  }
  if (algorithm.includes("pointer")) {
    let left = 0;
    let right = values.length - 1;
    const target = Number(params.target ?? values[left] + values[right]);
    while (left < right && frames.length < 12) {
      const sum = values[left] + values[right];
      push(`Compare ${left} + ${right}`, `${values[left]} + ${values[right]} = ${sum}; move the pointer that can change the sum toward ${target}.`, [left, right]);
      if (sum === target) break;
      if (sum < target) left += 1;
      else right -= 1;
    }
    return frames;
  }
  if (algorithm.includes("sort")) {
    const maxFrames = 16;
    for (let pass = 0; pass < values.length - 1 && frames.length < maxFrames; pass += 1) {
      let changed = false;
      for (let index = 0; index < values.length - pass - 1 && frames.length < maxFrames; index += 1) {
        push(`Compare ${index} and ${index + 1}`, `The ${algorithm.replaceAll("_", " ")} compares these positions before changing the order.`, [index, index + 1]);
        if (values[index] > values[index + 1]) {
          [values[index], values[index + 1]] = [values[index + 1], values[index]];
          changed = true;
          push("Swap to preserve order", `The larger value moves right; the ordered region now ends at ${values.length - pass - 1}.`, [index, index + 1], "green");
        }
      }
      if (!changed) break;
    }
    return frames;
  }
  original.forEach((value, index) => push(`Visit index ${index}`, `Read ${value} without changing the remaining values.`, [index], "blue"));
  return frames;
}

function programFrames(params: Params): SimulationFrame[] {
  const program = Array.isArray(params.program) ? params.program : [];
  if (!program.length) return [];
  const frames: SimulationFrame[] = [{ label: "Program ready", detail: "The next action is highlighted before it executes.", values: { variables: params.variables || {} }, tone: "blue" }];
  const variables: Record<string, Scalar | unknown> = { ...(params.variables || {}) };
  const stack = Array.isArray(params.call_stack) ? [...params.call_stack] : ["main"];
  program.slice(0, 16).forEach((operation: any, index: number) => {
    const op = String(operation?.op || "step");
    if (op === "assign" && operation.variable) variables[operation.variable] = operation.expression?.value ?? operation.value ?? "assigned";
    if (op === "call" && operation.function) stack.push(operation.function);
    if ((op === "return" || op === "halt") && stack.length > 1) stack.pop();
    frames.push({
      label: `Line ${index + 1} · ${op}`,
      detail: op === "call" ? `Bind parameters, enter ${operation.function} and keep the caller frame alive.` : op === "return" ? "Resolve the return value, then unwind to the caller." : `Execute the ${op} transition and inspect the changed state.`,
      values: { variables: { ...variables }, callStack: [...stack] },
      tone: op === "return" ? "green" : op === "halt" ? "rose" : "orange",
    });
  });
  return frames;
}

function graphFrames(params: Params): SimulationFrame[] {
  const nodes = Array.isArray(params.nodes) ? params.nodes.map(String) : [];
  const edges = Array.isArray(params.edges) ? params.edges : [];
  if (!nodes.length) return [];
  const start = String(params.start || nodes[0]);
  const frames: SimulationFrame[] = [{ label: "Start traversal", detail: `Begin at ${start}; mark a node visited when it enters the frontier.`, values: { visited: [] }, tone: "blue" }];
  const visited = new Set<string>();
  const queue = [start];
  while (queue.length && frames.length < nodes.length + 2) {
    const node = queue.shift()!;
    if (visited.has(node)) continue;
    visited.add(node);
    const neighbors = edges.filter((edge: any) => Array.isArray(edge) && edge.length >= 2 && String(edge[0]) === node).map((edge: any) => String(edge[1]));
    neighbors.forEach((neighbor) => { if (!visited.has(neighbor)) queue.push(neighbor); });
    frames.push({ label: `Visit ${node}`, detail: `Record ${node}, then add unvisited neighbors ${neighbors.join(", ") || "none"}.`, values: { visited: [...visited], frontier: [...queue] }, highlight: [nodes.indexOf(node)], tone: "green" });
  }
  return frames;
}

function dpFrames(params: Params): SimulationFrame[] {
  const target = Math.max(1, Number(params.target || 6));
  const coins = numericArray(params.coins).filter((coin) => coin > 0);
  if (!coins.length) return [];
  const table = Array(target + 1).fill(null) as Array<number | null>;
  table[0] = 0;
  const frames: SimulationFrame[] = [{ label: "Define the base case", detail: "Amount 0 needs zero coins; every later cell depends on smaller amounts.", values: { table: [...table] }, highlight: [0], tone: "blue" }];
  for (let amount = 1; amount <= target; amount += 1) {
    const candidates = coins.filter((coin) => coin <= amount).map((coin) => table[amount - coin]).filter((value): value is number => value !== null).map((value) => value + 1);
    table[amount] = candidates.length ? Math.min(...candidates) : null;
    frames.push({ label: `Compute amount ${amount}`, detail: `Read already-computed dependencies, then store ${table[amount] ?? "no solution"}.`, values: { table: [...table] }, highlight: [amount], tone: "orange" });
  }
  return frames;
}

function dnsFrames(params: Params): SimulationFrame[] {
  const records = Array.isArray(params.records) ? params.records : [];
  const clock = Number(params.clock_seconds || 0);
  return records.map((record: any, index) => {
    const ttl = Number(record?.ttl_seconds || 0);
    const remaining = Math.max(0, ttl - clock);
    return { label: String(record?.host || `Record ${index + 1}`), detail: remaining ? `Cache hit: ${remaining}s remain before this record expires.` : "Cache miss: TTL expired; resolve the record again.", values: { address: record?.address, ttl, remaining }, highlight: [index], tone: remaining ? "green" : "rose" };
  });
}

function memoryFrames(params: Params): SimulationFrame[] {
  const values = numericArray(params.initial_values || params.array_values);
  const pointerIndex = Number(params.initial_pointers?.p ?? params.initial_pointers?.index ?? 0);
  if (!values.length) return [];
  return [
    { label: "Allocate memory", detail: `The array begins at address ${params.base_address ?? "base"}; each element advances by ${params.element_size ?? 1} bytes.`, values: { baseAddress: params.base_address, elementSize: params.element_size, values }, tone: "blue" },
    ...values.map((value, index) => ({ label: `Address ${Number(params.base_address || 0) + index * Number(params.element_size || 1)}`, detail: `Index ${index} stores ${value}; dereferencing the pointer reads the value, not the address itself.`, values: { index, address: Number(params.base_address || 0) + index * Number(params.element_size || 1), value }, highlight: [index], tone: index === pointerIndex ? "orange" as const : "green" as const })),
  ];
}

function referenceFrames(params: Params): SimulationFrame[] {
  const names = Array.isArray(params.stack) ? params.stack : [];
  const heap = Array.isArray(params.heap) ? params.heap : [];
  if (!names.length && !heap.length) return [];
  const frames: SimulationFrame[] = [{ label: "Bind names to objects", detail: "Names live in the stack frame; the mutable object lives in the heap.", values: { stack: names, heap }, tone: "blue" }];
  heap.forEach((object: any, index) => frames.push({ label: `Mutate ${object?.id || `object ${index + 1}`}`, detail: `Follow every name that points to this object before deciding whether a mutation is shared.`, values: { object, names }, highlight: [index], tone: "orange" }));
  frames.push({ label: "Check aliasing", detail: "Compare object identity, not just equal-looking values, before choosing copy or mutation.", values: { names, heap }, tone: "green" });
  return frames;
}

function dispatchFrames(params: Params): SimulationFrame[] {
  const objects = Array.isArray(params.objects) ? params.objects : [];
  const classes = Array.isArray(params.classes) ? params.classes : [];
  if (!objects.length) return [];
  return [
    { label: "Hold the reference", detail: "The static reference type and the runtime object type can differ.", values: { classes, objects }, tone: "blue" },
    ...objects.map((object: any, index) => ({ label: `Dispatch ${object?.id || "object"}`, detail: `Resolve the method against runtime type ${object?.class || object?.dynamic_type || "unknown"}, then invoke the matching implementation.`, values: { staticType: object?.static_type, dynamicType: object?.dynamic_type || object?.class, object }, highlight: [index], tone: "orange" as const })),
    { label: "Return from method", detail: "The returned behavior is evidence of dynamic dispatch, not a guess from the variable declaration.", values: { dispatched: true }, tone: "green" },
  ];
}

function operatingSystemFrames(params: Params): SimulationFrame[] {
  const processes = Array.isArray(params.processes) ? params.processes : [];
  if (!processes.length || typeof processes[0] !== "object") return [];
  const algorithm = String(params.algorithm || "fcfs");
  const ordered = [...processes].sort((a: any, b: any) => algorithm === "sjf" ? Number(a.burst || 0) - Number(b.burst || 0) : Number(a.arrival || 0) - Number(b.arrival || 0));
  return [
    { label: "Ready queue", detail: `The ${algorithm.replaceAll("_", " ")} rule determines which process may run next.`, values: { queue: processes.map((process: any) => process.id) }, tone: "blue" },
    ...ordered.map((process: any, index) => ({ label: `Run ${process.id || `P${index + 1}`}`, detail: `Execute for burst ${process.burst ?? "—"}; record waiting and completion evidence before moving on.`, values: { process, slot: index, algorithm }, highlight: [index], tone: "orange" as const })),
    { label: "Compare schedule", detail: "The schedule is judged against the declared algorithm, not only the final order.", values: { algorithm, complete: true }, tone: "green" },
  ];
}

function sqlFrames(params: Params): SimulationFrame[] {
  const tables = Array.isArray(params.tables) ? params.tables : [];
  const frames: SimulationFrame[] = [{ label: "Inspect relation", detail: `Start with ${tables.length} authored table${tables.length === 1 ? "" : "s"}; transform rows only after choosing the operation.`, values: { operation: params.operation }, tone: "blue" }];
  tables.forEach((table: any, index) => frames.push({ label: `Read ${table?.name || `table ${index + 1}`}`, detail: `Project the declared columns before applying ${params.operation || "the query"}.`, values: { columns: table?.columns, rows: table?.rows }, highlight: [index], tone: "orange" }));
  frames.push({ label: "Result boundary", detail: "The result is produced from the visible tables and operation; private grading remains on the server.", values: { operation: params.operation, left: params.left_table, right: params.right_table }, tone: "green" });
  return frames;
}

function genericFrames(params: Params, widgetId?: string): SimulationFrame[] {
  const label = String(params.problem_type || params.system_scenario || params.network_scenario || params.algorithm || widgetId || "concept");
  return [
    { label: "Observe", detail: `The ${label.replaceAll("_", " ")} model starts from the authored initial state.`, values: { ...params }, tone: "blue" },
    { label: "Manipulate", detail: "Change one input, then inspect which state transition changed and which invariant stayed fixed.", values: { focus: "one input at a time" }, tone: "orange" },
    { label: "Explain", detail: "State evidence is visible before the learner commits to a prediction.", values: { evidence: "visible state transition" }, tone: "green" },
  ];
}

function makeFrames(params: Params, widgetId?: string): SimulationFrame[] {
  if (params.network_scenario === "dns_ttl_cache") return dnsFrames(params);
  if (params.array_size && params.initial_values) return memoryFrames(params);
  if (params.stack && params.heap) return referenceFrames(params);
  if (params.objects && params.classes) return dispatchFrames(params);
  if (params.program) return programFrames(params);
  if (params.nodes && params.edges) return graphFrames(params);
  if (params.coins && params.target) return dpFrames(params);
  if (params.tables) return sqlFrames(params);
  if (params.system_scenario === "cpu_scheduling" && params.processes) return operatingSystemFrames(params);
  if (params.array) return arrayFrames(params);
  return genericFrames(params, widgetId);
}

function challengeFor(params: Params): { prompt: string; choices: string[] } {
  const label = String(params.algorithm || params.system_scenario || params.network_scenario || params.problem_type || "this concept").replaceAll("_", " ");
  if (String(params.algorithm).includes("sort")) return { prompt: "Which move protects the algorithm's invariant?", choices: ["Compare the highlighted values before swapping", "Skip the comparison and jump to the final order", "Change two unrelated positions"] };
  if (params.nodes && params.edges) return { prompt: "What should happen when a visited node appears again?", choices: ["Ignore it and keep the frontier bounded", "Visit it forever", "Erase the visited set"] };
  if (params.array_size || params.initial_pointers) return { prompt: "What must you inspect before dereferencing?", choices: ["The address and the pointed-to value", "Only the variable name", "The final output only"] };
  if (params.network_scenario) return { prompt: `What evidence decides the next ${label} transition?`, choices: ["The record state and its timer", "A guessed result without inspecting state", "The color of the card"] };
  if (params.system_scenario) return { prompt: `Which rule should guide the next ${label} action?`, choices: ["The declared scheduling or resource invariant", "Whichever process looks shortest on screen", "A random reset"] };
  if (params.coins) return { prompt: "Which dependency is valid for the next table cell?", choices: ["A smaller already-computed state", "A future cell", "A value copied from the answer key"] };
  return { prompt: "Which action gives the strongest evidence of understanding?", choices: ["Change one input and explain the resulting state", "Read the final label without testing", "Skip the model"] };
}

export default function ConceptSimulation({ params, widgetId, engineId, reducedMotion = false, onEvidence }: ConceptSimulationProps) {
  const [inputValue, setInputValue] = useState(() => Number(params.clock_seconds ?? params.target ?? 0));
  const interactiveParams = useMemo(() => {
    if (params.network_scenario === "dns_ttl_cache") return { ...params, clock_seconds: inputValue };
    if (typeof params.target === "number") return { ...params, target: inputValue };
    return params;
  }, [inputValue, params]);
  const frames = useMemo(() => makeFrames(interactiveParams, widgetId), [interactiveParams, widgetId]);
  const challenge = useMemo(() => challengeFor(params), [params]);
  const [frameIndex, setFrameIndex] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [selected, setSelected] = useState<number | null>(null);

  useEffect(() => { setFrameIndex(0); setPlaying(false); setSelected(null); setInputValue(Number(params.clock_seconds ?? params.target ?? 0)); }, [params, widgetId]);
  useEffect(() => {
    if (!playing || frames.length < 2) return;
    const timer = window.setInterval(() => {
      setFrameIndex((current) => {
        if (current >= frames.length - 1) { setPlaying(false); return current; }
        const next = current + 1;
        onEvidence?.({ type: "frame", index: next, label: frames[next].label });
        return next;
      });
    }, reducedMotion ? 1800 : 850);
    return () => window.clearInterval(timer);
  }, [frames, onEvidence, playing, reducedMotion]);

  const frame = frames[Math.min(frameIndex, Math.max(frames.length - 1, 0))] || { label: "No authored frame", detail: "This visual is not available yet.", tone: "rose" as const };
  const tone = frame.tone === "green" ? { bg: palette.greenWash, color: palette.green } : frame.tone === "blue" ? { bg: palette.blueWash, color: palette.blue } : frame.tone === "rose" ? { bg: palette.roseWash, color: palette.rose } : { bg: palette.orangeWash, color: palette.orange };
  const values = frame.values || {};
  const array = Array.isArray((values as any).array) ? (values as any).array : null;

  return (
    <section className="rounded-2xl border border-[#ead9c6] bg-white p-4 sm:p-6" aria-label="Interactive concept simulation">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div><p className="text-[10px] font-mono font-bold uppercase tracking-[0.18em]" style={{ color: palette.orange }}>BountyForge · live model</p><h3 className="mt-1 text-base font-bold" style={{ color: palette.ink }}>{frame.label}</h3></div>
        <span className="rounded-full px-2.5 py-1 text-[10px] font-semibold" style={{ background: tone.bg, color: tone.color }}>{engineId ? `Deterministic · ${engineId}` : "Authored state model"}</span>
      </div>
      <p className="mt-3 text-sm leading-6" style={{ color: palette.muted }}>{frame.detail}</p>

      {array ? <div className="mt-4 flex flex-wrap gap-2" aria-label="Current sequence state">{array.map((value: unknown, index: number) => <div key={index} className={`min-w-14 rounded-lg border px-3 py-2 text-center ${frame.highlight?.includes(index) ? "border-[#e87524] bg-[#fff0e3]" : "border-[#dce2e7] bg-[#fbfcfd]"}`}><span className="block text-[10px] text-[#7a6d61]">[{index}]</span><span className="font-mono text-sm font-semibold text-[#252b32]">{asText(value)}</span></div>)}</div> : null}
      {params.network_scenario === "dns_ttl_cache" && <label className="mt-4 block text-xs font-medium text-[#5e5146]">Advance resolver time: <strong>{inputValue}s</strong><input aria-label="Advance resolver time" className="mt-2 w-full accent-[#e87524]" type="range" min="0" max="180" value={inputValue} onChange={(event) => { setInputValue(Number(event.target.value)); setFrameIndex(0); }} /></label>}
      {typeof params.target === "number" && !params.network_scenario && <label className="mt-4 block text-xs font-medium text-[#5e5146]">Change target input: <strong>{inputValue}</strong><input aria-label="Change target input" className="mt-2 w-full accent-[#e87524]" type="range" min="0" max="30" value={inputValue} onChange={(event) => { setInputValue(Number(event.target.value)); setFrameIndex(0); }} /></label>}
      <details className="mt-4 rounded-xl border border-[#ead9c6] bg-[#fffaf4] p-3"><summary className="cursor-pointer text-xs font-semibold text-[#77411f]">Inspect current state</summary><pre className="mt-3 max-h-44 overflow-auto whitespace-pre-wrap text-xs leading-5 text-[#4b5560]">{JSON.stringify(values, null, 2)}</pre></details>

      <div className="mt-5 flex flex-wrap items-center gap-2" aria-label="Simulation playback controls"><button type="button" onClick={() => setPlaying((current) => !current)} className="inline-flex min-h-10 items-center gap-2 rounded-lg bg-[#e87524] px-3 text-xs font-bold text-white hover:bg-[#c85f17]">{playing ? <Pause size={14} /> : <Play size={14} />}{playing ? "Pause" : "Play"}</button><button type="button" onClick={() => setFrameIndex((current) => Math.max(0, current - 1))} disabled={frameIndex === 0} className="inline-flex min-h-10 items-center gap-1 rounded-lg border border-[#ead9c6] px-3 text-xs font-semibold text-[#6a5b4d] disabled:opacity-40"><ChevronLeft size={14} /> Previous</button><button type="button" onClick={() => setFrameIndex((current) => Math.min(frames.length - 1, current + 1))} disabled={frameIndex >= frames.length - 1} className="inline-flex min-h-10 items-center gap-1 rounded-lg border border-[#ead9c6] px-3 text-xs font-semibold text-[#6a5b4d] disabled:opacity-40">Next <ChevronRight size={14} /></button><button type="button" onClick={() => { setFrameIndex(0); setPlaying(false); setSelected(null); }} className="inline-flex min-h-10 items-center gap-1 rounded-lg border border-[#ead9c6] px-3 text-xs font-semibold text-[#6a5b4d]"><RotateCcw size={14} /> Reset</button><span className="ml-auto text-[11px] text-[#a58f7d]">Frame {Math.min(frameIndex + 1, frames.length)} / {Math.max(frames.length, 1)}</span></div>

      <div className="mt-5 rounded-xl border border-[#ead9c6] bg-[#fffaf4] p-4"><p className="text-sm font-semibold text-[#252b32]">Challenge · {challenge.prompt}</p><div className="mt-3 grid gap-2">{challenge.choices.map((choice, index) => <button key={choice} type="button" onClick={() => { setSelected(index); onEvidence?.({ type: "challenge", index, label: choice }); }} aria-pressed={selected === index} className={`rounded-lg border px-3 py-3 text-left text-sm ${selected === index ? "border-[#e87524] bg-[#fff0e3] text-[#7a3a0d]" : "border-[#dce2e7] bg-white text-[#4b5560] hover:border-[#e3a46f]"}`}>{choice}</button>)}</div>{selected !== null && <p role="status" className="mt-3 text-xs text-[#6a5b4d]">Your choice is recorded as formative interaction. The trusted assessment path remains server-authoritative.</p>}</div>
    </section>
  );
}
