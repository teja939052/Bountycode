import React, { useState, useCallback } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";
import api from "@/services/api";

/**
 * BinarySearchLab - Interactive Binary Search Laboratory
 *
 * Students manipulate the search interval (low, high pointers) to find a target
 * in a sorted array. They discover the invariant and learn why binary search works
 * by actively eliminating halves of the search space.
 *
 * Connects to backend: dsa.binary_search simulation engine
 */

interface BinarySearchLabProps {
  skillId?: string;
  onComplete?: (correct: boolean) => void;
}

const DEFAULT_ARRAY = [3, 7, 11, 15, 19, 23, 27, 31, 35, 39];
const DEFAULT_TARGET = 23;

export function BinarySearchLab({
  skillId = "dsa.binary_search",
  onComplete,
}: BinarySearchLabProps) {
  const [array, setArray] = useState<number[]>(DEFAULT_ARRAY);
  const [target, setTarget] = useState<number>(DEFAULT_TARGET);
  const [low, setLow] = useState<number>(0);
  const [high, setHigh] = useState<number>(array.length - 1);
  const [mid, setMid] = useState<number>(Math.floor((0 + array.length - 1) / 2));
  const [steps, setSteps] = useState<Array<{ low: number; high: number; mid: number; action: string }>>([]);
  const [found, setFound] = useState<boolean | null>(null);
  const [completed, setCompleted] = useState(false);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [sessionStudentId, setSessionStudentId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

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

  const handleStep = useCallback(
    async (action: "left" | "right" | "found") => {
      if (!sessionId) {
        // Local simulation
        handleLocalStep(action);
        return;
      }

      setError(null);
      try {
        const result = await api.lessonRuntime.submitInteraction(
          sessionId,
          sessionStudentId,
          "submit_answer",
          {
            submission_id: `bs_${Date.now()}`,
            action,
            low,
            high,
            mid,
            target,
          }
        );

        const view = await api.lessonRuntime.getSimulationView(
          sessionId,
          sessionStudentId,
          `${skillId}_step_0`
        );

        if (view.view.low !== undefined) setLow(view.view.low as number);
        if (view.view.high !== undefined) setHigh(view.view.high as number);
        if (view.view.mid !== undefined) setMid(view.view.mid as number);
        if (view.view.found !== undefined) setFound(view.view.found as boolean);

        if (view.view.completed) {
          setCompleted(true);
          onComplete?.(true);
        }
      } catch (err: any) {
        setError(err?.message || "Action failed");
      }
    },
    [sessionId, sessionStudentId, skillId, low, high, mid, target]
  );

  const handleLocalStep = useCallback(
    (action: "left" | "right" | "found") => {
      if (low > high) return;

      const midVal = array[mid];
      let newLow = low;
      let newHigh = high;
      let newMid = Math.floor((low + high) / 2);
      let correct = false;

      if (action === "found") {
        correct = midVal === target;
        if (correct) {
          setFound(true);
          setCompleted(true);
          onComplete?.(true);
        }
      } else if (action === "left") {
        // User claims target < mid, so move high down
        if (midVal > target) {
          correct = true;
          newHigh = mid - 1;
          newMid = Math.floor((low + newHigh) / 2);
        }
      } else if (action === "right") {
        // User claims target > mid, so move low up
        if (midVal < target) {
          correct = true;
          newLow = mid + 1;
          newMid = Math.floor((newLow + high) / 2);
        }
      }

      const newSteps = [...steps];
      newSteps.push({ low: newLow, high: newHigh, mid: newMid, action });

      if (!correct) {
        // Wrong action - show misconception feedback but still update state to show consequence
        setSteps(newSteps);
        return;
      }

      setLow(newLow);
      setHigh(newHigh);
      setMid(newMid);
      setSteps(newSteps);

      if (low > high && !found) {
        setCompleted(true);
      }
    },
    [low, high, mid, array, target, found, steps, onComplete]
  );

  const handleReset = useCallback(() => {
    setLow(0);
    setHigh(array.length - 1);
    setMid(Math.floor((array.length - 1) / 2));
    setSteps([]);
    setFound(null);
    setCompleted(false);
    setError(null);
  }, [array.length]);

  const getCellStyle = (index: number) => {
    if (index === mid) return "bg-blue-50 border-blue-400 text-blue-700";
    if (index === low) return "bg-amber-50 border-amber-400 text-amber-700";
    if (index === high) return "bg-rose-50 border-rose-400 text-rose-700";
    if (index >= low && index <= high) return "bg-blue-5 border-blue-100";
    return "bg-white border-slate-200 text-slate-600";
  };

  const isEliminated = (index: number) => {
    return index < low || index > high;
  };

  return (
    <Card tone="coding" interactive={false} className="max-w-3xl mx-auto">
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="font-bold text-text-primary text-sm">Binary Search Laboratory</h3>
            <p className="text-xs text-text-muted">
              Manipulate the search interval — discover why halving works
            </p>
          </div>
          {completed && (
            <span className="text-xs font-bold text-emerald-600 flex items-center gap-1">
              <CheckCircle size={12} /> Complete
            </span>
          )}
        </div>
      </div>

      <div className="p-6">
        {/* Target display */}
        <div className="mb-6 rounded-xl border border-blue-200 bg-blue-50 p-4">
          <div className="flex items-center gap-3">
            <span className="text-blue-600">🎯</span>
            <div className="flex-1">
              <h4 className="font-bold text-text-primary text-sm mb-1">Target: {target}</h4>
              <p className="text-xs text-text-muted">
                Find the target in the sorted array by narrowing the search interval
              </p>
            </div>
            <div className="text-right">
              <span className="text-xs font-bold text-text-muted">Steps:</span>
              <div className="text-xs font-mono text-blue-600">{steps.length}</div>
            </div>
          </div>
        </div>

        {/* Array visualization */}
        <div className="mb-6">
          <div className="flex flex-wrap items-center justify-center gap-2">
            {array.map((val, idx) => {
              const isEliminatedVal = isEliminated(idx);
              const isMid = idx === mid;
              const isLow = idx === low;
              const isHigh = idx === high;

              return (
                <div
                  key={idx}
                  onClick={() => {
                    if (idx === mid) {
                      if (array[idx] === target) {
                        handleStep("found");
                      } else if (array[idx] < target) {
                        handleStep("left");
                      } else {
                        handleStep("right");
                      }
                    }
                  }}
                  className={`flex flex-col items-center gap-1 cursor-pointer transition-all duration-300 ${
                    getCellStyle(idx)
                  }`}
                >
                  <div
                    className={`w-14 h-14 rounded-lg border flex items-center justify-center font-mono font-bold text-xs transition-all ${
                      getCellStyle(idx)
                    }`}
                    style={{ height: "64px" }}
                  >
                    {val}
                  </div>
                  <span className="text-[10px] text-text-muted font-mono">
                    [{idx}]
                  </span>
                  {isMid && (
                    <span className="text-[10px] font-bold text-blue-600 mt-1">mid</span>
                  )}
                  {isEliminatedVal && (
                    <span className="text-[10px] text-slate-400 mt-1">✗</span>
                  )}
                </div>
              );
            })}
          </div>
        </div>

        {/* Controls */}
        <div className="mb-6">
          <p className="text-xs font-bold text-text-muted mb-3 uppercase tracking-wider">
            Actions
          </p>
          <div className="grid grid-cols-3 gap-3">
            <Button
              variant="outline"
              size="sm"
              onClick={() => handleStep("left")}
              disabled={
                !mid || mid === 0 ||
                (low <= mid - 1 ? false : true) ||
                completed ||
                found
              }
            >
              Target <span className="font-mono text-xs">{array[mid] ?? "-"}</span> <span className="text-[10px]">is too small</span>
            </Button>
            <Button
              variant="outline"
              size="sm"
              onClick={() => handleStep("right")}
              disabled={
                !mid || mid === array.length - 1 ||
                (mid + 1 <= high ? false : true) ||
                completed ||
                found
              }
            >
              Target <span className="font-mono text-xs">{array[mid] ?? "-"}</span> <span className="text-[10px]">is too large</span>
            </Button>
            <Button
              variant="primary"
              size="sm"
              onClick={() => handleStep("found")}
              disabled={
                !mid ||
                array[mid] !== target ||
                completed
              }
            >
              Found it!
            </Button>
          </div>
          <div className="mt-3 flex items-center gap-2 text-xs text-text-muted">
            <span className="w-10 h-2 bg-amber-500 rounded mr-2"></span>
            <span>low: {low}</span>
            <span className="ml-4">
              <span className="w-10 h-2 bg-blue-500 rounded mr-2"></span>
              <span>mid: {mid}</span>
            </span>
            <span className="ml-4">
              <span className="w-10 h-2 bg-rose-500 rounded mr-2"></span>
              <span>high: {high}</span>
            </span>
          </div>
        </div>

        {/* Error */}
        {error && (
          <div className="mt-3 rounded-lg border border-rose-400/30 p-3 bg-rose-500/5">
            <span className="text-xs text-rose-600">{error}</span>
          </div>
        )}

        {/* Steps taken */}
        {steps.length > 0 && (
          <div className="mt-6">
            <p className="text-xs font-bold text-text-muted mb-2 uppercase tracking-wider">
              Search History
            </p>
            <div className="flex flex-wrap gap-2">
              {steps.map((s, i) => (
                <span
                  key={i}
                  className="px-2 py-1 rounded text-xs font-mono bg-blue-50 text-blue-700 border border-blue-200"
                >
                  {s.action}: [${s.low},${s.high}] mid={s.mid}
                </span>
              ))}
            </div>
          </div>
        )}

        <div className="flex justify-end mt-4">
          <Button variant="ghost" size="sm" onClick={handleReset}>
            Reset
          </Button>
        </div>
      </div>
    </Card>
  );
}
