import React, { useState, useCallback, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { CheckCircle, XCircle, Plus, Minus, Terminal, Calculator, RefreshCw } from "lucide-react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";
import api from "@/services/api";

/**
 * MathSlider — Mathematical relationships discovery laboratory.
 *
 * Students manipulate sliders to discover mathematical relationships:
 * - Percentage transformations
 * - Ratios
 * - Rates
 * - Successive percentage changes
 *
 * Teaches: mathematical relationships through experimentation, not memorization.
 *
 * Connects to backend: mathematical_v1 simulation engine
 */

interface MathSliderProps {
  skillId?: string;
  sessionId?: string;
  sessionStudentId?: string;
  onAction?: (action: string, payload: Record<string, unknown>) => void;
}

const DEFAULT_BASE_VALUE = 100;

export function MathSlider({
  skillId = "aptitude.percentage_fundamentals",
  sessionId,
  sessionStudentId,
  onAction,
}: MathSliderProps) {
  const [baseValue, setBaseValue] = useState(DEFAULT_BASE_VALUE);
  const [currentValue, setCurrentValue] = useState(DEFAULT_BASE_VALUE);
  const [history, setHistory] = useState<Array<{ action: string; before: number; after: number }>>([]);
  const [predictedValue, setPredictedValue] = useState("");
  const [completed, setCompleted] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [localSession, setLocalSession] = useState<{id:string;student:string}|null>(null);
  const sid = sessionId || localSession?.id;
  const student = sessionStudentId || localSession?.student;
  useEffect(() => {
    const init = async () => {
      try {
        if (sessionId && sessionStudentId) return;
        const started = await api.lessonRuntime.startSession(skillId);
        setLocalSession({id:started.session_id,student:started.student_id});
        const view = await api.lessonRuntime.getSimulationView(
          started.session_id,
          started.student_id,
          `${skillId}_step_0`
        );
        if (typeof view.view.current_value === "number") {
          setCurrentValue(view.view.current_value);
        }
        if (typeof view.view.base_value === "number") {
          setBaseValue(view.view.base_value);
        }
      } catch {
        setBaseValue(DEFAULT_BASE_VALUE);
        setCurrentValue(DEFAULT_BASE_VALUE);
      }
    };
    init();
  }, [skillId, sessionId, sessionStudentId]);

  const handleAction = useCallback(
    async (action: string, payload: Record<string, unknown> = {}) => {
      if (!sid || !student) {
        handleLocalAction(action, payload);
        return;
      }

      setError(null);
      try {
        await api.lessonRuntime.submitInteraction(
          sid,
          student,
          action,
          { ...payload, submission_id: `ms_${Date.now()}` }
        );

        const view = await api.lessonRuntime.getSimulationView(
          sid,
          student,
          `${skillId}_step_0`
        );

        if (typeof view.view.current_value === "number") {
          setCurrentValue(view.view.current_value);
        }
        if (view.view.history) {
          setHistory(view.view.history as any[]);
        }
        if (typeof view.view.base_value === "number") setBaseValue(view.view.base_value);
      } catch (err: any) {
        setError(err?.message || "Operation failed");
      }

      onAction?.(action, payload);
    },
    [sid, student, skillId, baseValue, currentValue, history, onAction]
  );

  const handleLocalAction = useCallback(
    (action: string, payload: Record<string, unknown>) => {
      setError(null);
      let newValue = currentValue;

      if (action === "apply_percentage") {
        const pct = payload.percentage as number;
        newValue = currentValue * (1 + pct / 100);
      } else if (action === "apply_ratio") {
        const ratio = payload.ratio as number;
        newValue = currentValue * ratio;
      } else if (action === "apply_rate") {
        const rate = payload.rate as number;
        const time = payload.time as number;
        newValue = currentValue + rate * time;
      } else if (action === "compute_average") {
        const values = payload.values as number[];
        if (values.length > 0) {
          newValue = values.reduce((a, b) => a + b, 0) / values.length;
        }
      }

      newValue = Math.round(newValue * 100) / 100;
      setCurrentValue(newValue);
      setHistory([...history, { action, before: currentValue, after: newValue }]);
    },
    [currentValue, history]
  );

  const handlePredict = useCallback(async () => {
    const val = parseFloat(predictedValue);
    if (isNaN(val)) return;

    if (!sid || !student) {
      // Local validation
      // Can't verify without server-side expected value
      return;
    }

    try {
      const result = await api.lessonRuntime.submitInteraction(
        sid,
        student,
        "submit_answer",
        {
          submission_id: `ms_${Date.now()}`,
          predicted_value: val,
        }
      );

      if (result.correct === true) {
        setCompleted(true);
        onAction?.("complete", {});
      } else {
        setError(result.feedback || "Incorrect. Try again.");
      }
    } catch (err: any) {
      setError(err?.message || "Prediction failed");
    }
  }, [sid, student, predictedValue, onAction]);

  const reset = () => {
    setCurrentValue(baseValue);
    setHistory([]);
    setError(null);
    setCompleted(false);
    setPredictedValue("");
  };

  const netChange = baseValue === 0 ? 0 : ((currentValue - baseValue) / baseValue) * 100;

  return (
    <Card tone="aptitude" interactive={false} className="max-w-2xl mx-auto">
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="font-bold text-text-primary text-sm">Mathematical Discovery Laboratory</h3>
            <p className="text-xs text-text-muted">
              Manipulate parameters to discover mathematical relationships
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
        {/* Base value control */}
        <div className="mb-6">
          <div className="flex items-center justify-between mb-2">
            <label className="text-xs font-bold text-text-muted">Base Value</label>
            <span className="text-xs font-mono text-text-primary">{baseValue}</span>
          </div>
          <input
            type="range"
            min="10"
            max="1000"
            step="10"
            value={baseValue}
            onChange={(e) => setBaseValue(parseInt(e.target.value))}
            className="w-full h-2 bg-slate-200 rounded-lg appearance-none cursor-pointer accent-primary"
          />
        </div>

        {/* Current value slider */}
        <div className="mb-6">
          <div className="flex items-center justify-between mb-2">
            <label className="text-xs font-bold text-text-muted">Current Value</label>
            <span className="text-xs font-mono text-text-primary">{currentValue.toFixed(2)}</span>
          </div>
          <input
            type="range"
            min="0"
            max="2000"
            step="1"
            value={currentValue}
            onChange={(e) => setCurrentValue(parseFloat(e.target.value))}
            className="w-full h-2 bg-slate-200 rounded-lg appearance-none cursor-pointer accent-ocean"
          />
          <div className="flex justify-between text-[10px] text-text-muted mt-1">
            <span>0</span>
            <span>1000</span>
            <span>2000</span>
          </div>
        </div>

        {/* Net change indicator */}
        <div className="mb-6 rounded-xl border border-border p-4 bg-surface">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-xs font-bold text-text-muted uppercase tracking-wider">
                Net Change
              </p>
              <span className={`text-lg font-bold ${netChange >= 0 ? "text-emerald-600" : "text-rose-600"}`}>
                {netChange >= 0 ? "+" : ""}{netChange.toFixed(1)}%
              </span>
            </div>
            <div className="text-right">
              <p className="text-xs text-text-muted">Base</p>
              <span className="font-mono text-text-primary">{baseValue}</span>
              <p className="text-xs text-text-muted">Current</p>
              <span className="font-mono text-text-primary">{currentValue.toFixed(2)}</span>
            </div>
          </div>
        </div>

        {/* Operations */}
        <div className="mb-6">
          <p className="text-xs font-bold text-text-muted mb-3 uppercase tracking-wider">
            Operations
          </p>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
            <Button variant="outline" size="sm" onClick={() => handleAction("apply_percentage", { percentage: 25 })}>
              +25%
            </Button>
            <Button variant="outline" size="sm" onClick={() => handleAction("apply_percentage", { percentage: -25 })}>
              -25%
            </Button>
            <Button variant="outline" size="sm" onClick={() => handleAction("apply_ratio", { ratio: 1.5 })}>
              × 1.5
            </Button>
            <Button variant="outline" size="sm" onClick={() => handleAction("apply_ratio", { ratio: 0.5 })}>
              ÷ 2
            </Button>
            <Button variant="outline" size="sm" onClick={() => handleAction("apply_percentage", { percentage: 10 })}>
              +10%
            </Button>
            <Button variant="outline" size="sm" onClick={() => handleAction("apply_percentage", { percentage: -10 })}>
              -10%
            </Button>
            <Button variant="outline" size="sm" onClick={() => handleAction("apply_ratio", { ratio: 2 })}>
              × 2
            </Button>
            <Button variant="outline" size="sm" onClick={() => handleAction("apply_ratio", { ratio: 0.25 })}>
              ÷ 4
            </Button>
          </div>
        </div>

        {/* History */}
        {history.length > 0 && (
          <div className="mb-6">
            <p className="text-xs font-bold text-text-muted mb-2 uppercase tracking-wider">
              Operation History
            </p>
            <div className="rounded-lg border border-border p-3 bg-white font-mono text-xs">
              {history.map((h, i) => (
                <div key={i} className="flex justify-between text-text-secondary">
                  <span>{h.action}</span>
                  <span>{h.before} → {h.after}</span>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Error */}
        {error && (
          <div className="mb-4 rounded-lg border border-rose-400/30 p-3 bg-rose-500/5">
            <span className="text-xs text-rose-600">{error}</span>
          </div>
        )}

        {/* Prediction challenge */}
        {!completed && (
          <div className="pt-6 border-t border-border">
            <div className="mb-4">
              <p className="text-xs font-bold text-text-muted mb-2 uppercase tracking-wider">
                Prediction Challenge
              </p>
              <p className="text-sm text-text-secondary mb-3">
                If we start at base value <span className="font-mono">{baseValue}</span> and apply a 20% increase followed by a 20% discount, what is the final value?
              </p>
              <div className="flex gap-3">
                <input
                  type="number"
                  value={predictedValue}
                  onChange={(e) => setPredictedValue(e.target.value)}
                  placeholder="Enter value"
                  className="flex-1 px-3 py-2 rounded-lg border border-border bg-white text-sm text-text-primary focus:outline-none focus:border-primary"
                />
                <Button variant="primary" size="sm" onClick={handlePredict} disabled={!predictedValue.trim()}>
                  Check
                </Button>
              </div>
              <p className="text-xs text-text-muted mt-2">
                Hint: 20% increase then 20% discount does NOT return to the original value.
              </p>
            </div>
          </div>
        )}

        <div className="flex justify-end mt-4">
          <Button variant="ghost" size="sm" onClick={reset}>
            <RefreshCw size={14} /> Reset
          </Button>
        </div>
      </div>
    </Card>
  );
}

export default MathSlider;
