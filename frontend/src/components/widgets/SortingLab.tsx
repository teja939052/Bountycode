import { useState, useCallback, useMemo } from "react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";
import {
  ArrayCell,
  ExecutionCursor,
  OperationCounter,
  RangeHighlight,
  StackFrame,
} from "@/components/visual-primitives";

export interface SortingLabProps {
  skillId?: string;
  sessionId?: string | null;
  sessionStudentId?: string | null;
  parameters?: Record<string, unknown>;
  onAction?: (action: string, payload: Record<string, unknown>) => void;
  className?: string;
}

const MAX_ARRAY_SIZE = 20;

const sortingAlgorithms = {
  bubble_sort: (array: number[]) => {
    const frames: Array<{
      type: "compare" | "swap" | "sorted" | "pass_complete";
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
      frames.push({ type: "pass_complete", i: -1, j: -1, array: a.slice(), pass });
      n--;
      pass++;
    }
    frames.push({ type: "sorted", i: -1, j: -1, array: a.slice(), pass: pass - 1 });
    return frames;
  },

  selection_sort: (array: number[]) => {
    const frames: Array<{
      type: "compare" | "swap" | "sorted" | "min_found";
      i: number;
      j: number;
      array: number[];
      pass: number;
    }> = [];
    const a = array.slice();
    const n = a.length;

    for (let i = 0; i < n - 1; i++) {
      let minIdx = i;
      frames.push({ type: "min_found", i, j: minIdx, array: a.slice(), pass: i });
      for (let j = i + 1; j < n; j++) {
        frames.push({ type: "compare", i: minIdx, j, array: a.slice(), pass: i });
        if (a[j] < a[minIdx]) {
          minIdx = j;
          frames.push({ type: "min_found", i: minIdx, j, array: a.slice(), pass: i });
        }
      }
      if (minIdx !== i) {
        [a[i], a[minIdx]] = [a[minIdx], a[i]];
        frames.push({ type: "swap", i, j: minIdx, array: a.slice(), pass: i });
      }
      frames.push({ type: "sorted", i: -1, j: -1, array: a.slice(), pass: i });
    }
    frames.push({ type: "sorted", i: -1, j: -1, array: a.slice(), pass: n - 1 });
    return frames;
  },

  insertion_sort: (array: number[]) => {
    const frames: Array<{
      type: "compare" | "swap" | "sorted" | "shift";
      i: number;
      j: number;
      array: number[];
      pass: number;
    }> = [];
    const a = array.slice();
    const n = a.length;

    frames.push({ type: "sorted", i: 0, j: -1, array: a.slice(), pass: 0 });

    for (let i = 1; i < n; i++) {
      let j = i - 1;
      const key = a[i];
      frames.push({ type: "compare", i, j: i - 1, array: a.slice(), pass: i });

      while (j >= 0 && a[j] > key) {
        frames.push({ type: "shift", i, j, array: a.slice(), pass: i });
        a[j + 1] = a[j];
        j--;
      }
      a[j + 1] = key;
      if (j + 1 !== i) {
        frames.push({ type: "swap", i: j + 1, j: i, array: a.slice(), pass: i });
      }
      frames.push({ type: "sorted", i: -1, j: -1, array: a.slice(), pass: i });
    }
    frames.push({ type: "sorted", i: -1, j: -1, array: a.slice(), pass: n - 1 });
    return frames;
  },

  merge_sort: (array: number[]) => {
    const frames: Array<{
      type: "merge" | "split" | "compare" | "sorted";
      i: number;
      j: number;
      array: number[];
      pass: number;
      range?: [number, number];
    }> = [];

    const merge = (arr: number[], left: number, mid: number, right: number, depth: number) => {
      const leftArr = arr.slice(left, mid + 1);
      const rightArr = arr.slice(mid + 1, right + 1);
      let i = 0, j = 0, k = left;

      frames.push({ type: "merge", i: left, j: right, array: arr.slice(), pass: depth, range: [left, right] });

      while (i < leftArr.length && j < rightArr.length) {
        frames.push({ type: "compare", i: left + i, j: mid + 1 + j, array: arr.slice(), pass: depth });
        if (leftArr[i] <= rightArr[j]) {
          arr[k] = leftArr[i];
          i++;
        } else {
          arr[k] = rightArr[j];
          j++;
        }
        k++;
      }

      while (i < leftArr.length) {
        arr[k] = leftArr[i];
        i++;
        k++;
      }
      while (j < rightArr.length) {
        arr[k] = rightArr[j];
        j++;
        k++;
      }

      frames.push({ type: "sorted", i: left, j: right, array: arr.slice(), pass: depth, range: [left, right] });
    };

    const mergeSortRec = (arr: number[], left: number, right: number, depth: number) => {
      if (left >= right) return;
      const mid = Math.floor((left + right) / 2);
      frames.push({ type: "split", i: left, j: right, array: arr.slice(), pass: depth, range: [left, right] });
      mergeSortRec(arr, left, mid, depth + 1);
      mergeSortRec(arr, mid + 1, right, depth + 1);
      merge(arr, left, mid, right, depth);
    };

    const a = array.slice();
    mergeSortRec(a, 0, a.length - 1, 0);
    frames.push({ type: "sorted", i: -1, j: -1, array: a.slice(), pass: -1 });
    return frames;
  },

  quick_sort: (array: number[]) => {
    const frames: Array<{
      type: "partition" | "compare" | "swap" | "sorted" | "pivot";
      i: number;
      j: number;
      array: number[];
      pass: number;
      pivotIdx?: number;
    }> = [];

    const partition = (arr: number[], low: number, high: number, depth: number): number => {
      const pivot = arr[high];
      frames.push({ type: "pivot", i: high, j: -1, array: arr.slice(), pass: depth, pivotIdx: high });
      let i = low - 1;

      for (let j = low; j < high; j++) {
        frames.push({ type: "compare", i: j, j: high, array: arr.slice(), pass: depth });
        if (arr[j] < pivot) {
          i++;
          [arr[i], arr[j]] = [arr[j], arr[i]];
          if (i !== j) {
            frames.push({ type: "swap", i, j, array: arr.slice(), pass: depth });
          }
        }
      }
      [arr[i + 1], arr[high]] = [arr[high], arr[i + 1]];
      frames.push({ type: "swap", i: i + 1, j: high, array: arr.slice(), pass: depth });
      frames.push({ type: "partition", i: low, j: high, array: arr.slice(), pass: depth, pivotIdx: i + 1 });
      return i + 1;
    };

    const quickSortRec = (arr: number[], low: number, high: number, depth: number) => {
      if (low < high) {
        const pi = partition(arr, low, high, depth);
        quickSortRec(arr, low, pi - 1, depth + 1);
        quickSortRec(arr, pi + 1, high, depth + 1);
      }
    };

    const a = array.slice();
    quickSortRec(a, 0, a.length - 1, 0);
    frames.push({ type: "sorted", i: -1, j: -1, array: a.slice(), pass: -1 });
    return frames;
  },
};

type SortingFrame = NonNullable<ReturnType<typeof sortingAlgorithms.bubble_sort>>[number];

const SortingLab = ({
  skillId,
  sessionId,
  sessionStudentId,
  parameters,
  onAction,
  className,
}: SortingLabProps) => {
  const algorithm = (parameters?.algorithm as string) || "bubble_sort";
  const defaultArray = [38, 27, 43, 3, 9, 82, 10];
  const initialArray = Array.isArray(parameters?.array)
    ? (parameters.array as number[]).slice()
    : defaultArray;

  const [array, setArray] = useState<number[]>(initialArray);
  const [stepIndex, setStepIndex] = useState(0);
  const [predictions, setPredictions] = useState<Set<number>>(new Set());

  const frames = useMemo<SortingFrame[]>(() => sortingAlgorithms[algorithm as keyof typeof sortingAlgorithms]?.(array) || sortingAlgorithms.bubble_sort(array), [algorithm, array]);

  const current = frames[stepIndex];
  const isLast = stepIndex >= frames.length - 1;
  const currentArray = current ? current.array : array;

  const comparisons = useMemo(
    () => frames.slice(0, stepIndex + 1).filter((f) => f.type === "compare").length,
    [frames, stepIndex]
  );
  const swaps = useMemo(
    () => frames.slice(0, stepIndex + 1).filter((f) => f.type === "swap").length,
    [frames, stepIndex]
  );

  const sortedSuffix = useMemo(() => {
    if (!current) return 0;
    return current.pass >= 0 ? current.pass : 0;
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

  const handleAlgorithmChange = useCallback((algo: string) => {
    onAction?.("change_algorithm", { algorithm: algo });
  }, [onAction]);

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

  const isScored = parameters?.scored === true;
  const sessionError = isScored && (!sessionId || !sessionStudentId)
    ? "This scored activity requires an authorized server session. Please refresh the lesson."
    : null;

  return (
    <Card tone="coding" interactive className={["max-w-2xl mx-auto", className].filter(Boolean).join(" ")}>
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="font-bold text-text-primary text-sm">Sorting Laboratory</h3>
            <p className="text-xs text-text-muted">
              Step through comparisons and swaps — discover algorithmic invariants
            </p>
          </div>
          <select
            className="text-xs font-mono text-text-muted bg-white px-2 py-1 rounded border border-border"
            value={algorithm}
            onChange={(e) => handleAlgorithmChange(e.target.value)}
            disabled={sessionError !== null}
          >
            <option value="bubble_sort">Bubble Sort O(n²)</option>
            <option value="selection_sort">Selection Sort O(n²)</option>
            <option value="insertion_sort">Insertion Sort O(n²)</option>
            <option value="merge_sort">Merge Sort O(n log n)</option>
            <option value="quick_sort">Quick Sort O(n log n)</option>
          </select>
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
                  pivot={current?.type === "pivot" && i === current.pivotIdx}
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
            <OperationCounter label="Steps" value={stepIndex + 1} tone="success" />
            <div className="rounded-lg border border-border bg-surface p-3 text-[11px]">
              <div className="flex justify-between mb-1">
                <span className="text-text-muted">Position</span>
                <span className="text-text-primary">
                  {stepIndex + 1} / {frames.length}
                </span>
              </div>
              <div className="flex justify-between mb-1">
                <span className="text-text-muted">Pass</span>
                <span className="text-text-primary">
                  {current?.pass >= 0 ? current.pass : "—"}
                </span>
              </div>
              {isLast && (
                <div className="text-[10px] text-emerald-600 font-medium mt-1">
                  Sorted — comparisons: {comparisons}, swaps: {swaps}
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