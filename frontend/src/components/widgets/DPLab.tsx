import { useState, useCallback, useMemo } from "react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";
import { Play, RefreshCw } from "lucide-react";

export interface DPLabProps {
  skillId?: string;
  sessionId?: string | null;
  sessionStudentId?: string | null;
  parameters?: Record<string, unknown>;
  onAction?: (action: string, payload: Record<string, unknown>) => void;
  className?: string;
}

const DEFAULT_COINS = [1, 2, 5];
const DEFAULT_TARGET = 11;

const coinChangeDP = (coins: number[], target: number) => {
  const dp: number[] = new Array(target + 1).fill(Infinity);
  dp[0] = 0;
  const steps: Array<{ amount: number; dp: number[]; coin: number | null; updated: boolean }> = [];
  for (let amount = 1; amount <= target; amount++) {
    for (const coin of coins) {
      if (coin <= amount && dp[amount - coin] !== Infinity) {
        const newVal = dp[amount - coin] + 1;
        if (newVal < dp[amount]) {
          const prev = dp[amount];
          dp[amount] = newVal;
          steps.push({ amount, dp: dp.slice(), coin, updated: true });
        }
      }
    }
    steps.push({ amount, dp: dp.slice(), coin: null, updated: false });
  }
  return { dp, steps };
};

const DPLab = ({
  skillId,
  sessionId,
  sessionStudentId,
  parameters,
  onAction,
  className,
}: DPLabProps) => {
  const [coins, setCoins] = useState<number[]>(
    Array.isArray(parameters?.coins) ? (parameters.coins as number[]).slice() : DEFAULT_COINS
  );
  const [target, setTarget] = useState<number>(DEFAULT_TARGET);
  const { dp, steps } = useMemo(() => coinChangeDP(coins, target), [coins, target]);
  const [stepIndex, setStepIndex] = useState(0);

  const current = steps[stepIndex];

  const stepForward = useCallback(() => {
    if (stepIndex < steps.length - 1) setStepIndex((i) => i + 1);
  }, [steps, stepIndex]);

  const stepBackward = useCallback(() => {
    if (stepIndex > 0) setStepIndex((i) => i - 1);
  }, [stepIndex]);

  const reset = useCallback(() => {
    setStepIndex(0);
    onAction?.("reset", { coins, target });
  }, [coins, target, onAction]);

  return (
    <Card tone="coding" interactive className={["max-w-3xl mx-auto", className].filter(Boolean).join(" ")}>
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="font-bold text-text-primary text-sm">Dynamic Programming Laboratory</h3>
            <p className="text-xs text-text-muted">
              Coin change — build optimal substructure bottom-up
            </p>
          </div>
          <span className="text-xs font-mono text-text-muted bg-white px-2 py-1 rounded">
            O(amount × coins)
          </span>
        </div>
      </div>

      <div className="p-6">
        <div className="flex flex-col lg:flex-row gap-6">
          <div className="flex-1 min-w-0">
            <div className="mb-4">
              <label className="text-[10px] font-bold text-text-muted uppercase tracking-wider mb-2 block">
                Coins (comma-separated)
              </label>
              <input
                className="w-full px-3 py-2 rounded-lg border border-border bg-white text-sm focus:outline-none focus:ring-2 focus:ring-primary font-mono"
                value={coins.join(", ")}
                onChange={(e) => {
                  const parsed = e.target.value.split(",").map(v => Number(v.trim())).filter(v => !Number.isNaN(v) && v > 0);
                  if (parsed.length > 0) setCoins(parsed);
                }}
              />
            </div>
            <div className="mb-4">
              <label className="text-[10px] font-bold text-text-muted uppercase tracking-wider mb-2 block">
                Target amount
              </label>
              <input
                type="number"
                className="w-full px-3 py-2 rounded-lg border border-border bg-white text-sm focus:outline-none focus:ring-2 focus:ring-primary font-mono"
                value={target}
                onChange={(e) => setTarget(Number(e.target.value) || 0)}
              />
            </div>
            <div className="mb-4 p-4 rounded-lg border border-border bg-white space-y-2">
              <div className="flex gap-2">
                <Button variant="outline" size="sm" onClick={stepBackward} disabled={stepIndex <= 0}>
                  Previous
                </Button>
                <Button variant="outline" size="sm" onClick={stepForward} disabled={stepIndex >= steps.length - 1 || steps.length === 0}>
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
                <span className="text-text-muted">Coins</span>
                <span className="font-mono text-text-primary">{coins.join(", ")}</span>
              </div>
              <div className="flex justify-between text-[10px]">
                <span className="text-text-muted">Target</span>
                <span className="font-mono text-text-primary">{target}</span>
              </div>
              <div className="flex justify-between text-[10px]">
                <span className="text-text-muted">Min coins</span>
                <span className="font-mono text-text-primary">{dp[target] === Infinity ? "∞" : dp[target]}</span>
              </div>
              <div className="flex justify-between text-[10px]">
                <span className="text-text-muted">Step</span>
                <span className="font-mono text-text-primary">{stepIndex + 1} / {steps.length}</span>
              </div>
            </div>
            <div className="h-48 overflow-y-auto border border-border rounded-lg p-2 bg-white/5">
              <div className="flex gap-1 mb-2">
                {[...Array(target + 1).keys()].map((i) => (
                  <div key={i} className="text-[10px] text-text-muted font-mono text-center w-8">
                    {i}
                  </div>
                ))}
              </div>
              <div className="flex gap-1">
                {dp.map((val, i) => (
                  <div key={i} className="flex flex-col items-center gap-1">
                    <div className={`w-8 h-8 rounded border flex items-center justify-center font-mono text-xs ${
                      current && current.amount === i ? "bg-primary/20 border-primary" : "border-border bg-white"
                    }`}>
                      {val === Infinity ? "∞" : val}
                    </div>
                    {current && current.amount === i && current.coin !== null && (
                      <span className="text-[9px] text-emerald-600 font-bold">+{current.coin}</span>
                    )}
                  </div>
                ))}
              </div>
            </div>
            {current && (
              <div className="p-3 rounded-lg border border-border/10 bg-white">
                <div className="text-[10px] font-bold text-text-primary mb-1">
                  Amount {current.amount}: {current.updated ? `Updated via coin {current.coin}` : "No improvement"}
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </Card>
  );
};

export default DPLab;
