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
  runtime: "border-emerald-300 bg-emerald-50 text-emerald-900",
  observed: "border-violet-300 bg-violet-50 text-violet-900",
  static: "border-blue-300 bg-blue-50 text-blue-900",
  reference: "border-amber-300 bg-amber-50 text-amber-950",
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
