import { useCallback, useMemo, useState } from "react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";
import api from "@/services/api";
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

const bubbleSortSteps = (array: number[]) => {
  const steps: Array<{
    type: "compare" | "swap" | "sorted";
    i: number;
    j: number;
    array: number[];
  }> = [];
  const a = array.slice();
  let n = a.length;
  let sorted = false;
  while (!sorted) {
    sorted = true;
    for (let i = 0; i < n - 1; i++) {
      steps.push({ type: "compare", i, j: i + 1, array: a.slice() });
      if (a[i] > a[i + 1]) {
        [a[i], a[i + 1]] = [a[i + 1], a[i]];
        steps.push({ type: "swap", i, j: i + 1, array: a.slice() });
        sorted = false;
      }
    }
    n--;
  }
  steps.push({ type: "sorted", i: -1, j: -1, array: a.slice() });
  return steps;
};

const SortingLab = ({
  skillId,
  sessionId,
  sessionStudentId,
  parameters,
  onAction,
  className,
}: SortingLabProps) => {
  const inputArray = Array.isArray(parameters?.array)
    ? (parameters.array as number[]).slice()
    : [38, 27, 43, 3, 9, 82, 10];
  const steps = useMemo(() => bubbleSortSteps(inputArray), [inputArray]);
  const [stepIndex, setStepIndex] = useState(0);
  const [comparisons, setComparisons] = useState(0);
  const [swaps, setSwaps] = useState(0);
  const [playing, setPlaying] = useState(false);

  const current = steps[stepIndex];
  const currentArray = current ? current.array : inputArray;
  const isLast = stepIndex >= steps.length - 1;

  const step = useCallback(() => {
    if (isLast) return;
    const next = steps[stepIndex + 1];
    if (!next) return;
    setStepIndex((i) => i + 1);
    if (next.type === "compare") setComparisons((c) => c + 1);
    if (next.type === "swap") setSwaps((s) => s + 1);
    onAction?.("step_forward", { step: stepIndex + 1, type: next.type, i: next.i, j: next.j });
  }, [isLast, stepIndex, steps, onAction]);

  const reset = useCallback(() => {
    setStepIndex(0);
    setComparisons(0);
    setSwaps(0);
    onAction?.("reset", { array: inputArray });
  }, [inputArray, onAction]);

  const handleInputChange = useCallback((value: string) => {
    const parsed = value
      .split(",")
      .map((v) => Number(v.trim()))
      .filter((v) => !Number.isNaN(v));
    if (parsed.length === 0) return;
    const newSteps = bubbleSortSteps(parsed);
    setStepIndex(0);
    setComparisons(0);
    setSwaps(0);
    onAction?.("change_input", { array: parsed });
  }, [onAction]);

  const submitPrediction = useCallback(() => {
    onAction?.("predict_next", { step: stepIndex, i: current?.i, j: current?.j });
  }, [current, onAction, stepIndex]);

  if (sessionId && sessionStudentId && skillId) {
    // ensure server session exists for scored prediction
  }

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

      <div className="p-6">
        <div className="flex flex-col lg:flex-row gap-6">
          <div className="flex-1 min-w-0">
            <div className="mb-4">
              <label className="text-[10px] font-bold text-text-muted uppercase tracking-wider mb-2 block">
                Input array (comma-separated)
              </label>
              <input
                className="w-full px-3 py-2 rounded-lg border border-border bg-white text-sm text-text-primary focus:outline-none focus:ring-2 focus:ring-primary"
                value={inputArray.join(", ")}
                onChange={(e) => handleInputChange(e.target.value)}
              />
            </div>

            <div className="h-48 flex items-end gap-2 border-b border-border pb-4 relative overflow-hidden">
              {/* Range highlight over full working area during passes */}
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
                  highlighted={current?.type === "compare" && (i === current.i || i === current.j)}
                  compared={
                    current?.type === "compare" &&
                    (i === current.i || i === current.j)
                  }
                  sorted={current?.type === "sorted" || i >= currentArray.length - 1 - stepIndex}
                  active={current?.type === "swap" && (i === current.i || i === current.j)}
                />
              ))}
              {current && (
                <ExecutionCursor
                  x={Math.max(0, (current.i * 60) - 10)}
                  y={-40}
                  label="cursor"
                  tone="primary"
                />
              )}
            </div>

            <div className="flex gap-3 mt-4">
              <Button variant="outline" size="sm" onClick={step} disabled={isLast}>
                Next operation
              </Button>
              <Button variant="ghost" size="sm" onClick={reset}>
                Reset
              </Button>
              <Button
                variant="primary"
                size="sm"
                onClick={submitPrediction}
                disabled={isLast || !(sessionId && sessionStudentId)}
              >
                Predict next
              </Button>
            </div>
          </div>

          <div className="w-full lg:w-64 space-y-3">
            <OperationCounter label="Comparisons" value={comparisons} tone="neutral" />
            <OperationCounter label="Swaps" value={swaps} tone="warn" />
            <div className="rounded-lg border border-border bg-surface p-3 text-[11px]">
              <div className="flex justify-between mb-1">
                <span className="text-text-muted">Position</span>
                <span className="text-text-primary">{stepIndex + 1} / {steps.length}</span>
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
