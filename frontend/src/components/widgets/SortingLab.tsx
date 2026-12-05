import { useState, useCallback, useMemo } from "react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";
import {
  ArrayCell,
  OperationCounter,
} from "@/components/visual-primitives";
import { Play, RefreshCw } from "lucide-react";

export interface SortingLabProps {
  skillId?: string;
  sessionId?: string | null;
  sessionStudentId?: string | null;
  parameters?: Record<string, unknown>;
  onAction?: (action: string, payload: Record<string, unknown>) => void;
  className?: string;
}

const DEFAULT_ARRAY = [64, 34, 25, 12, 22, 11, 90];

const bubbleSortFrames = (arr: number[]) => {
  const frames: Array<{ array: number[]; comparing: [number, number] | null; swapping: [number, number] | null; sorted: number }> = [];
  const a = arr.slice();
  let sortedCount = 0;
  for (let i = 0; i < a.length - 1; i++) {
    for (let j = 0; j < a.length - 1 - i; j++) {
      frames.push({ array: a.slice(), comparing: [j, j + 1], swapping: null, sorted: sortedCount });
      if (a[j] > a[j + 1]) {
        [a[j], a[j + 1]] = [a[j + 1], a[j]];
        frames.push({ array: a.slice(), comparing: null, swapping: [j, j + 1], sorted: sortedCount });
      }
    }
    sortedCount++;
  }
  frames.push({ array: a.slice(), comparing: null, swapping: null, sorted: a.length });
  return frames;
};

const SortingLab = ({
  skillId,
  sessionId,
  sessionStudentId,
  parameters,
  onAction,
  className,
}: SortingLabProps) => {
  const [array, setArray] = useState<number[]>(
    Array.isArray(parameters?.array) ? parameters.array.filter((v): v is number => typeof v === "number" && Number.isFinite(v)).slice(0,30) : DEFAULT_ARRAY
  );
  const frames = useMemo(() => bubbleSortFrames(array), [array]);
  const [stepIndex, setStepIndex] = useState(0);
  const [algorithm, setAlgorithm] = useState("bubble");

  const current = frames[stepIndex];
  const comparisons = useMemo(() => {
    let c = 0;
    for (let i = 0; i <= stepIndex; i++) {
      if (frames[i].comparing) c++;
    }
    return c;
  }, [frames, stepIndex]);
  const swaps = useMemo(() => {
    let s = 0;
    for (let i = 0; i <= stepIndex; i++) {
      if (frames[i].swapping) s++;
    }
    return s;
  }, [frames, stepIndex]);

  const stepForward = useCallback(() => {
    if (stepIndex < frames.length - 1) setStepIndex((i) => i + 1);
  }, [frames, stepIndex]);

  const stepBackward = useCallback(() => {
    if (stepIndex > 0) setStepIndex((i) => i - 1);
  }, [stepIndex]);

  const reset = useCallback(() => {
    setArray([...DEFAULT_ARRAY]);
    setStepIndex(0);
    onAction?.("reset", { array: DEFAULT_ARRAY });
  }, [onAction]);

  return (
    <Card tone="coding" interactive className={["max-w-3xl mx-auto", className].filter(Boolean).join(" ")}>
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="font-bold text-text-primary text-sm">Sorting Laboratory</h3>
            <p className="text-xs text-text-muted">
              Bubble sort — watch adjacent comparisons and swaps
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
                Algorithm
              </label>
              <div className="flex gap-2">
                <Button variant={algorithm === "bubble" ? "primary" : "outline"} size="sm" onClick={() => setAlgorithm("bubble")}>
                  Bubble Sort
                </Button>
              </div>
            </div>

            <div className="mb-4 p-4 rounded-lg border border-border bg-white space-y-3">
              <div className="flex gap-2">
                <input
                  placeholder="comma-separated numbers"
                  className="flex-1 px-3 py-2 rounded-lg border border-border bg-white text-sm focus:outline-none focus:ring-2 focus:ring-primary font-mono"
                  value={array.join(", ")}
                  onChange={(e) => {
                    const parsed = e.target.value.split(",").map(v => Number(v.trim())).filter(v => !Number.isNaN(v));
                    if (parsed.length > 0) { setArray(parsed.filter(Number.isFinite).slice(0, 30)); setStepIndex(0); }
                  }}
                />
                <Button variant="outline" size="sm" onClick={reset}>
                  <RefreshCw size={12} />
                </Button>
              </div>
              <div className="h-32 flex items-end gap-1 border-b border-border pb-2">
                {current?.array.map((v, i) => (
                  <ArrayCell
                    key={i}
                    value={v}
                    index={i}
                    highlighted={current?.comparing?.[0] === i || current?.comparing?.[1] === i}
                    active={false}
                    pivot={false}
                    compared={current?.comparing?.[0] === i || current?.comparing?.[1] === i}
                    sorted={i >= current?.sorted}
                  />
                ))}
              </div>
              <div className="mt-3 text-[10px] font-mono text-text-secondary">
                {current?.array.join("  ") || array.join("  ")}
              </div>
            </div>
          </div>

          <div className="w-full lg:w-72 space-y-3">
            <div className="space-y-2">
              <OperationCounter label="Comparisons" value={comparisons} tone="neutral" />
              <OperationCounter label="Swaps" value={swaps} tone="warn" />
              <div className="flex justify-between text-[10px]">
                <span className="text-text-muted">Step</span>
                <span className="font-mono text-text-primary">{stepIndex + 1} / {frames.length}</span>
              </div>
            </div>
            <div className="rounded-lg border border-border bg-surface p-3 text-[11px]">
              <div className="font-bold text-text-primary mb-2">Complexity</div>
              <div className="space-y-1 text-[10px]">
                <div>Best: O(n)</div>
                <div>Average: O(n²)</div>
                <div>Worst: O(n²)</div>
                <div>Space: O(1)</div>
              </div>
            </div>
            <div className="flex gap-2 mt-4">
              <Button variant="outline" size="sm" onClick={stepBackward} disabled={stepIndex <= 0}>
                Previous
              </Button>
              <Button variant="outline" size="sm" onClick={stepForward} disabled={stepIndex >= frames.length - 1 || frames.length === 0}>
                Next
              </Button>
              <Button variant="outline" size="sm" onClick={reset}>
                <RefreshCw size={12} />
              </Button>
            </div>
          </div>
        </div>
      </div>
    </Card>
  );
};

export default SortingLab;
