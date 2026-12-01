import { useState, useCallback, useMemo } from "react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";
import {
  VariableBox,
  OperationCounter,
} from "@/components/visual-primitives";
import { EquationBalance } from "@/components/visual-primitives";

export interface MathSliderProps {
  skillId?: string;
  sessionId?: string | null;
  sessionStudentId?: string | null;
  parameters?: Record<string, unknown>;
  onAction?: (action: string, payload: Record<string, unknown>) => void;
  className?: string;
}

const MathSlider = ({
  skillId,
  sessionId,
  sessionStudentId,
  parameters,
  onAction,
  className,
}: MathSliderProps) => {
  const problemType = (parameters?.problem_type as string) || "percentage"; // percentage, ratio, interest, average, profit_loss
  const baseValue = Number(parameters?.base_value) || 1000;
  const initialPercentage = Number(parameters?.percentage) || 20;

  const [value, setValue] = useState(baseValue);
  const [percentage, setPercentage] = useState(initialPercentage);
  const [secondaryValue, setSecondaryValue] = useState(0);
  const [operation, setOperation] = useState<"increase" | "decrease" | "ratio" | "average">("decrease");
  const [history, setHistory] = useState<Array<{ label: string; value: number }>>([]);
  const [error, setError] = useState<string | null>(null);
  const [showResult, setShowResult] = useState(false);

  const isScored = parameters?.scored === true;
  const sessionError = isScored && (!sessionId || !sessionStudentId)
    ? "This scored activity requires an authorized server session. Please refresh the lesson."
    : null;

  const result = useMemo(() => {
    switch (problemType) {
      case "percentage":
        return value * (1 + (operation === "increase" ? percentage : -percentage) / 100);
      case "ratio":
        return value * (secondaryValue || 1);
      case "interest":
        return value * (1 + (percentage / 100) * (secondaryValue || 1));
      case "profit_loss":
        return value * (1 + (operation === "increase" ? percentage : -percentage) / 100);
      case "average":
        return (value + (secondaryValue || 0)) / 2;
      default:
        return value;
    }
  }, [value, percentage, secondaryValue, operation, problemType]);

  const applyOperation = useCallback(() => {
    setError(null);
    const newValue = result;
    const label = `${problemType === "percentage" ? (operation === "increase" ? "+" : "-") + percentage + "%" : problemType === "ratio" ? "×" + secondaryValue : problemType === "average" ? "avg with " + secondaryValue : "interest"}`;
    setHistory((prev) => [...prev, { label, value: newValue }]);
    setValue(newValue);
    onAction?.("apply", { operation: problemType, input: value, output: newValue });
    setShowResult(true);
  }, [result, problemType, operation, percentage, secondaryValue, onAction]);

  const reset = useCallback(() => {
    setValue(baseValue);
    setHistory([]);
    setError(null);
    setShowResult(false);
    onAction?.("reset", {});
  }, [baseValue, onAction]);

  const undo = useCallback(() => {
    if (history.length === 0) return;
    const last = history[history.length - 1];
    setValue(last.value);
    setHistory((prev) => prev.slice(0, -1));
    setError(null);
    onAction?.("undo", {});
  }, [history, onAction]);

  const problemConfigs = {
    percentage: {
      title: "Percentage Change",
      description: "Apply percentage increase or decrease to a base value",
      controls: (
        <div className="space-y-3">
          <div>
            <label className="text-[10px] font-bold text-text-muted uppercase tracking-wider mb-1 block">
              Operation
            </label>
            <div className="flex gap-2">
              <Button
                variant={operation === "increase" ? "primary" : "outline"}
                size="sm"
                onClick={() => setOperation("increase")}
                className="flex-1"
              >
                Increase
              </Button>
              <Button
                variant={operation === "decrease" ? "primary" : "outline"}
                size="sm"
                onClick={() => setOperation("decrease")}
                className="flex-1"
              >
                Decrease
              </Button>
            </div>
          </div>
          <div>
            <label className="text-[10px] font-bold text-text-muted uppercase tracking-wider mb-1 block">
              Percentage: {percentage}%
            </label>
            <input
              type="range"
              min="0"
              max="100"
              value={percentage}
              onChange={(e) => setPercentage(Number(e.target.value))}
              className="w-full"
            />
          </div>
        </div>
      ),
    },
    ratio: {
      title: "Ratio & Proportion",
      description: "Scale a value by a ratio factor",
      controls: (
        <div className="space-y-3">
          <div>
            <label className="text-[10px] font-bold text-text-muted uppercase tracking-wider mb-1 block">
              Ratio factor: {secondaryValue.toFixed(2)}
            </label>
            <input
              type="range"
              min="0"
              max="5"
              step="0.1"
              value={secondaryValue}
              onChange={(e) => setSecondaryValue(Number(e.target.value))}
              className="w-full"
            />
          </div>
        </div>
      ),
    },
    interest: {
      title: "Simple Interest",
      description: "Calculate interest over time periods",
      controls: (
        <div className="space-y-3">
          <div>
            <label className="text-[10px] font-bold text-text-muted uppercase tracking-wider mb-1 block">
              Rate: {percentage}%
            </label>
            <input
              type="range"
              min="0"
              max="20"
              value={percentage}
              onChange={(e) => setPercentage(Number(e.target.value))}
              className="w-full"
            />
          </div>
          <div>
            <label className="text-[10px] font-bold text-text-muted uppercase tracking-wider mb-1 block">
              Time (years): {secondaryValue}
            </label>
            <input
              type="range"
              min="0"
              max="10"
              step="1"
              value={secondaryValue}
              onChange={(e) => setSecondaryValue(Number(e.target.value))}
              className="w-full"
            />
          </div>
        </div>
      ),
    },
    profit_loss: {
      title: "Profit & Loss",
      description: "Calculate profit or loss percentage on cost price",
      controls: (
        <div className="space-y-3">
          <div>
            <label className="text-[10px] font-bold text-text-muted uppercase tracking-wider mb-1 block">
              Type
            </label>
            <div className="flex gap-2">
              <Button
                variant={operation === "increase" ? "primary" : "outline"}
                size="sm"
                onClick={() => setOperation("increase")}
                className="flex-1"
              >
                Profit
              </Button>
              <Button
                variant={operation === "decrease" ? "primary" : "outline"}
                size="sm"
                onClick={() => setOperation("decrease")}
                className="flex-1"
              >
                Loss
              </Button>
            </div>
          </div>
          <div>
            <label className="text-[10px] font-bold text-text-muted uppercase tracking-wider mb-1 block">
              Percentage: {percentage}%
            </label>
            <input
              type="range"
              min="0"
              max="100"
              value={percentage}
              onChange={(e) => setPercentage(Number(e.target.value))}
              className="w-full"
            />
          </div>
        </div>
      ),
    },
    average: {
      title: "Average",
      description: "Find the average of two values",
      controls: (
        <div className="space-y-3">
          <div>
            <label className="text-[10px] font-bold text-text-muted uppercase tracking-wider mb-1 block">
              Second value: {secondaryValue}
            </label>
            <input
              type="range"
              min="0"
              max="2000"
              step="10"
              value={secondaryValue}
              onChange={(e) => setSecondaryValue(Number(e.target.value))}
              className="w-full"
            />
          </div>
        </div>
      ),
    },
  };

  const config = problemConfigs[problemType as keyof typeof problemConfigs] || problemConfigs.percentage;

  return (
    <Card tone="coding" interactive className={["max-w-2xl mx-auto", className].filter(Boolean).join(" ")}>
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="font-bold text-text-primary text-sm">{config.title}</h3>
            <p className="text-xs text-text-muted">{config.description}</p>
          </div>
          <select
            className="text-xs font-mono text-text-muted bg-white px-2 py-1 rounded border border-border"
            value={problemType}
            onChange={(e) => {
              onAction?.("change_problem", { problem_type: e.target.value });
              setProblemType(e.target.value as any);
            }}
            disabled={sessionError !== null}
          >
            <option value="percentage">Percentage Change</option>
            <option value="ratio">Ratio & Proportion</option>
            <option value="interest">Simple Interest</option>
            <option value="profit_loss">Profit & Loss</option>
            <option value="average">Average</option>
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
          <div className="flex-1 min-w-0 space-y-4">
            {/* Equation Balance Visualization */}
            <EquationBalance
              leftValue={value}
              rightValue={result}
              leftLabel="Original"
              rightLabel="Result"
              title={`${config.title} Visualization`}
              className="mb-4"
            />

            {/* Controls */}
            <div className="p-4 rounded-lg border border-border bg-white">
              <h4 className="font-bold text-text-primary text-sm mb-3">Parameters</h4>
              <div className="space-y-3">
                <div>
                  <label className="text-[10px] font-bold text-text-muted uppercase tracking-wider mb-1 block">
                    Base Value: {value.toLocaleString()}
                  </label>
                  <input
                    type="number"
                    value={value}
                    onChange={(e) => setValue(Number(e.target.value))}
                    className="w-full px-3 py-2 rounded-lg border border-border bg-white text-sm text-text-primary focus:outline-none focus:ring-2 focus:ring-primary"
                    disabled={sessionError !== null}
                  />
                </div>
                {config.controls}
              </div>
            </div>

            {/* Apply Button */}
            <div className="flex gap-3">
              <Button
                variant="primary"
                size="sm"
                onClick={applyOperation}
                disabled={sessionError !== null}
              >
                Apply Operation
              </Button>
              <Button variant="ghost" size="sm" onClick={reset} disabled={sessionError !== null}>
                Reset
              </Button>
              <Button variant="ghost" size="sm" onClick={undo} disabled={history.length === 0 || sessionError !== null}>
                Undo
              </Button>
            </div>

            {error && (
              <div className="rounded-lg border border-rose-400/30 p-3 bg-rose-500/5">
                <span className="text-xs text-rose-600">{error}</span>
              </div>
            )}

            {/* Result */}
            {showResult && (
              <div className="p-4 rounded-lg bg-emerald-50 border border-emerald-200">
                <div className="flex items-center justify-between mb-2">
                  <span className="font-bold text-emerald-800">Result</span>
                  <span className="text-xs font-mono text-emerald-600">
                    {result.toLocaleString(undefined, { maximumFractionDigits: 2 })}
                  </span>
                </div>
                <EquationBalance
                  leftValue={value}
                  rightValue={result}
                  leftLabel="Before"
                  rightLabel="After"
                  forceLevel={false}
                />
              </div>
            )}

            {/* History */}
            {history.length > 0 && (
              <div className="pt-4 border-t border-border">
                <h4 className="font-bold text-text-primary text-sm mb-2">Operation History</h4>
                <div className="space-y-1">
                  {history.slice(-5).map((h, i) => (
                    <div key={i} className="flex justify-between text-sm">
                      <span className="text-text-muted">{h.label}</span>
                      <span className="font-mono text-text-primary">{h.value.toLocaleString(undefined, { maximumFractionDigits: 2 })}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>

          <div className="w-full lg:w-72 space-y-3">
            <OperationCounter label="Base" value={Math.round(value)} tone="neutral" />
            <OperationCounter label="Result" value={Math.round(result)} tone="success" />
            <OperationCounter label="Change" value={Math.round(Math.abs(result - value))} tone="warn" />
            <OperationCounter label="Operations" value={history.length} tone="neutral" />
            <div className="rounded-lg border border-border bg-surface p-3 text-[11px]">
              <div className="font-bold text-text-primary mb-2">Problem Type</div>
              <div className="font-mono text-text-secondary capitalize">{problemType.replace("_", " ")}</div>
            </div>
          </div>
        </div>
      </div>
    </Card>
  );
};

export default MathSlider;