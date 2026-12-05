import { useState, useCallback, useMemo, useEffect } from "react";
import { motion } from "framer-motion";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";
import { VariableBox } from "@/components/visual-primitives/VariableBox";
import { ArrayCell } from "@/components/visual-primitives/ArrayCell";
import { PointerArrow } from "@/components/visual-primitives/PointerArrow";
import { RangeHighlight } from "@/components/visual-primitives/RangeHighlight";
import api from "@/services/api";

interface ArrayLabProps {
  skillId?: string;
  onComplete?: (correct: boolean) => void;
}

const DEFAULT_ARRAY = [3, 7, 11, 15, 19, 23, 27, 31];

export function ArrayLab({
  skillId = "dsa.arrays",
  onComplete,
}: ArrayLabProps) {
  const [array, setArray] = useState<number[]>(DEFAULT_ARRAY);
  const [left, setLeft] = useState<number>(0);
  const [right, setRight] = useState<number>(array.length - 1);
  const [target, setTarget] = useState<number>(23);
  const [mode, setMode] = useState<"traverse" | "two_pointer" | "sliding">("traverse");
  const [steps, setSteps] = useState<number[]>([]);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [sessionStudentId, setSessionStudentId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [completed, setCompleted] = useState(false);

  useEffect(() => {
    const init = async () => {
      try {
        const started = await api.lessonRuntime.startSession(skillId);
        setSessionId(started.session_id);
        setSessionStudentId(started.student_id);
      } catch {
        // Local fallback
      }
    };
    init();
  }, [skillId]);

  const handleTraverse = useCallback((index: number) => {
    setSteps((prev) => (prev.includes(index) ? prev : [...prev, index]));
  }, []);

  const handleTwoPointerMove = useCallback((side: "left" | "right") => {
    if (side === "left" && left < right) {
      setLeft(left + 1);
    } else if (side === "right" && right > left) {
      setRight(right - 1);
    }
  }, [left, right]);

  const handleSlideWindow = useCallback((direction: "left" | "right") => {
    const windowSize = 3;
    if (direction === "left" && left > 0) {
      setLeft(left - 1);
      setRight(right - 1);
    } else if (direction === "right" && right < array.length - 1) {
      setLeft(left + 1);
      setRight(right + 1);
    }
  }, [left, right, array.length]);

  const handleReset = useCallback(() => {
    setArray(DEFAULT_ARRAY);
    setLeft(0);
    setRight(array.length - 1);
    setTarget(23);
    setSteps([]);
    setCompleted(false);
    setError(null);
  }, [array.length]);

  const handleChangeArray = useCallback((values: number[]) => {
    setArray(values);
    setLeft(0);
    setRight(values.length - 1);
    setSteps([]);
    setCompleted(false);
  }, []);

  const handleTargetChange = useCallback((val: string) => {
    const parsed = parseInt(val, 10);
    if (!isNaN(parsed)) {
      setTarget(parsed);
    }
  }, []);

  const windowCells = useMemo(() => {
    if (mode !== "sliding") return [];
    const cells: number[] = [];
    for (let i = left; i <= right && i < array.length; i++) {
      cells.push(array[i]);
    }
    return cells;
  }, [left, right, array, mode]);

  const twoPointerValues = useMemo(() => {
    if (mode !== "two_pointer") return [];
    return [array[left], array[right]].filter((v, i) => i === 0 || left !== right);
  }, [left, right, array, mode]);

  // Pre-compute mode buttons outside JSX
  const modeButtons = ([ "traverse", "two_pointer", "sliding" ] as const).map(function (m) {
    return (
      <Button
        key={m}
        variant={mode === m ? "primary" : "outline"}
        size="sm"
        onClick={function () { setMode(m); setLeft(0); setRight(m === "sliding" ? Math.min(2, array.length - 1) : array.length - 1); setSteps([]); setCompleted(false); }}
      >
        {m.replace("_", " ").toUpperCase()}
      </Button>
    );
  });

  return (
    <Card tone="dsa" interactive className="max-w-4xl mx-auto">
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="font-bold text-text-primary text-sm">Array Laboratory</h3>
            <p className="text-xs text-text-muted">
              Manipulate arrays: indexing, traversal, two pointers, sliding window
            </p>
          </div>
          <div className="flex items-center gap-2">
            <span className="text-[10px] font-bold text-text-muted uppercase tracking-wider">
              Mode: {mode.replace("_", " ").toUpperCase()}
            </span>
          </div>
        </div>
      </div>

      <div className="p-6">
        {modeButtons}

        <div className="mb-6">
          <div className="flex flex-col items-center gap-1 min-h-[200px]">
            {array.map(function (val, i) {
              return (
                <div
                  key={i}
                  className="flex flex-col items-center"
                  style={{ flex: 1, minHeight: "40px" }}
                >
                  <ArrayCell
                    value={val}
                    index={i}
                    active={mode === "traverse" && steps.includes(i)}
                    highlighted={mode === "two_pointer" && (i === left || i === right)}
                    inRange={
                      mode === "sliding" && i >= left && i <= right
                    }
                    onClick={function () { handleTraverse(i); }}
                  />
                  <span className="text-[10px] font-mono text-text-muted mt-1">
                    [{i}]
                  </span>
                </div>
              );
            })}
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          <div className="p-4 rounded-lg border border-border bg-surface-2">
            <p className="text-[10px] font-bold text-text-muted uppercase tracking-wider mb-3">
              Array Configuration
            </p>
            <div className="flex items-center gap-2">
              <input
                className="px-2 py-1 rounded border border-border bg-white text-xs w-full"
                type="text"
                value={array.join(",")}
                onChange={(e: any) => {
                  var values = e.target.value
                    .split(",")
                    .map(function (v) { return parseInt(v.trim(), 10); })
                    .filter(function (v) { return !isNaN(v); });
                  if (values.length > 0) handleChangeArray(values);
                }}
                placeholder="3, 7, 11, 15, ..."
              />
              <Button variant="outline" size="sm" onClick={function () { handleChangeArray(DEFAULT_ARRAY); }}>
                Reset
              </Button>
            </div>
            <div className="flex items-center gap-2">
              <span className="text-xs text-text-muted">Target value:</span>
              <input
                className="px-2 py-1 rounded border border-border bg-white text-xs w-20"
                type="number"
                value={target}
                onChange={(e: any) => handleTargetChange(e.target.value)}
              />
            </div>
          </div>

          {mode === "traverse" && (
            <div className="p-4 rounded-lg border border-border bg-surface-2">
              <p className="text-[10px] font-bold text-text-muted uppercase tracking-wider mb-3">
                Traversal
              </p>
              <p className="text-xs text-text-muted mb-3">
                Click on array elements to traverse them step by step.
              </p>
              <div className="flex gap-2">
                {array.map(function (val, i) {
                  return (
                    <Button
                      key={i}
                      variant={steps.includes(i) ? "primary" : "outline"}
                      size="sm"
                      onClick={function () { handleTraverse(i); }}
                      disabled={steps.includes(i)}
                    >
                      [{i}] = {val}
                    </Button>
                  );
                })}
              </div>
            </div>
          )}

          {mode === "two_pointer" && (
            <div className="p-4 rounded-lg border border-border bg-surface-2">
              <p className="text-[10px] font-bold text-text-muted uppercase tracking-wider mb-3">
                Two Pointers
              </p>
              <p className="text-xs text-text-muted mb-3">
                Move pointers toward each other to find target {target}.
              </p>
              <div className="flex gap-2">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={function () { handleTwoPointerMove("left"); }}
                  disabled={left >= right}
                >
                  Left &rarr;
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={function () { handleTwoPointerMove("right"); }}
                  disabled={right <= left}
                >
                  &larr; Right
                </Button>
              </div>
              <div className="mt-2 text-xs text-text-muted">
                Left: [{left}] = {array[left]} &nbsp;|&nbsp; Right: [{right}] = {array[right]}
              </div>
              {twoPointerValues.length === 2 && (
                <div className="mt-2 text-sm font-mono text-text-primary">
                  {array[left] + array[right] === target
                    ? "✓ Found target sum!"
                    : "Sum: " + (array[left] + array[right]) + " (target: " + target + ")"}
                </div>
              )}
            </div>
          )}

          {mode === "sliding" && (
            <div className="p-4 rounded-lg border border-border bg-surface-2">
              <p className="text-[10px] font-bold text-text-muted uppercase tracking-wider mb-3">
                Sliding Window (size 3)
              </p>
              <p className="text-xs text-text-muted mb-3">
                Slide the window across the array.
              </p>
              <div className="flex gap-2">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={function () { handleSlideWindow("left"); }}
                  disabled={left <= 0}
                >
                  &larr; Slide Left
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={function () { handleSlideWindow("right"); }}
                  disabled={right >= array.length - 1}
                >
                  Slide Right &rarr;
                </Button>
              </div>
              <div className="mt-2 text-xs text-text-muted">
                Window: [{windowCells.join(", ")}]
              </div>
            </div>
          )}

          <div className="mt-6 flex gap-2">
            <Button variant="outline" size="sm" onClick={handleReset}>
              Reset Array
            </Button>
            {mode === "traverse" && steps.length > 0 && (
              <Button variant="primary" size="sm" onClick={function () { setCompleted(true); }}>
                Complete Traversal
              </Button>
            )}
            {mode === "two_pointer" && (
              <Button
                variant="primary"
                size="sm"
                onClick={function () { setCompleted(true); }}
                disabled={array[left] + array[right] !== target}
              >
                Complete Two Pointers
              </Button>
            )}
          </div>

          {error && (
            <div className="mt-4 rounded-lg border border-rose-400/30 p-3 bg-rose-500/5">
              <span className="text-xs text-rose-600">{error}</span>
            </div>
          )}
        </div>
      </div>
    </Card>
  );
}

export default ArrayLab;
