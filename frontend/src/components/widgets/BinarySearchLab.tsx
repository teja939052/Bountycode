import { useState, useCallback, useMemo } from "react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";
import {
  ArrayCell,
  ExecutionCursor,
  OperationCounter,
  RangeHighlight,
} from "@/components/visual-primitives";

export interface BinarySearchLabProps {
  skillId?: string;
  sessionId?: string | null;
  sessionStudentId?: string | null;
  parameters?: Record<string, unknown>;
  onAction?: (action: string, payload: Record<string, unknown>) => void;
  className?: string;
}

const DEFAULT_ARRAY = [3, 7, 11, 15, 19, 23, 27, 31, 35, 39];
const DEFAULT_TARGET = 23;

const binarySearchTrace = (array: number[], target: number) => {
  const frames: Array<{
    type: "compare" | "found" | "not_found" | "move";
    low: number;
    high: number;
    mid: number;
    array: number[];
    target: number;
    direction?: "left" | "right";
  }> = [];

  let low = 0;
  let high = array.length - 1;

  while (low <= high) {
    const mid = Math.floor((low + high) / 2);
    frames.push({ type: "compare", low, high, mid, array: array.slice(), target });

    if (array[mid] === target) {
      frames.push({ type: "found", low, high, mid, array: array.slice(), target });
      break;
    } else if (array[mid] < target) {
      frames.push({ type: "move", low, high, mid, array: array.slice(), target, direction: "right" });
      low = mid + 1;
    } else {
      frames.push({ type: "move", low, high, mid, array: array.slice(), target, direction: "left" });
      high = mid - 1;
    }
  }

  if (low > high) {
    frames.push({ type: "not_found", low, high, mid: -1, array: array.slice(), target });
  }

  return frames;
};

type SearchFrame = NonNullable<ReturnType<typeof binarySearchTrace>>[number];

const BinarySearchLab = ({
  skillId,
  sessionId,
  sessionStudentId,
  parameters,
  onAction,
  className,
}: BinarySearchLabProps) => {
  const initialArray = Array.isArray(parameters?.array)
    ? parameters.array.filter((v): v is number => typeof v === "number" && Number.isFinite(v)).slice(0, 20).sort((a,b)=>a-b)
    : DEFAULT_ARRAY;
  const initialTarget = typeof parameters?.target === "number" && Number.isFinite(parameters.target) ? parameters.target : DEFAULT_TARGET;

  const [array, setArray] = useState<number[]>(initialArray);
  const [target, setTarget] = useState<number>(initialTarget);
  const frames = useMemo<SearchFrame[]>(() => binarySearchTrace(array, target), [array, target]);
  const [stepIndex, setStepIndex] = useState(0);
  const [predictions, setPredictions] = useState<Set<number>>(new Set());

  const current = frames[stepIndex];
  const isLast = stepIndex >= frames.length - 1;
  const currentArray = current ? current.array : array;

  const comparisons = useMemo(
    () => frames.slice(0, stepIndex + 1).filter((f) => f.type === "compare").length,
    [frames, stepIndex]
  );

  const stepForward = useCallback(() => {
    if (isLast) return;
    setStepIndex((i) => i + 1);
    onAction?.("step_forward", {
      step: stepIndex + 1,
      type: frames[stepIndex + 1].type,
      low: frames[stepIndex + 1].low,
      high: frames[stepIndex + 1].high,
      mid: frames[stepIndex + 1].mid,
    });
  }, [isLast, stepIndex, frames, onAction]);

  const stepBackward = useCallback(() => {
    if (stepIndex <= 0) return;
    setStepIndex((i) => i - 1);
    onAction?.("step_backward", {
      step: stepIndex - 1,
      type: frames[stepIndex - 1].type,
      low: frames[stepIndex - 1].low,
      high: frames[stepIndex - 1].high,
      mid: frames[stepIndex - 1].mid,
    });
  }, [stepIndex, frames, onAction]);

  const reset = useCallback(() => {
    setStepIndex(0);
    setPredictions(new Set());
    onAction?.("reset", { array, target });
  }, [array, target, onAction]);

  const handleArrayChange = useCallback((value: string) => {
    const parsed = value
      .split(",")
      .map((v) => Number(v.trim()))
      .filter((v) => !Number.isNaN(v))
      .slice(0, 20);
    if (parsed.length === 0 || (parsed.length === array.length && parsed.every((v, i) => v === array[i]))) return;
    const sorted = [...parsed].sort((a, b) => a - b);
    setArray(sorted);
    setStepIndex(0);
    setPredictions(new Set());
    onAction?.("change_input", { array: sorted, target });
  }, [array, target, onAction]);

  const handleTargetChange = useCallback((value: string) => {
    const parsed = Number(value);
    if (Number.isNaN(parsed)) return;
    setTarget(parsed);
    setStepIndex(0);
    setPredictions(new Set());
    onAction?.("change_target", { array, target: parsed });
  }, [array, onAction]);

  const submitPrediction = useCallback(
    (predictedMid: number) => {
      if (!current || current.type !== "compare") return;
      const next = frames.slice(stepIndex + 1).find(f => f.type !== "move");
      const correct =
        next &&
        (next.type === "compare" || next.type === "found") &&
        next.mid === predictedMid;
      setPredictions((prev) => {
        const nextSet = new Set(prev);
        nextSet.add(stepIndex);
        return nextSet;
      });
      onAction?.("predict_mid", {
        step: stepIndex,
        predictedMid,
        correct,
        actualMid: next?.mid,
      });
    },
    [current, stepIndex, frames, onAction]
  );

  const isPredictionSubmitted = predictions.has(stepIndex);

  const isScored = parameters?.scored === true;
  const sessionError = isScored && (!sessionId || !sessionStudentId)
    ? "This scored activity requires an authorized server session. Please refresh the lesson."
    : null;

  return (
    <Card tone="coding" interactive className={["max-w-3xl mx-auto", className].filter(Boolean).join(" ")}>
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="font-bold text-text-primary text-sm">Binary Search Laboratory</h3>
            <p className="text-xs text-text-muted">
              Narrow the search interval — discover the logarithmic invariant
            </p>
          </div>
          <span className="text-xs font-mono text-text-muted bg-white px-2 py-1 rounded">
            O(log n)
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
            <div className="flex gap-4 mb-4">
              <div className="flex-1">
                <label className="text-[10px] font-bold text-text-muted uppercase tracking-wider mb-2 block">
                  Sorted array (comma-separated)
                </label>
                <input
                  className="w-full px-3 py-2 rounded-lg border border-border bg-white text-sm text-text-primary focus:outline-none focus:ring-2 focus:ring-primary"
                  value={array.join(", ")}
                  onChange={(e) => handleArrayChange(e.target.value)}
                  disabled={sessionError !== null}
                />
              </div>
              <div className="w-32">
                <label className="text-[10px] font-bold text-text-muted uppercase tracking-wider mb-2 block">
                  Target
                </label>
                <input
                  className="w-full px-3 py-2 rounded-lg border border-border bg-white text-sm text-text-primary focus:outline-none focus:ring-2 focus:ring-primary"
                  type="number"
                  value={target}
                  onChange={(e) => handleTargetChange(e.target.value)}
                  disabled={sessionError !== null}
                />
              </div>
            </div>

            <div className="mb-6 rounded-xl border border-blue-200 bg-blue-50 p-4">
              <div className="flex items-center gap-3">
                <span className="text-blue-600">🎯</span>
                <div className="flex-1">
                  <h4 className="font-bold text-text-primary text-sm mb-1">Target: {target}</h4>
                  <p className="text-xs text-text-muted">
                    Find the target by narrowing the search interval [low, high]
                  </p>
                </div>
                <div className="text-right">
                  <span className="text-xs font-bold text-text-muted">Comparisons:</span>
                  <div className="text-xs font-mono text-blue-600">{comparisons}</div>
                </div>
              </div>
            </div>

            <div className="h-48 flex items-end gap-2 border-b border-border pb-4 relative overflow-hidden">
              {current && current.type === "compare" && (
                <RangeHighlight
                  start={current.low}
                  end={current.high}
                  label="search interval"
                  tone="active"
                  className="pointer-events-none"
                />
              )}
              {currentArray.map((v, i) => {
                const isMid = current && current.type === "compare" && i === current.mid;
                const isLow = current && i === current.low;
                const isHigh = current && i === current.high;
                const isEliminated = i < (current?.low ?? 0) || i > (current?.high ?? currentArray.length - 1);
                const isFound = current && current.type === "found" && i === current.mid;

                return (
                  <ArrayCell
                    key={i}
                    value={v}
                    index={i}
                    highlighted={isMid}
                    compared={isMid}
                    sorted={isFound || isEliminated}
                    active={isLow || isHigh}
                    pivot={isLow || isHigh}
                  />
                );
              })}
              {current && current.type === "compare" && current.mid >= 0 && (
                <ExecutionCursor
                  x={Math.max(0, current.mid * 60 - 10)}
                  y={-44}
                  label="mid"
                  tone="primary"
                />
              )}
            </div>

            {current && current.type === "compare" && !isLast && !isPredictionSubmitted && (
              <div className="mt-3 p-3 rounded-lg border border-primary/30 bg-primary/5">
                <p className="text-[10px] font-bold text-text-primary uppercase tracking-wider mb-2">
                  Predict the mid index
                </p>
                <div className="flex gap-2">
                  {currentArray.map((_, i) => (
                    <Button
                      key={i}
                      variant="outline"
                      size="sm"
                      onClick={() => submitPrediction(i)}
                      disabled={i < current.low || i > current.high}
                    >
                      {i}
                    </Button>
                  ))}
                </div>
                <p className="text-[10px] text-text-muted mt-2">
                  Current interval: [{current.low}, {current.high}]. Select the mid index.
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

            {current && (current.type === "found" || current.type === "not_found") && (
              <div className="mt-3 p-3 rounded-lg border border-emerald-200 bg-emerald-50/50">
                <p className="text-[10px] font-bold text-emerald-800 mb-1">
                  {current.type === "found" ? "Target found!" : "Target not in array"}
                </p>
                <p className="text-xs text-text-muted">
                  {current.type === "found"
                    ? `Found at index ${current.mid} after ${comparisons} comparisons`
                    : `Search exhausted after ${comparisons} comparisons`}
                </p>
              </div>
            )}

            <div className="flex gap-3 mt-4">
              <Button variant="outline" size="sm" onClick={stepBackward} disabled={stepIndex <= 0}>
                Previous
              </Button>
              <Button variant="outline" size="sm" onClick={stepForward} disabled={isLast}>
                Next Step
              </Button>
              <Button variant="ghost" size="sm" onClick={reset}>
                Reset
              </Button>
            </div>
          </div>

          <div className="w-full lg:w-64 space-y-3">
            <OperationCounter label="Comparisons" value={comparisons} tone="neutral" />
            <OperationCounter label="Steps" value={stepIndex + 1} tone="warn" />
            <div className="rounded-lg border border-border bg-surface p-3 text-[11px]">
              <div className="flex justify-between mb-1">
                <span className="text-text-muted">Interval</span>
                <span className="text-text-primary">
                  [{current?.low ?? 0}, {current?.high ?? array.length - 1}]
                </span>
              </div>
              <div className="flex justify-between mb-1">
                <span className="text-text-muted">Mid</span>
                <span className="text-text-primary">
                  {current?.mid >= 0 ? current.mid : "—"}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-text-muted">Mid value</span>
                <span className="text-text-primary">
                  {current?.mid >= 0 && current?.mid < currentArray.length ? currentArray[current.mid] : "—"}
                </span>
              </div>
              {current && (current.type === "found" || current.type === "not_found") && (
                <div className="text-[10px] text-emerald-600 font-medium mt-1">
                  {current.type === "found" ? "Found" : "Not found"} — comparisons: {comparisons}
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    </Card>
  );
};

export default BinarySearchLab;