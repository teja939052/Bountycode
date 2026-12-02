import { useState, useCallback, useMemo } from "react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";
import { Play, RefreshCw } from "lucide-react";

export interface RecursionLabProps {
  skillId?: string;
  sessionId?: string | null;
  sessionStudentId?: string | null;
  parameters?: Record<string, unknown>;
  onAction?: (action: string, payload: Record<string, unknown>) => void;
  className?: string;
}

const factorialTrace = (n: number) => {
  const frames: Array<{ n: number; phase: "call" | "return"; result: number | null; depth: number }> = [];
  const recurse = (k: number, depth: number) => {
    frames.push({ n: k, phase: "call", result: null, depth });
    if (k <= 1) {
      frames.push({ n: k, phase: "return", result: 1, depth });
      return 1;
    }
    const sub = recurse(k - 1, depth + 1);
    const result = k * sub;
    frames.push({ n: k, phase: "return", result, depth });
    return result;
  };
  recurse(n, 0);
  return frames;
};

const RecursionLab = ({
  skillId,
  sessionId,
  sessionStudentId,
  parameters,
  onAction,
  className,
}: RecursionLabProps) => {
  const [n, setN] = useState<number>(
    parameters?.n != null ? Number(parameters.n) : 5
  );
  const frames = useMemo(() => factorialTrace(n), [n]);
  const [stepIndex, setStepIndex] = useState(0);

  const current = frames[stepIndex];
  const maxDepth = useMemo(() => Math.max(...frames.map(f => f.depth)), [frames]);

  const stepForward = useCallback(() => {
    if (stepIndex < frames.length - 1) setStepIndex((i) => i + 1);
  }, [frames, stepIndex]);

  const stepBackward = useCallback(() => {
    if (stepIndex > 0) setStepIndex((i) => i - 1);
  }, [stepIndex]);

  const reset = useCallback(() => {
    setStepIndex(0);
    onAction?.("reset", { n });
  }, [n, onAction]);

  return (
    <Card tone="coding" interactive className={["max-w-3xl mx-auto", className].filter(Boolean).join(" ")}>
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="font-bold text-text-primary text-sm">Recursion Laboratory</h3>
            <p className="text-xs text-text-muted">
              Factorial recursion — watch the call stack grow and unwind
            </p>
          </div>
          <span className="text-xs font-mono text-text-muted bg-white px-2 py-1 rounded">
            O(n) time · O(n) stack
          </span>
        </div>
      </div>

      <div className="p-6">
        <div className="flex flex-col lg:flex-row gap-6">
          <div className="flex-1 min-w-0">
            <div className="mb-4">
              <label className="text-[10px] font-bold text-text-muted uppercase tracking-wider mb-2 block">
                Input n
              </label>
              <input
                type="number"
                min="0"
                max="10"
                className="w-full px-3 py-2 rounded-lg border border-border bg-white text-sm focus:outline-none focus:ring-2 focus:ring-primary font-mono"
                value={n}
                onChange={(e) => setN(Math.max(0, Math.min(10, Number(e.target.value) || 0)))}
              />
            </div>
            <div className="mb-4 p-4 rounded-lg border border-border bg-white space-y-2">
              <div className="flex gap-2">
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

          <div className="w-full lg:w-72 space-y-3">
            <div className="space-y-2">
              <div className="flex justify-between text-[10px]">
                <span className="text-text-muted">n</span>
                <span className="font-mono text-text-primary">{n}</span>
              </div>
              <div className="flex justify-between text-[10px]">
                <span className="text-text-muted">Max depth</span>
                <span className="font-mono text-text-primary">{maxDepth}</span>
              </div>
              <div className="flex justify-between text-[10px]">
                <span className="text-text-muted">Step</span>
                <span className="font-mono text-text-primary">{stepIndex + 1} / {frames.length}</span>
              </div>
            </div>
            <div className="h-64 flex flex-col items-center gap-1 overflow-y-auto border border-border rounded-lg p-2 bg-white/5">
              {frames.map((f, i) => (
                <div key={i} className={`flex items-center gap-2 transition-all ${
                  i === stepIndex ? "ring-2 ring-primary" : ""
                }`}>
                  <div className="w-8 text-[10px] text-text-muted text-right">{`depth ${f.depth}`}</div>
                  <div className={`flex-1 h-6 rounded border flex items-center justify-center font-mono text-xs ${
                    f.phase === "call"
                      ? "bg-blue-50 border-blue-300 text-blue-700"
                      : "bg-emerald-50 border-emerald-300 text-emerald-700"
                  }`}>
                    {f.phase === "call" ? `fact(${f.n})` : `fact(${f.n}) = ${f.result}`}
                  </div>
                </div>
              ))}
            </div>
            {current && (
              <div className="p-3 rounded-lg border border-border/10 bg-white">
                <div className="text-[10px] font-bold text-text-primary mb-1">
                  {current.phase === "call" ? `Calling fact(${current.n})` : `Returning ${current.result} from fact(${current.n})`}
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </Card>
  );
};

export default RecursionLab;
