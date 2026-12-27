import { useEffect, useMemo, useState } from "react";

import LessonLearningHandoff from "../LessonLearningHandoff";
import TraceControls from "../TraceControls";
import VisualState from "../VisualState";
import { clampCursor } from "../../../utils/learningTimeline.mjs";
import {
  maxFixedWindow,
  SLIDING_WINDOW_VALUES,
  slidingWindowFrames,
} from "./slidingWindowEvidence";

const LESSON_SLUG = "dsa.sliding_window.max_sum.01";

type Feedback = { kind: "success" | "error"; message: string };

/**
 * One authored DSA slice: the learner changes k, predicts the maximum sum,
 * receives deterministic misconception feedback, then gets the canonical
 * independent-evidence handoff. It never writes mastery or rewards locally.
 */
export default function SlidingWindowLab() {
  const [windowSize, setWindowSize] = useState(3);
  const [index, setIndex] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [speed, setSpeed] = useState(1.5);
  const [prediction, setPrediction] = useState("");
  const [feedback, setFeedback] = useState<Feedback | null>(null);
  const [passed, setPassed] = useState(false);
  const frames = useMemo(() => slidingWindowFrames(windowSize), [windowSize]);
  const cursor = clampCursor(index, frames.length);
  const frame = frames[cursor];
  const best = maxFixedWindow(SLIDING_WINDOW_VALUES, windowSize);

  useEffect(() => {
    if (!playing || cursor >= frames.length - 1) {
      if (cursor >= frames.length - 1) setPlaying(false);
      return undefined;
    }
    const timer = window.setTimeout(() => setIndex((current) => current + 1), 1200 / speed);
    return () => window.clearTimeout(timer);
  }, [cursor, frames.length, playing, speed]);

  const changeWindowSize = (value: number) => {
    setPlaying(false);
    setWindowSize(value);
    setIndex(0);
    setPrediction("");
    setFeedback(null);
    setPassed(false);
  };

  const checkPrediction = () => {
    const value = Number(prediction.trim());
    if (!prediction.trim() || !Number.isInteger(value)) {
      setFeedback({ kind: "error", message: "Enter a whole-number sum before checking your prediction." });
      return;
    }
    if (value !== best.sum) {
      setPassed(false);
      setFeedback({
        kind: "error",
        message: "Not yet. Keep the window size fixed: subtract the outgoing value before adding the incoming value, then compare every window.",
      });
      return;
    }
    setPlaying(false);
    setIndex(frames.length - 1);
    setPassed(true);
    setFeedback({
      kind: "success",
      message: `Correct. You kept the best sum while sliding a window of ${windowSize}.`,
    });
  };

  if (!frame) return null;

  return (
    <section className="foundation-visual my-4 space-y-4 overflow-hidden p-3 sm:p-4" aria-label="Fixed sliding window lab">
      <header className="space-y-2">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <p className="text-xs font-mono font-semibold uppercase tracking-wide text-slate-600">BountyCode / DSA visual lab</p>
            <h3 className="mt-1 text-lg font-semibold text-slate-900">Slide one fixed window, keep the best sum</h3>
          </div>
          <span className="rounded-full border border-amber-300 bg-amber-50 px-2.5 py-1 text-xs font-semibold text-amber-950" data-testid="evidence-kind">
            Reference execution
          </span>
        </div>
        <p className="text-sm text-slate-700" data-testid="evidence-source">
          Source: authored BountyCode lesson trace: {LESSON_SLUG}. The trace is deterministic teaching material; your prediction is checked separately.
        </p>
      </header>

      <div className="rounded-xl border border-slate-200 bg-white p-3">
        <label className="block text-sm font-semibold" htmlFor="sliding-window-size">Manipulate the window size</label>
        <div className="mt-2 flex items-center gap-3">
          <input
            id="sliding-window-size"
            aria-label="Window size"
            className="w-full accent-emerald-700"
            type="range"
            min={2}
            max={4}
            step={1}
            value={windowSize}
            onChange={(event) => changeWindowSize(Number(event.target.value))}
          />
          <strong className="min-w-16 text-right font-mono">k = {windowSize}</strong>
        </div>
        <p className="mt-2 text-xs text-slate-600">The array stays [2, 1, 5, 1, 3, 2]; only the fixed window width changes.</p>
      </div>

      <div className="flex items-center justify-between gap-2 text-xs text-slate-600">
        <span>Step {cursor + 1} of {frames.length}</span>
        <span className="font-medium text-slate-800">{frame.title}</span>
      </div>
      <VisualState cells={frame.cells} layout="array" output={frame.output} label="Sliding window execution state" />
      <p className="foundation-narration p-3 text-sm leading-relaxed text-slate-800" aria-live="polite">{frame.narration}</p>
      <TraceControls
        index={cursor}
        length={frames.length}
        playing={playing}
        speed={speed}
        onSpeed={setSpeed}
        onMove={(next) => { setPlaying(false); setIndex(clampCursor(next, frames.length)); }}
        onReset={() => { setPlaying(false); setIndex(0); }}
        onToggle={() => { if (playing) setPlaying(false); else { if (cursor >= frames.length - 1) setIndex(0); setPlaying(true); } }}
      />

      <div className="space-y-3 border-t border-slate-200 pt-4">
        <label className="block text-sm font-semibold" htmlFor="sliding-window-prediction">Predict the maximum sum</label>
        <div className="flex flex-wrap gap-2">
          <input
            id="sliding-window-prediction"
            aria-label="Maximum sum prediction"
            className="min-w-0 flex-1 rounded-lg border bg-transparent p-2 text-sm"
            inputMode="numeric"
            value={prediction}
            onChange={(event) => { setPrediction(event.target.value); setFeedback(null); setPassed(false); }}
          />
          <button type="button" className="rounded-lg bg-emerald-800 px-3 py-2 text-sm font-semibold text-white disabled:bg-slate-200 disabled:text-slate-600" disabled={!prediction.trim()} onClick={checkPrediction}>
            Check prediction
          </button>
        </div>
        {feedback && <p role={feedback.kind === "error" ? "alert" : "status"} className={feedback.kind === "error" ? "rounded-lg bg-red-50 p-3 text-sm text-red-800" : "rounded-lg bg-emerald-50 p-3 text-sm text-emerald-900"}>{feedback.message}</p>}
      </div>

      {passed && <LessonLearningHandoff lessonSlug={LESSON_SLUG} entry="teaching" />}
    </section>
  );
}
