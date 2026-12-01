import { useState, useCallback, useMemo } from "react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";
import { OperationCounter } from "@/components/visual-primitives";

const ProbabilityLab = ({
  skillId,
  sessionId,
  sessionStudentId,
  parameters,
  onAction,
  className,
}: {
  skillId?: string;
  sessionId?: string | null;
  sessionStudentId?: string | null;
  parameters?: Record<string, unknown>;
  onAction?: (action: string, payload: Record<string, unknown>) => void;
  className?: string;
}) => {
  const experimentType = (parameters?.experiment_type as string) || "colored_balls";
  const redBalls = Number(parameters?.red_balls) || 3;
  const blueBalls = Number(parameters?.blue_balls) || 5;
  const trials = Number(parameters?.trials) || 100;

  const [results, setResults] = useState<Array<{ draw: number; isRed: boolean }>>([]);
  const [redCount, setRedCount] = useState(0);
  const [blueCount, setBlueCount] = useState(0);
  const [experimentRunning, setExperimentRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [isScored] = useState<boolean>(parameters?.scored === true);

  const sessionError = isScored && (!sessionId || !sessionStudentId)
    ? "This scored activity requires an authorized server session. Please refresh the lesson."
    : null;

  const theoreticalProbability = useMemo(() => {
    const total = redBalls + blueBalls;
    return total > 0 ? redBalls / total : 0;
  }, [redBalls, blueBalls]);

  const experimentalProbability = useMemo(() => {
    const total = redCount + blueCount;
    return total > 0 ? redCount / total : 0;
  }, [redCount, blueCount]);

  const drawBall = useCallback(() => {
    const total = redBalls + blueBalls;
    if (total === 0) return { draw: 0, isRed: false };
    const random = Math.random() * total;
    const isRed = random < redBalls;
    return { draw: isRed ? 1 : 0, isRed };
  }, [redBalls, blueBalls]);

  const runTrial = useCallback(() => {
    const result = drawBall();
    setResults((prev) => [...prev, result]);
    if (result.isRed) setRedCount((c) => c + 1);
    else setBlueCount((c) => c + 1);
    onAction?.("draw_ball", { result });
  }, [drawBall, onAction]);

  const runBatch = useCallback((count: number) => {
    setExperimentRunning(true);
    for (let i = 0; i < count; i++) {
      setTimeout(() => runTrial(), i * 10);
    }
    setTimeout(() => setExperimentRunning(false), count * 10);
  }, [runTrial]);

  const reset = useCallback(() => {
    setResults([]);
    setRedCount(0);
    setBlueCount(0);
    onAction?.("reset", {});
  }, [onAction]);

  const errorMsg = error ? (
    <div className="rounded-lg border border-rose-400/30 p-3 bg-rose-500/5">
      <span className="text-xs text-rose-600">{error}</span>
    </div>
  ) : null;

  return (
    <Card tone="coding" interactive className={["max-w-2xl mx-auto", className].filter(Boolean).join(" ")}>
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="font-bold text-text-primary text-sm">Probability Experimentation Laboratory</h3>
            <p className="text-xs text-text-muted">
              Draw balls with replacement — discover convergence to theoretical probability
            </p>
          </div>
          <span className="text-xs font-mono text-text-muted bg-white px-2 py-1 rounded">
            Theoretical P(red): {(theoreticalProbability * 100).toFixed(1)}%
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
          <div className="flex-1 min-w-0 space-y-4">
            {/* Ball visualization */}
            <div>
              <h4 className="font-bold text-text-primary text-sm mb-2">Bag Contents</h4>
              <div className="flex flex-wrap gap-2">
                {Array.from({ length: redBalls }).map((_, i) => (
                  <div key={i} className="w-8 h-8 rounded-full bg-red-500 border-2 border-red-700 flex items-center justify-center text-[10px] font-bold text-white shadow-sm">
                    R
                  </div>
                ))}
                {Array.from({ length: blueBalls }).map((_, i) => (
                  <div key={i} className="w-8 h-8 rounded-full bg-blue-500 border-2 border-blue-700 flex items-center justify-center text-[10px] font-bold text-white shadow-sm">
                    B
                  </div>
                ))}
              </div>
              <p className="text-[10px] text-text-muted mt-2">
                Red: {redBalls} | Blue: {blueBalls} | Total: {redBalls + blueBalls}
              </p>
            </div>

            {/* Experiment controls */}
            <div className="p-4 rounded-lg border border-border bg-white">
              <h4 className="font-bold text-text-primary text-sm mb-2">Run Experiment</h4>
              <div className="flex flex-wrap gap-2">
                <Button variant="primary" size="sm" onClick={() => runTrial()} disabled={sessionError !== null || experimentRunning}>
                  Draw 1 Ball
                </Button>
                <Button variant="outline" size="sm" onClick={() => runBatch(10)} disabled={sessionError !== null || experimentRunning}>
                  Draw 10 Balls
                </Button>
                <Button variant="outline" size="sm" onClick={() => runBatch(100)} disabled={sessionError !== null || experimentRunning}>
                  Draw 100 Balls
                </Button>
                <Button variant="ghost" size="sm" onClick={reset} disabled={sessionError !== null}>
                  Reset
                </Button>
              </div>
              {experimentRunning && (
                <p className="text-xs text-text-muted mt-2">Running experiment...</p>
              )}
            </div>

            {/* Probability comparison */}
            <div className="p-4 rounded-lg bg-blue-50 border border-blue-200">
              <h4 className="font-bold text-text-primary text-sm mb-2">Probability Comparison</h4>
              <div className="space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-xs text-text-muted">Theoretical P(red)</span>
                  <span className="text-xs font-mono text-blue-800">
                    {(theoreticalProbability * 100).toFixed(2)}%
                  </span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-xs text-text-muted">Experimental P(red)</span>
                  <span className="text-xs font-mono text-emerald-800">
                    {(experimentalProbability * 100).toFixed(2)}%
                  </span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-xs text-text-muted">Total draws</span>
                  <span className="text-xs font-mono text-text-primary">
                    {redCount + blueCount}
                  </span>
                </div>
              </div>
            </div>

            {errorMsg}
          </div>

          <div className="w-full lg:w-72 space-y-3">
            <OperationCounter label="Red draws" value={redCount} tone="neutral" />
            <OperationCounter label="Blue draws" value={blueCount} tone="success" />
            <OperationCounter label="Total draws" value={redCount + blueCount} tone="warn" />
            <div className="rounded-lg border border-border bg-surface p-3 text-[11px]">
              <div className="font-bold text-text-primary mb-2">Experiment</div>
              <div className="space-y-1 text-[10px]">
                <div><span className="text-text-muted">Red balls: </span><span className="font-mono text-text-primary">{redBalls}</span></div>
                <div><span className="text-text-muted">Blue balls: </span><span className="font-mono text-text-primary">{blueBalls}</span></div>
                <div><span className="text-text-muted">Sampling: </span><span className="font-mono text-text-primary">with replacement</span></div>
              </div>
              <p className="text-[10px] text-text-muted mt-2">
                As trials increase, experimental probability converges to theoretical probability.
              </p>
            </div>
          </div>
        </div>
      </div>
    </Card>
  );
};

export default ProbabilityLab;