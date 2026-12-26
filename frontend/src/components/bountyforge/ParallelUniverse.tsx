import { useEffect, useMemo, useState } from "react";
import { ChevronLeft, ChevronRight, Pause, Play } from "lucide-react";
import { buildCompilerVisualTrace, type CompilerVisualTrace, type VisualFrame } from "../../services/compilerVisualization";

type ParallelUniverseProps = {
  trace: CompilerVisualTrace;
};

function frameFor(frames: VisualFrame[], index: number): VisualFrame | null {
  return frames[Math.min(index, Math.max(0, frames.length - 1))] ?? null;
}

function frameTone(kind: VisualFrame["kind"]): string {
  if (kind === "error") return "border-[#e2b3a5] bg-[#fff0ed]";
  if (kind === "warning") return "border-[#f1d5a4] bg-[#fffaf0]";
  if (kind === "complete") return "border-[#b9d9c3] bg-[#f4fbf5]";
  return "border-[#dbe9df] bg-white";
}

function Universe({ label, frame }: { label: string; frame: VisualFrame | null }) {
  if (!frame) return <div className="rounded-2xl border border-dashed border-[#dbe9df] p-4 text-sm text-[#718077]">No frame at this position.</div>;
  return (
    <div className={`rounded-2xl border p-4 ${frameTone(frame.kind)}`}>
      <div className="flex items-center justify-between gap-2">
        <p className="text-[10px] font-black uppercase tracking-[0.16em] text-[#718077]">{label}</p>
        <span className="rounded-full bg-white/70 px-2 py-1 text-[10px] font-bold text-[#526158]">{frame.kind}</span>
      </div>
      <h4 className="mt-3 text-sm font-black text-[#17211b]">{frame.title}</h4>
      <p className="mt-1 text-xs leading-5 text-[#526158]">{frame.detail}</p>
      {frame.line && <p className="mt-3 font-mono text-[10px] text-[#718077]">Source line {frame.line}</p>}
      {Object.keys(frame.variables).length > 0 && <div className="mt-3 flex flex-wrap gap-2">{Object.entries(frame.variables).map(([name, value]) => <span key={name} className="rounded-lg border border-[#dbe9df] bg-white/80 px-2 py-1 font-mono text-[10px] text-[#526158]">{name}={value}</span>)}</div>}
    </div>
  );
}

export default function ParallelUniverse({ trace }: ParallelUniverseProps) {
  const suggestion = trace.suggestion;
  const corrected = useMemo(() => {
    if (!suggestion) return null;
    return buildCompilerVisualTrace({
      language: trace.language,
      source: suggestion.code,
      runId: `${trace.runId}:corrected`,
    });
  }, [suggestion, trace.language, trace.runId]);
  const [index, setIndex] = useState(0);
  const [playing, setPlaying] = useState(false);

  useEffect(() => {
    setIndex(0);
    setPlaying(false);
  }, [trace.codeHash, suggestion?.code]);

  useEffect(() => {
    if (!playing || !corrected) return;
    const last = Math.max(trace.frames.length, corrected.frames.length) - 1;
    if (last <= 0) return;
    const timer = window.setInterval(() => {
      setIndex((current) => {
        if (current >= last) {
          setPlaying(false);
          return current;
        }
        return current + 1;
      });
    }, 667);
    return () => window.clearInterval(timer);
  }, [playing, corrected, trace.frames.length]);

  if (!suggestion || !corrected) return null;
  const last = Math.max(trace.frames.length, corrected.frames.length) - 1;
  const originalFrame = frameFor(trace.frames, index);
  const correctedFrame = frameFor(corrected.frames, index);

  return (
    <section className="mt-5 border-t border-[#e3ece5] pt-4" aria-label="BountyForge parallel universe comparison">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <p className="text-xs font-black uppercase tracking-[0.18em] text-[#1f7a5c]">Parallel Universe · correction replay</p>
          <p className="mt-1 text-xs leading-5 text-[#526158]">The same deterministic lens is stepped through the draft and the suggested correction. This is static-analysis evidence, not a runtime result.</p>
        </div>
        <span className="rounded-full border border-[#d6a553]/40 bg-[#fff8e8] px-2.5 py-1 text-[10px] font-black text-[#8a5a22]">assisted correction</span>
      </div>
      <div className="mt-3 rounded-xl border border-[#f1d5a4] bg-[#fffaf0] p-3 text-xs leading-5 text-[#8a5a22]">Applying the correction changes only the local editor draft. It does not submit code, change grading state or prove mastery.</div>
      <div className="mt-4 grid gap-3 lg:grid-cols-2">
        <Universe label="Incorrect draft" frame={originalFrame} />
        <Universe label="Suggested correction" frame={correctedFrame} />
      </div>
      <div className="mt-4" aria-label="Parallel universe controls">
        <div className="flex flex-wrap items-center gap-2">
          <button type="button" onClick={() => { setPlaying(false); setIndex((current) => Math.max(0, current - 1)); }} className="rounded-lg border border-[#dbe9df] p-2 text-[#526158] hover:border-[#1f7a5c]" aria-label="Previous correction frame"><ChevronLeft size={15} /></button>
          <button type="button" onClick={() => setPlaying((current) => !current)} className="inline-flex items-center gap-2 rounded-lg bg-[#1f7a5c] px-3 py-2 text-xs font-bold text-white hover:bg-[#185d46]" aria-label={playing ? "Pause correction replay" : "Play correction replay"}>{playing ? <Pause size={14} /> : <Play size={14} />} {playing ? "Pause" : "Play"} · 1.5×</button>
          <button type="button" onClick={() => { setPlaying(false); setIndex((current) => Math.min(last, current + 1)); }} className="rounded-lg border border-[#dbe9df] p-2 text-[#526158] hover:border-[#1f7a5c]" aria-label="Next correction frame"><ChevronRight size={15} /></button>
          <span className="text-xs text-[#718077]">Synchronized step {index + 1} / {last + 1}</span>
        </div>
        <input type="range" min="0" max={last} value={Math.min(index, last)} onChange={(event) => { setPlaying(false); setIndex(Number(event.target.value)); }} className="mt-3 w-full accent-[#1f7a5c]" aria-label="Parallel universe timeline" />
      </div>
    </section>
  );
}
