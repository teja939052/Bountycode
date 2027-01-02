import { useEffect, useMemo, useRef, useState, type KeyboardEvent } from "react";
import { ChevronLeft, ChevronRight, Pause, Play, RotateCcw } from "lucide-react";
import { frameForVisualEvent, type CompilerRuntimeTrace, type CompilerVisualTrace, type VisualEvent, type VisualFrame } from "../../services/compilerVisualization";

type AlgorithmArenaProps = {
  source: string;
  trace: CompilerVisualTrace;
  runtimeTrace?: CompilerRuntimeTrace | null;
};

type ArenaFamily = "arrays" | "sorting" | "searching" | "strings" | "recursion" | "graphs" | "dynamic-programming" | "general";

const familyLabels: Record<ArenaFamily, string> = {
  arrays: "Array memory",
  sorting: "Sorting choreography",
  searching: "Search boundaries",
  strings: "String state",
  recursion: "Call history",
  graphs: "Graph traversal",
  "dynamic-programming": "DP state table",
  general: "Execution flow",
};

function inferFamily(source: string, trace: CompilerVisualTrace): ArenaFamily {
  const text = `${source}\n${trace.syntaxNodes.map((node) => node.label).join("\n")}`.toLowerCase();
  if (/\b(?:dp|dynamic\s+program|memo|tabulation|knapsack|subsequence)\b/.test(text)) return "dynamic-programming";
  if (/\b(?:graph|vertex|vertices|edge|edges|adjacency|bfs|dfs|dijkstra)\b/.test(text)) return "graphs";
  if (/\b(?:recursion|recursive|factorial|fibonacci)\b|\b(?:def|function)\s+\w+\s*\([^)]*\)\s*[:{]/.test(text) && /\b(?:return|call)\b/.test(text)) return "recursion";
  if (/\b(?:sort|sorted|swap|bubble|merge|quicksort|partition)\b/.test(text)) return "sorting";
  if (/\b(?:binary\s+search|linear\s+search|lower_bound|upper_bound|mid(?:point)?)\b/.test(text)) return "searching";
  if (/\b(?:string|stringbuilder|substring|charAt|strlen|split|join)\b|["'][^"']{2,}["']/.test(text)) return "strings";
  if (trace.frames.some((item) => item.array) || /\b(?:array|vector|list|matrix|\w+\s*\[)/.test(text)) return "arrays";
  return "general";
}

function eventTitle(event: VisualEvent | undefined): string {
  if (!event) return "No bounded event";
  if (event.evidence !== "runtime-trace") return `Static model · ${event.kind}`;
  const labels: Record<VisualEvent["kind"], string> = {
    allocation: "Allocate memory",
    "loop-check": "Check control flow",
    "memory-read": "Read memory",
    "variable-write": "Update variable",
    output: "Write output",
    operation: "Execute operation",
    call: "Observe call",
    diagnostic: "Inspect diagnostic",
    complete: "Observed completion",
  };
  return labels[event.kind];
}

function eventTone(kind: VisualEvent["kind"]): string {
  if (kind === "diagnostic") return "border-[#efb2a7] bg-[#fff2ef] text-[#a33a2b]";
  if (kind === "call") return "border-[#ddcfee] bg-[#fbf7ff] text-[#6a4c93]";
  if (kind === "variable-write" || kind === "allocation") return "border-[#f0d18a] bg-[#fff8e8] text-[#8a5a22]";
  if (kind === "output" || kind === "complete") return "border-[#b9d9c3] bg-[#f4fbf5] text-[#1f7a5c]";
  return "border-[#cbdcf2] bg-[#f5f9ff] text-[#315d8f]";
}

function ArrayRenderer({ frame, evidence }: { frame?: VisualFrame; evidence: string }) {
  if (!frame?.array) return null;
  return (
    <div className="mt-3" aria-label="Algorithm Arena array renderer">
      <p className="text-[10px] font-black uppercase tracking-[0.14em] text-[#718077]">{frame.array.name} · {evidence} structure</p>
      <div className="mt-2 flex flex-wrap gap-2">
        {frame.array.values.map((value, index) => (
          <div key={`${frame.array?.name}-${index}`} data-arena-cell className={`min-w-14 rounded-xl border p-2 text-center transition-colors ${frame.array?.activeIndex === index ? "border-[#d6a553] bg-[#fff8e8]" : "border-[#dbe9df] bg-white"}`}>
            <div className="font-mono text-[10px] text-[#718077]">[{index}]</div>
            <div className="mt-1 font-mono text-sm font-black text-[#17211b]">{value}</div>
          </div>
        ))}
      </div>
    </div>
  );
}

function StructureRenderer({ family, frame, event, evidence, events, index }: { family: ArenaFamily; frame?: VisualFrame; event?: VisualEvent; evidence: string; events: VisualEvent[]; index: number }) {
  const runtimeValue = event?.kind === "variable-write" && event.evidence === "runtime-trace" ? event.payload?.value : undefined;
  const observed = events.slice(0, index + 1).filter(item => item.evidence === "runtime-trace");
  const calls = observed.filter((item) => item.kind === "call").map((item) => item.label.replace(/^Observed\s+/i, "")).slice(-8);
  const allocations = observed.filter((item) => item.kind === "allocation").map((item) => ({
    size: item.payload?.size ?? item.payload?.length ?? "unknown",
    reported: item.payload?.value,
  })).slice(-8);
  return (
    <div className="rounded-2xl border border-[#dbe9df] bg-[#fbfdfb] p-4" aria-label="Algorithm Arena semantic renderer">
      <div className="flex items-center justify-between gap-3">
        <p className="text-[11px] font-black uppercase tracking-[0.16em] text-[#718077]">Semantic renderer</p>
        <span className="rounded-full border border-[#cbdcf2] bg-[#f5f9ff] px-2 py-1 text-[10px] font-black text-[#315d8f]">{familyLabels[family]}</span>
      </div>
      <ArrayRenderer frame={frame} evidence={evidence} />
      {calls.length > 0 && <div className="mt-3 rounded-xl border border-[#ddcfee] bg-[#fbf7ff] p-3" aria-label="Observed call history renderer"><p className="text-[10px] font-black uppercase tracking-[0.14em] text-[#6a4c93]">Observed call history</p><div className="mt-2 space-y-1">{calls.map((name, stackIndex) => <div key={`${name}-${stackIndex}`} data-arena-stack className="rounded-lg border border-[#ddcfee] bg-white px-2.5 py-2 font-mono text-xs text-[#6a4c93]">call {stackIndex + 1} · {name}</div>)}</div></div>}
      {allocations.length > 0 && <div className="mt-3 rounded-xl border border-[#cbdcf2] bg-[#f5f9ff] p-3" aria-label="Observed allocation reports"><p className="text-[10px] font-black uppercase tracking-[0.14em] text-[#315d8f]">Observed allocation reports</p><div className="mt-2 grid gap-2 sm:grid-cols-2">{allocations.map((allocation, allocationIndex) => <div key={`${allocationIndex}-${allocation.size}`} data-arena-heap className="rounded-lg border border-[#cbdcf2] bg-white px-2.5 py-2 font-mono text-xs text-[#315d8f]">report {allocationIndex + 1} · reported size {String(allocation.size)}{allocation.reported !== undefined ? ` · ${String(allocation.reported)}` : ""}</div>)}</div></div>}
      {runtimeValue !== undefined && (
        <div className="mt-3 rounded-xl border border-[#cfe2d4] bg-white p-3">
          <p className="text-[10px] font-black uppercase tracking-[0.14em] text-[#718077]">Observed value</p>
          <p className="mt-1 break-words font-mono text-sm font-bold text-[#1f7a5c]">{String(runtimeValue)}</p>
        </div>
      )}
      {!frame?.array && runtimeValue === undefined && (
        <p className="mt-3 rounded-xl border border-dashed border-[#dbe9df] p-3 text-xs leading-5 text-[#718077]">
          This pattern is recognized from the source, but this run has not emitted structure-specific evidence yet. The arena will not invent stack, heap or graph state.
        </p>
      )}
    </div>
  );
}

export default function AlgorithmArena({ source, trace, runtimeTrace }: AlgorithmArenaProps) {
  const arenaRef = useRef<HTMLDivElement>(null);
  const family = useMemo(() => inferFamily(source, trace), [source, trace]);
  const events = useMemo(() => runtimeTrace?.events.length ? runtimeTrace.events : trace.events, [runtimeTrace, trace.events]);
  const evidence = runtimeTrace?.events.length ? runtimeTrace.evidence : trace.evidence;
  const [index, setIndex] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [direction, setDirection] = useState<1 | -1>(1);
  const eventsKey = JSON.stringify([trace.runId, trace.codeHash, evidence, events]);
  const event = events[index];

  useEffect(() => {
    setIndex(0);
    setPlaying(false);
    setDirection(1);
  }, [eventsKey]);

  useEffect(() => {
    if (!playing || events.length < 2) return;
    const timer = window.setInterval(() => {
      setIndex((current) => {
        const next = current + direction;
        if (next < 0 || next >= events.length) {
          setPlaying(false);
          return direction < 0 ? 0 : events.length - 1;
        }
        return next;
      });
    }, 667);
    return () => window.clearInterval(timer);
  }, [direction, events.length, playing]);

  useEffect(() => {
    const root = arenaRef.current;
    if (!root || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    let cancelled = false;
    void import("gsap").then(({ gsap }) => {
      if (cancelled || !arenaRef.current) return;
      gsap.fromTo(arenaRef.current.querySelectorAll("[data-arena-cell]"), { y: 8, opacity: .45 }, { y: 0, opacity: 1, duration: .32, stagger: .035, ease: "power2.out", overwrite: true });
      gsap.fromTo(arenaRef.current.querySelectorAll("[data-arena-stack], [data-arena-heap]"), { x: 10, opacity: .4 }, { x: 0, opacity: 1, duration: .28, stagger: .04, ease: "power2.out", overwrite: true });
      gsap.fromTo(arenaRef.current.querySelector('[data-arena-event]'), { x: -8, opacity: .55 }, { x: 0, opacity: 1, duration: .28, ease: "power2.out", overwrite: true });
    });
    return () => { cancelled = true; };
  }, [index, event?.id]);

  const handleKeyDown = (keyboardEvent: KeyboardEvent<HTMLElement>) => {
    if (keyboardEvent.target !== keyboardEvent.currentTarget) return;
    if (keyboardEvent.key === "ArrowRight") { keyboardEvent.preventDefault(); setPlaying(false); setIndex((current) => Math.min(Math.max(0, events.length - 1), current + 1)); }
    if (keyboardEvent.key === "ArrowLeft") { keyboardEvent.preventDefault(); setPlaying(false); setIndex((current) => Math.max(0, current - 1)); }
    if (keyboardEvent.key === " ") { keyboardEvent.preventDefault(); setPlaying((current) => !current); }
  };

  // Static source frames are never relabeled as runtime evidence. A runtime
  // trace gets a structure renderer only from its own bounded event payloads.
  const frame = evidence === "static-analysis" ? frameForVisualEvent(trace.frames, event) : undefined;
  const stepLabel = events.length ? `${index + 1} / ${events.length}` : "0 / 0";

  return (
    <section ref={arenaRef} tabIndex={0} onKeyDown={handleKeyDown} className="mt-5 border-t border-[#e3ece5] pt-4 outline-none focus-visible:ring-2 focus-visible:ring-[#386bff]" aria-label="BountyForge Algorithm Arena" aria-description="Use left and right arrows to change events. Use space to play or pause.">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <p className="text-xs font-black uppercase tracking-[0.18em] text-[#1f7a5c]">Algorithm Arena · universal event stage</p>
          <p className="mt-1 text-xs leading-5 text-[#526158]">One bounded timeline drives the structure renderer. Source interpretation and runtime evidence stay visibly separate.</p>
        </div>
        <span className="rounded-full border border-[#b9d9c3] bg-[#f4fbf5] px-2.5 py-1 text-[10px] font-black text-[#1f7a5c]">{evidence}</span>
      </div>

      <div className="mt-4 grid gap-3 lg:grid-cols-[0.85fr_1.15fr]">
        <div data-arena-event className="rounded-2xl border border-[#dbe9df] bg-[#fbfdfb] p-4">
          <p className="text-[10px] font-black uppercase tracking-[0.14em] text-[#718077]">Current event</p>
          <p className="mt-2 text-sm font-black text-[#17211b]">{eventTitle(event)}</p>
          <p className="mt-1 text-xs leading-5 text-[#526158]">{event?.label || "No bounded event is available for this draft."}</p>
          {event?.line && <p className="mt-2 font-mono text-[10px] text-[#718077]">source line {event.line} · {event.evidence}</p>}
        </div>
        <StructureRenderer family={family} frame={frame} event={event} evidence={evidence} events={events} index={index} />
      </div>

      <div className="mt-4" aria-label="Algorithm Arena playback controls">
        <div className="flex flex-wrap items-center gap-2">
          <button type="button" onClick={() => { setPlaying(false); setDirection(-1); setIndex((current) => Math.max(0, current - 1)); }} className="rounded-lg border border-[#dbe9df] p-2 text-[#526158] hover:border-[#1f7a5c]" aria-label="Previous arena event"><ChevronLeft size={15} /></button>
          <button type="button" onClick={() => { setDirection(1); setPlaying((current) => !current); }} className="inline-flex items-center gap-2 rounded-lg bg-[#1f7a5c] px-3 py-2 text-xs font-bold text-white hover:bg-[#185d46]" aria-label={playing && direction === 1 ? "Pause algorithm replay" : "Play algorithm replay"}>{playing && direction === 1 ? <Pause size={14} /> : <Play size={14} />} {playing && direction === 1 ? "Pause" : "Play"} · 1.5×</button>
          <button type="button" onClick={() => { setDirection(-1); setIndex((current) => current <= 0 ? Math.max(0, events.length - 1) : current); setPlaying(true); }} className="inline-flex items-center gap-2 rounded-lg border border-[#d6a553]/50 bg-[#fff8e8] px-3 py-2 text-xs font-bold text-[#8a5a22] hover:border-[#d6a553]" aria-label="Reverse algorithm replay"><RotateCcw size={14} /> Reverse</button>
          <button type="button" onClick={() => { setPlaying(false); setDirection(1); setIndex((current) => Math.min(Math.max(0, events.length - 1), current + 1)); }} className="rounded-lg border border-[#dbe9df] p-2 text-[#526158] hover:border-[#1f7a5c]" aria-label="Next arena event"><ChevronRight size={15} /></button>
          <span className="text-xs text-[#718077]">Arena step {stepLabel}</span>
        </div>
        <input type="range" min="0" max={Math.max(0, events.length - 1)} value={Math.min(index, Math.max(0, events.length - 1))} onChange={(next) => { setPlaying(false); setDirection(1); setIndex(Number(next.target.value)); }} className="mt-3 w-full accent-[#1f7a5c]" aria-label="Algorithm Arena timeline" />
        <div className="mt-3 grid max-h-40 gap-1.5 overflow-y-auto pr-1 sm:grid-cols-2" aria-label="Algorithm Arena event steps">
          {events.slice(0, 64).map((item, itemIndex) => <button key={item.id} type="button" aria-current={itemIndex === index ? "step" : undefined} onClick={() => { setPlaying(false); setIndex(itemIndex); }} className={`flex items-center gap-2 rounded-lg border px-2.5 py-2 text-left text-[11px] font-bold transition-transform hover:translate-x-0.5 ${itemIndex === index ? "border-[#386bff] bg-[#eef3ff] text-[#1b3f83] shadow-sm" : eventTone(item.kind)}`}><span className="grid h-5 w-5 shrink-0 place-items-center rounded-full bg-white/80 font-mono text-[10px]">{itemIndex + 1}</span><span className="truncate">{item.kind}</span>{item.line && <span className="ml-auto font-mono text-[10px] opacity-70">L{item.line}</span>}</button>)}
        </div>
      </div>
    </section>
  );
}

