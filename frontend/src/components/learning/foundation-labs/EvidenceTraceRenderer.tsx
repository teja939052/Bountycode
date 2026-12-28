import gsap from "gsap";
import { useLayoutEffect, useMemo, useRef, useState } from "react";

import { clampCursor } from "../../../utils/learningTimeline.mjs";
import ArrayCell from "../../visual-primitives/ArrayCell";
import VariableBox from "../../visual-primitives/VariableBox";
import TraceControls from "../TraceControls";
import VisualState from "../VisualState";
import type { Frame } from "./contracts";
import "./foundationVisual.css";

export type EvidenceSubject = "array" | "variables" | "control-flow" | "memory" | "timeline";
export type EvidenceKind = "runtime" | "observed" | "static" | "reference";

export type TraceEvidence = {
  kind: EvidenceKind;
  source: string;
  /** Explain what was observed or authored without implying stronger evidence. */
  note: string;
};

export type EvidenceTrace = {
  id: string;
  title: string;
  subject: EvidenceSubject;
  frames: readonly Frame[];
  evidence: TraceEvidence;
  sourceCode?: string;
};

type Props = {
  trace: EvidenceTrace;
  className?: string;
};

const EVIDENCE_LABEL: Record<EvidenceKind, string> = {
  runtime: "Runtime evidence",
  observed: "Observed browser evidence",
  static: "Validated static analysis",
  reference: "Reference execution",
};

const EVIDENCE_STYLE: Record<EvidenceKind, string> = {
  runtime: "border-success/30 bg-success/10 text-success-text",
  observed: "border-info/30 bg-info/10 text-info-text",
  static: "border-info/30 bg-info/10 text-info-text",
  reference: "border-warning/30 bg-warning/10 text-warning-text",
};

function isReducedMotion(): boolean {
  return typeof window !== "undefined" && typeof window.matchMedia === "function"
    ? window.matchMedia("(prefers-reduced-motion: reduce)").matches
    : false;
}

function SubjectFrame({ subject, frame }: { subject: EvidenceSubject; frame: Frame }) {
  const cells = frame.cells;

  if (subject === "array") {
    return (
      <div className="foundation-state overflow-x-auto p-3" data-layout="array" aria-label="Array execution state">
        <div className="flex min-w-max items-end gap-2" data-testid="array-state">
          {cells.map((cell, index) => {
            const active = cell.status === "active" || cell.status === "match" || cell.active;
            return (
              <ArrayCell
                key={`${cell.label}:${index}`}
                index={index}
                value={cell.value}
                active={active}
                highlighted={cell.status === "match"}
                sorted={cell.status === "checked"}
              />
            );
          })}
        </div>
        {frame.output !== undefined && (
          <p className="foundation-output mt-3 p-2 font-mono text-sm whitespace-pre-wrap break-words">
            Output: {frame.output}
          </p>
        )}
      </div>
    );
  }

  if (subject === "variables") {
    return (
      <div className="foundation-state p-3" data-layout="relation" aria-label="Variable execution state">
        <div className="flex flex-wrap gap-2" data-testid="variable-state">
          {cells.map((cell, index) => (
            <VariableBox
              key={`${cell.label}:${index}`}
              name={cell.label}
              value={cell.value}
              highlighted={cell.status === "active" || cell.status === "match" || cell.active}
              changed={cell.status === "match"}
              readonly
            />
          ))}
        </div>
        {frame.output !== undefined && (
          <p className="foundation-output mt-3 p-2 font-mono text-sm whitespace-pre-wrap break-words">
            Output: {frame.output}
          </p>
        )}
      </div>
    );
  }

  return (
    <VisualState
      cells={cells}
      layout={subject === "timeline" ? "timeline" : subject === "memory" ? "relation" : frame.layout ?? "flow"}
      output={frame.output}
      label={`${subject} execution state`}
    />
  );
}

/**
 * Reusable evidence-driven visual renderer for authored foundation traces.
 *
 * This component never invents frames or execution results. The caller must
 * provide a provenance label and a source for every trace, so reference and
 * observed evidence stay visibly distinct to learners.
 */
export default function EvidenceTraceRenderer({ trace, className = "" }: Props) {
  const [index, setIndex] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [speed, setSpeed] = useState(1.5);
  const [reducedMotion, setReducedMotion] = useState(isReducedMotion);
  const stage = useRef<HTMLDivElement>(null);
  const frames = useMemo(() => trace.frames.filter(Boolean), [trace.frames]);
  const cursor = clampCursor(index, frames.length);
  const frame = frames[cursor];
  const atEnd = cursor === frames.length - 1;
  const sourceLines = useMemo(() => trace.sourceCode?.split(/\r?\n/) ?? [], [trace.sourceCode]);
  const sourceLine = frame?.line && frame.line >= 1 && frame.line <= sourceLines.length ? frame.line : null;
  const sourceStart = sourceLine ? Math.max(1, sourceLine - 2) : 0;
  const sourceEnd = sourceLine ? Math.min(sourceLines.length, sourceLine + 2) : 0;

  useLayoutEffect(() => {
    setIndex(0);
    setPlaying(false);
  }, [trace.id]);

  useLayoutEffect(() => {
    if (typeof window === "undefined" || typeof window.matchMedia !== "function") return;
    const query = window.matchMedia("(prefers-reduced-motion: reduce)");
    const update = () => setReducedMotion(query.matches);
    update();
    query.addEventListener?.("change", update);
    return () => query.removeEventListener?.("change", update);
  }, []);

  useLayoutEffect(() => {
    if (!stage.current || reducedMotion || !frame) return;
    const context = gsap.context(() => {
      gsap.fromTo(stage.current, { opacity: 0.72, y: 5 }, { opacity: 1, y: 0, duration: 0.22, ease: "power2.out" });
    }, stage);
    return () => context.revert();
  }, [cursor, frame, reducedMotion]);

  useLayoutEffect(() => {
    if (!playing || !frame || frames.length < 2) return;
    const duration = Math.max(700, Math.min(2400, frame.narration.split(/\s+/).length * 260)) / speed;
    const timer = window.setTimeout(() => {
      if (atEnd) setPlaying(false);
      else setIndex((current) => current + 1);
    }, reducedMotion ? Math.min(duration, 700) : duration);
    return () => window.clearTimeout(timer);
  }, [playing, frame, frames.length, speed, atEnd, reducedMotion]);

  const reset = () => {
    setPlaying(false);
    setIndex(0);
  };

  if (!frame) return null;

  return (
    <section className={`foundation-visual my-4 space-y-4 overflow-hidden p-3 sm:p-4 ${className}`} aria-label={trace.title}>
      <header className="space-y-2">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <p className="text-xs font-mono font-semibold uppercase tracking-wide text-slate-600">BountyForge / visual trace</p>
            <h3 className="mt-1 text-lg font-semibold text-slate-900">{trace.title}</h3>
          </div>
          <span className={`rounded-full border px-2.5 py-1 text-xs font-semibold ${EVIDENCE_STYLE[trace.evidence.kind]}`} data-testid="evidence-kind">
            {EVIDENCE_LABEL[trace.evidence.kind]}
          </span>
        </div>
        <p className="text-sm text-slate-700" data-testid="evidence-source">
          Source: <span className="font-medium">{trace.evidence.source}</span>. {trace.evidence.note}
        </p>
      </header>

      <div ref={stage} key={`${trace.id}:${cursor}`} className="space-y-3" aria-live="polite" data-testid="trace-stage">
        <div className="flex items-center justify-between gap-2 text-xs text-slate-600">
          <span>Step {cursor + 1} of {frames.length}</span>
          <span className="font-medium text-slate-800">{frame.title}</span>
        </div>
        {sourceLine && (
          <div className="overflow-hidden rounded-xl border border-slate-200 bg-slate-950 text-slate-100" data-testid="source-context" aria-label={`Source context around line ${sourceLine}`}>
            <div className="border-b border-white/10 px-3 py-2 text-[10px] font-semibold uppercase tracking-[0.18em] text-slate-400">Source · line {sourceLine}</div>
            <pre className="overflow-x-auto p-3 text-xs leading-6"><code>{Array.from({ length: sourceEnd - sourceStart + 1 }, (_, offset) => {
              const lineNumber = sourceStart + offset;
              return <span key={lineNumber} className={`block rounded px-2 ${lineNumber === sourceLine ? "bg-amber-300/20 text-amber-100" : "text-slate-300"}`}><span className="mr-3 inline-block w-6 select-none text-right text-slate-500">{lineNumber}</span>{sourceLines[lineNumber - 1] || " "}</span>;
            })}</code></pre>
          </div>
        )}
        <SubjectFrame subject={trace.subject} frame={frame} />
        <p className="foundation-narration p-3 text-sm leading-relaxed text-slate-800">{frame.narration}</p>
      </div>

      <TraceControls
        index={cursor}
        length={frames.length}
        playing={playing}
        speed={speed}
        onSpeed={setSpeed}
        onMove={(next) => { setPlaying(false); setIndex(clampCursor(next, frames.length)); }}
        onReset={reset}
        onToggle={() => { if (playing) setPlaying(false); else { if (atEnd) setIndex(0); setPlaying(true); } }}
      />

      <p className="text-xs text-slate-600" data-testid="motion-status">
        {reducedMotion ? "Reduced motion is on; frame changes remain available without animation." : "Playback supports pause, step, replay and 1.5× speed."}
      </p>
    </section>
  );
}

export { SubjectFrame };
