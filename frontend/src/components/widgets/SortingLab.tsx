import { useCallback, useMemo, useState } from "react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";
import {
  ArrayCell,
  ExecutionCursor,
  OperationCounter,
  RangeHighlight,
} from "@/components/visual-primitives";

export interface SortingLabProps {
  skillId?: string;
  sessionId?: string | null;
  sessionStudentId?: string | null;
  parameters?: Record<string, unknown>;
  onAction?: (action: string, payload: Record<string, unknown>) => void;
  className?: string;
}

const MAX_ARRAY_SIZE = 12;

const bubbleSortTrace = (array: number[]) => {
  const frames: Array<{
    type: "compare" | "swap" | "sorted";
    i: number;
    j: number;
    array: number[];
    pass: number;
  }> = [];
  const a = array.slice();
  let n = a.length;
  let pass = 0;
  let sorted = false;
  while (!sorted) {
    sorted = true;
    for (let i = 0; i < n - 1; i++) {
      frames.push({ type: "compare", i, j: i + 1, array: a.slice(), pass });
      if (a[i] > a[i + 1]) {
        [a[i], a[i + 1]] = [a[i + 1], a[i]];
        frames.push({ type: "swap", i, j: i + 1, array: a.slice(), pass });
        sorted = false;
      }
    }
    n--;
    pass++;
  }
  frames.push({ type: "sorted", i: -1, j: -1, array: a.slice(), pass: pass - 1 });
  return frames;
};

type SortingFrame = NonNullable<ReturnType<typeof bubbleSortTrace>>[number];

const SortingLab = ({
  skillId,
  sessionId,
  sessionStudentId,
  parameters,
  onAction,
  className,
}: SortingLabProps) => {
  const defaultArray = [38, 27, 43, 3, 9, 82, 10];
  const initialArray = Array.isArray(parameters?.array)
    ? (parameters.array as number[]).slice()
    : defaultArray;
  const [array, setArray] = useState<number[]>(initialArray);
  const [stepIndex, setStepIndex] = useState(0);
  const [predictions, setPredictions] = useState<Set<number>>(new Set());

  // Frames are derived from the current array — recomputed whenever array changes.
  // This ensures input changes persist and regenerate the simulation.
  const frames = useMemo<SortingFrame[]>(() => bubbleSortTrace(array), [array]);

  const current = frames[stepIndex];
  const isLast = stepIndex >= frames.length - 1;
  const currentArray = current ? current.array : array;

  // Counters derived from the current simulation frame only.
  const comparisons = useMemo(
    () => frames.slice(0, stepIndex + 1).filter((f) => f.type === "compare").length,
    [frames, stepIndex]
  );
  const swaps = useMemo(
    () => frames.slice(0, stepIndex + 1).filter((f) => f.type === "swap").length,
    [frames, stepIndex]
  );

  // Sorted suffix = number of completed passes (elements bubbled to final position).
  // In bubble sort, after each complete pass, the largest unsorted element is placed
  // at the end. The 'pass' field tracks which pass each frame belongs to.
  const sortedSuffix = useMemo(() => {
    if (!current) return 0;
    // The current frame's pass number indicates how many complete passes have finished.
    // All elements from index (array.length - pass) onwards are in their final sorted position.
    return current.pass;
  }, [current, currentArray.length]);

  const stepForward = useCallback(() => {
    if (isLast) return;
    setStepIndex((i) => i + 1);
    onAction?.("step_forward", {
      step: stepIndex + 1,
      type: frames[stepIndex + 1].type,
      i: frames[stepIndex + 1].i,
      j: frames[stepIndex + 1].j,
    });
  }, [isLast, stepIndex, frames, onAction]);

  const stepBackward = useCallback(() => {
    if (stepIndex <= 0) return;
    setStepIndex((i) => i - 1);
    onAction?.("step_backward", {
      step: stepIndex - 1,
      type: frames[stepIndex - 1].type,
      i: frames[stepIndex - 1].i,
      j: frames[stepIndex - 1].j,
    });
  }, [stepIndex, frames, onAction]);

  const reset = useCallback(() => {
    setStepIndex(0);
    setPredictions(new Set());
    onAction?.("reset", { array });
  }, [array, onAction]);

  const handleInputChange = useCallback(
    (value: string) => {
      const parsed = value
        .split(",")
        .map((v) => Number(v.trim()))
        .filter((v) => !Number.isNaN(v))
        .slice(0, MAX_ARRAY_SIZE);
      if (parsed.length === 0 || (parsed.length === array.length && parsed.every((v, i) => v === array[i]))) return;
      setArray(parsed);
      setStepIndex(0);
      setPredictions(new Set());
      onAction?.("change_input", { array: parsed });
    },
    [array, onAction]
  );

  // Student predicts which indices will be compared next, before revealing.
  const submitPrediction = useCallback(
    (i: number, j: number) => {
      if (!current || current.type !== "compare") return;
      const next = frames[stepIndex + 1];
      const correct =
        next &&
        next.type === "compare" &&
        next.i === i &&
        next.j === j;
      setPredictions((prev) => {
        const nextSet = new Set(prev);
        nextSet.add(stepIndex);
        return nextSet;
      });
      onAction?.("predict_next", {
        step: stepIndex,
        predictedI: i,
        predictedJ: j,
        correct,
        actualI: next?.i,
        actualJ: next?.j,
      });
    },
    [current, stepIndex, frames, onAction]
  );

  const isPredictionSubmitted = stepIndex > 0 && predictions.has(stepIndex - 1);

  // Scored activities MUST have an authorized server session.
  // If this widget is used in a scored context without a session, show an error.
  const isScored = parameters?.scored === true;
  const sessionError = isScored && (!sessionId || !sessionStudentId)
    ? "This scored activity requires an authorized server session. Please refresh the lesson."
    : null;

  return (
    <Card tone="coding" interactive className={["max-w-2xl mx-auto", className].filter(Boolean).join(" ")}>
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="font-bold text-text-primary text-sm">Bubble Sort Laboratory</h3>
            <p className="text-xs text-text-muted">
              Manipulate the input, step through comparisons and swaps, and
              discover why comparisons dominate the cost.
            </p>
          </div>
          <span className="text-xs font-mono text-text-muted bg-white px-2 py-1 rounded">
            O(n²)
          </span>
        </div>
      </div>

      {sessionError && (
        <div className="m-4 p-3 rounded-lg border border-rose-400/30 bg-rose-500/5 text-xs text-rose-600">
          {sessionError}
        </div>
      )}

      <div className="p-6">
        <div className="flex flex-col lg:flex-row gap-6">
          <div className="flex-1 min-w-0">
            <div className="mb-4">
              <label className="text-[10px] font-bold text-text-muted uppercase tracking-wider mb-2 block">
                Input array (comma-separated, max {MAX_ARRAY_SIZE})
              </label>
              <input
                className="w-full px-3 py-2 rounded-lg border border-border bg-white text-sm text-text-primary focus:outline-none focus:ring-2 focus:ring-primary"
                value={array.join(", ")}
                onChange={(e) => handleInputChange(e.target.value)}
                maxLength={String(MAX_ARRAY_SIZE * 3).length}
                disabled={sessionError !== null}
              />
            </div>

            <div className="h-48 flex items-end gap-2 border-b border-border pb-4 relative overflow-hidden">
              {current && current.type === "compare" && (
                <RangeHighlight
                  start={0}
                  end={currentArray.length - 1}
                  label="active pass"
                  tone="active"
                  className="pointer-events-none"
                />
              )}
              {currentArray.map((v, i) => (
                <ArrayCell
                  key={i}
                  value={v}
                  index={i}
                  highlighted={
                    current?.type === "compare" &&
                    (i === current.i || i === current.j)
                  }
                  compared={current?.type === "compare" && (i === current.i || i === current.j)}
                  sorted={
                    current?.type === "sorted" ||
                    i >= currentArray.length - sortedSuffix
                  }
                  active={current?.type === "swap" && (i === current.i || i === current.j)}
                />
              ))}
              {current && current.i >= 0 && (
                <ExecutionCursor
                  x={Math.max(0, current.i * 60 - 10)}
                  y={-44}
                  label="cursor"
                  tone="primary"
                />
              )}
            </div>

            {current && current.type === "compare" && !isLast && !isPredictionSubmitted && (
              <div className="mt-3 p-3 rounded-lg border border-primary/30 bg-primary/5">
                <p className="text-[10px] font-bold text-text-primary uppercase tracking-wider mb-2">
                  Predict the next comparison
                </p>
                <div className="flex gap-2">
                  {currentArray.map((_, i) => (
                    <Button
                      key={i}
                      variant="outline"
                      size="xs"
                      onClick={() => submitPrediction(i, i + 1)}
                      disabled={i === currentArray.length - 1}
                    >
                      {i}
                    </Button>
                  ))}
                </div>
                <p className="text-[10px] text-text-muted mt-2">
                  Select which index will be compared next.
                </p>
              </div>
            )}

            {isPredictionSubmitted && current && current.type === "compare" && (
              <div className="mt-3 p-3 rounded-lg border border-emerald-200 bg-emerald-50/50">
                <p className="text-[10px] font-bold text-emerald-800 mb-1">
                  Prediction recorded for step {stepIndex}.
                </p>
              </div>
            )}

            <div className="flex gap-3 mt-4">
              <Button variant="outline" size="sm" onClick={stepBackward} disabled={stepIndex <= 0}>
                Previous
              </Button>
              <Button variant="outline" size="sm" onClick={stepForward} disabled={isLast}>
                Next operation
              </Button>
              <Button variant="ghost" size="sm" onClick={reset}>
                Reset
              </Button>
            </div>
          </div>

          <div className="w-full lg:w-64 space-y-3">
            <OperationCounter label="Comparisons" value={comparisons} tone="neutral" />
            <OperationCounter label="Swaps" value={swaps} tone="warn" />
            <div className="rounded-lg border border-border bg-surface p-3 text-[11px]">
              <div className="flex justify-between mb-1">
                <span className="text-text-muted">Position</span>
                <span className="text-text-primary">
                  {stepIndex + 1} / {frames.length}
                </span>
              </div>
              {isLast && (
                <div className="text-[10px] text-emerald-600 font-medium mt-1">
                  Array sorted — comparisons: {comparisons}, swaps: {swaps}
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    </Card>
  );
};

export default SortingLab;