import { useState, useCallback, useMemo } from "react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";
import {
  MemoryCell,
  OperationCounter,
} from "@/components/visual-primitives";

export interface DPLabProps {
  skillId?: string;
  sessionId?: string | null;
  sessionStudentId?: string | null;
  parameters?: Record<string, unknown>;
  onAction?: (action: string, payload: Record<string, unknown>) => void;
  className?: string;
}

const DPLab = ({
  skillId,
  sessionId,
  sessionStudentId,
  parameters,
  onAction,
  className,
}: DPLabProps) => {
  const problemType = (parameters?.problem_type as string) || "fibonacci"; // fibonacci, knapsack, lcs, lis, coin_change, grid_paths, edit_distance
  const inputN = Number(parameters?.n) || 6;
  const inputW = Number(parameters?.capacity) || 10;
  const weights = Array.isArray(parameters?.weights) ? (parameters.weights as number[]) : [2, 3, 4, 5];
  const values = Array.isArray(parameters?.values) ? (parameters.values as number[]) : [3, 4, 5, 6];
  const string1 = (parameters?.string1 as string) || "ABCBDAB";
  const string2 = (parameters?.string2 as string) || "BDCABA";

  const [dpTable, setDpTable] = useState<number[][]>([]);
  const [stepIndex, setStepIndex] = useState(0);
  const [frames, setFrames] = useState<Array<{
    table: number[][];
    action: string;
    description: string;
    cell?: { i: number; j: number; value: number };
    dependencies?: Array<{ i: number; j: number }>;
  }>>([]);
  const [result, setResult] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [completed, setCompleted] = useState(false);

  const isScored = parameters?.scored === true;
  const sessionError = isScored && (!sessionId || !sessionStudentId)
    ? "This scored activity requires an authorized server session. Please refresh the lesson."
    : null;

  const buildFrames = useCallback((type: string) => {
    const newFrames: Array<{
      table: number[][];
      action: string;
      description: string;
      cell?: { i: number; j: number; value: number };
      dependencies?: Array<{ i: number; j: number }>;
    }> = [];

    if (type === "fibonacci") {
      const n = inputN;
      const table = Array(n + 1).fill(0);
      table[0] = 0;
      if (n >= 1) table[1] = 1;

      newFrames.push({
        table: [table.slice()],
        action: "init",
        description: `Initialize DP table: dp[0]=0, dp[1]=1`,
        cell: { i: 0, j: 0, value: 0 },
      });

      for (let i = 2; i <= n; i++) {
        table[i] = table[i - 1] + table[i - 2];
        newFrames.push({
          table: [table.slice()],
          action: "compute",
          description: `dp[${i}] = dp[${i-1}] + dp[${i-2}] = ${table[i-1]} + ${table[i-2]} = ${table[i]}`,
          cell: { i, j: 0, value: table[i] },
          dependencies: [{ i: i - 1, j: 0 }, { i: i - 2, j: 0 }],
        });
      }

      setResult(table[n]);
      newFrames.push({
        table: [table.slice()],
        action: "complete",
        description: `Fibonacci(${n}) = ${table[n]}`,
        cell: { i: n, j: 0, value: table[n] },
      });
    }

    if (type === "knapsack") {
      const n = weights.length;
      const W = inputW;
      const table = Array.from({ length: n + 1 }, () => Array(W + 1).fill(0));

      newFrames.push({
        table: table.map(row => [...row]),
        action: "init",
        description: `Initialize ${n+1}×${W+1} DP table with zeros`,
      });

      for (let i = 1; i <= n; i++) {
        for (let w = 0; w <= W; w++) {
          if (weights[i - 1] <= w) {
            const include = values[i - 1] + table[i - 1][w - weights[i - 1]];
            const exclude = table[i - 1][w];
            table[i][w] = Math.max(include, exclude);
            newFrames.push({
              table: table.map(row => [...row]),
              action: "compute",
              description: `Item ${i} (w=${weights[i-1]}, v=${values[i-1]}): max(include=${include}, exclude=${exclude}) = ${table[i][w]}`,
              cell: { i, j: w, value: table[i][w] },
              dependencies: [{ i: i - 1, j: w }, { i: i - 1, j: w - weights[i - 1] }],
            });
          } else {
            table[i][w] = table[i - 1][w];
            newFrames.push({
              table: table.map(row => [...row]),
              action: "compute",
              description: `Item ${i} too heavy (w=${weights[i-1]} > ${w}): dp[${i}][${w}] = dp[${i-1}][${w}] = ${table[i][w]}`,
              cell: { i, j: w, value: table[i][w] },
              dependencies: [{ i: i - 1, j: w }],
            });
          }
        }
      }

      setResult(table[n][W]);
      newFrames.push({
        table: table.map(row => [...row]),
        action: "complete",
        description: `Maximum value for capacity ${W}: ${table[n][W]}`,
        cell: { i: n, j: W, value: table[n][W] },
      });
    }

    if (type === "lcs") {
      const s1 = string1;
      const s2 = string2;
      const m = s1.length;
      const n = s2.length;
      const table = Array.from({ length: m + 1 }, () => Array(n + 1).fill(0));

      newFrames.push({
        table: table.map(row => [...row]),
        action: "init",
        description: `Initialize LCS table for "${s1}" and "${s2}"`,
      });

      for (let i = 1; i <= m; i++) {
        for (let j = 1; j <= n; j++) {
          if (s1[i - 1] === s2[j - 1]) {
            table[i][j] = table[i - 1][j - 1] + 1;
            newFrames.push({
              table: table.map(row => [...row]),
              action: "match",
              description: `Match: ${s1[i-1]} == ${s2[j-1]} → dp[${i}][${j}] = dp[${i-1}][${j-1}] + 1 = ${table[i][j]}`,
              cell: { i, j, value: table[i][j] },
              dependencies: [{ i: i - 1, j: j - 1 }],
            });
          } else {
            table[i][j] = Math.max(table[i - 1][j], table[i][j - 1]);
            newFrames.push({
              table: table.map(row => [...row]),
              action: "no_match",
              description: `No match: ${s1[i-1]} != ${s2[j-1]} → dp[${i}][${j}] = max(${table[i-1][j]}, ${table[i][j-1]}) = ${table[i][j]}`,
              cell: { i, j, value: table[i][j] },
              dependencies: [{ i: i - 1, j }, { i, j: j - 1 }],
            });
          }
        }
      }

      setResult(table[m][n]);
      newFrames.push({
        table: table.map(row => [...row]),
        action: "complete",
        description: `LCS length: ${table[m][n]}`,
        cell: { i: m, j: n, value: table[m][n] },
      });
    }

    if (type === "lis") {
      const arr = Array.from({ length: inputN }, (_, i) => (i * 7 + 3) % 20 + 1); // Generate pseudo-random sequence
      const n = arr.length;
      const table = Array(n).fill(1);

      newFrames.push({
        table: [table.slice()],
        action: "init",
        description: `Initialize LIS table: each element has LIS length 1`,
        cell: { i: 0, j: 0, value: 1 },
      });

      for (let i = 1; i < n; i++) {
        for (let j = 0; j < i; j++) {
          if (arr[j] < arr[i] && table[j] + 1 > table[i]) {
            table[i] = table[j] + 1;
            newFrames.push({
              table: [table.slice()],
              action: "update",
              description: `arr[${j}]=${arr[j]} < arr[${i}]=${arr[i]} → dp[${i}] = max(${table[i]}, dp[${j}]+1) = ${table[i]}`,
              cell: { i, j: 0, value: table[i] },
              dependencies: [{ i: j, j: 0 }],
            });
          }
        }
      }

      const maxLen = Math.max(...table);
      setResult(maxLen);
      newFrames.push({
        table: [table.slice()],
        action: "complete",
        description: `LIS length: ${maxLen}`,
        cell: { i: table.indexOf(maxLen), j: 0, value: maxLen },
      });
    }

    if (type === "coin_change") {
      const coins = weights;
      const amount = inputW;
      const table = Array(amount + 1).fill(Infinity);
      table[0] = 0;

      newFrames.push({
        table: [table.slice()],
        action: "init",
        description: `Initialize coin change table: dp[0]=0, rest=∞`,
        cell: { i: 0, j: 0, value: 0 },
      });

      for (let coin of coins) {
        for (let a = coin; a <= amount; a++) {
          if (table[a - coin] + 1 < table[a]) {
            table[a] = table[a - coin] + 1;
            newFrames.push({
              table: [table.slice()],
              action: "update",
              description: `Coin ${coin}: dp[${a}] = min(${table[a]}, dp[${a-coin}]+1) = ${table[a]}`,
              cell: { i: a, j: 0, value: table[a] },
              dependencies: [{ i: a - coin, j: 0 }],
            });
          }
        }
      }

      const finalResult = table[amount] === Infinity ? -1 : table[amount];
      setResult(finalResult);
      newFrames.push({
        table: [table.slice()],
        action: "complete",
        description: `Minimum coins for amount ${amount}: ${finalResult}`,
        cell: { i: amount, j: 0, value: finalResult },
      });
    }

    if (type === "grid_paths") {
      const m = inputN;
      const n = inputW;
      const table = Array.from({ length: m }, () => Array(n).fill(0));

      for (let i = 0; i < m; i++) table[i][0] = 1;
      for (let j = 0; j < n; j++) table[0][j] = 1;

      newFrames.push({
        table: table.map(row => [...row]),
        action: "init",
        description: `Initialize grid ${m}×${n}: first row and column = 1`,
      });

      for (let i = 1; i < m; i++) {
        for (let j = 1; j < n; j++) {
          table[i][j] = table[i - 1][j] + table[i][j - 1];
          newFrames.push({
            table: table.map(row => [...row]),
            action: "compute",
            description: `dp[${i}][${j}] = dp[${i-1}][${j}] + dp[${i}][${j-1}] = ${table[i-1][j]} + ${table[i][j-1]} = ${table[i][j]}`,
            cell: { i, j, value: table[i][j] },
            dependencies: [{ i: i - 1, j }, { i, j: j - 1 }],
          });
        }
      }

      setResult(table[m - 1][n - 1]);
      newFrames.push({
        table: table.map(row => [...row]),
        action: "complete",
        description: `Number of paths from (0,0) to (${m-1},${n-1}): ${table[m-1][n-1]}`,
        cell: { i: m - 1, j: n - 1, value: table[m-1][n-1] },
      });
    }

    if (type === "edit_distance") {
      const s1 = string1;
      const s2 = string2;
      const m = s1.length;
      const n = s2.length;
      const table = Array.from({ length: m + 1 }, () => Array(n + 1).fill(0));

      for (let i = 0; i <= m; i++) table[i][0] = i;
      for (let j = 0; j <= n; j++) table[0][j] = j;

      newFrames.push({
        table: table.map(row => [...row]),
        action: "init",
        description: `Initialize edit distance table for "${s1}" → "${s2}"`,
      });

      for (let i = 1; i <= m; i++) {
        for (let j = 1; j <= n; j++) {
          if (s1[i - 1] === s2[j - 1]) {
            table[i][j] = table[i - 1][j - 1];
            newFrames.push({
              table: table.map(row => [...row]),
              action: "match",
              description: `Match ${s1[i-1]} == ${s2[j-1]} → no operation needed`,
              cell: { i, j, value: table[i][j] },
              dependencies: [{ i: i - 1, j: j - 1 }],
            });
          } else {
            const insert = table[i][j - 1] + 1;
            const delete_ = table[i - 1][j] + 1;
            const replace = table[i - 1][j - 1] + 1;
            table[i][j] = Math.min(insert, delete_, replace);
            const ops = [];
            if (table[i][j] === insert) ops.push(`insert(${insert})`);
            if (table[i][j] === delete_) ops.push(`delete(${delete_})`);
            if (table[i][j] === replace) ops.push(`replace(${replace})`);
            newFrames.push({
              table: table.map(row => [...row]),
              action: "compute",
              description: `No match: min(insert=${insert}, delete=${delete_}, replace=${replace}) = ${table[i][j]}`,
              cell: { i, j, value: table[i][j] },
              dependencies: [{ i, j: j - 1 }, { i: i - 1, j }, { i: i - 1, j: j - 1 }],
            });
          }
        }
      }

      setResult(table[m][n]);
      newFrames.push({
        table: table.map(row => [...row]),
        action: "complete",
        description: `Edit distance: ${table[m][n]}`,
        cell: { i: m, j: n, value: table[m][n] },
      });
    }

    setFrames(newFrames);
    setStepIndex(0);
    setCompleted(false);
    setDpTable([]);
  }, [inputN, inputW, weights, values, string1, string2]);

  const stepForward = useCallback(() => {
    if (stepIndex >= frames.length - 1) return;
    const nextFrame = frames[stepIndex + 1];
    setStepIndex(i => i + 1);
    if (nextFrame.table.length > 0) {
      setDpTable(nextFrame.table);
    }
    onAction?.("step_forward", { step: stepIndex + 1, action: nextFrame.action });
  }, [stepIndex, frames, onAction]);

  const stepBackward = useCallback(() => {
    if (stepIndex <= 0) return;
    const prevFrame = frames[stepIndex - 1];
    setStepIndex(i => i - 1);
    if (prevFrame.table.length > 0) {
      setDpTable(prevFrame.table);
    }
    onAction?.("step_backward", { step: stepIndex - 1, action: prevFrame.action });
  }, [stepIndex, frames, onAction]);

  const reset = useCallback(() => {
    setDpTable([]);
    setFrames([]);
    setStepIndex(0);
    setResult(null);
    setError(null);
    setCompleted(false);
    onAction?.("reset", {});
  }, [onAction]);

  const runOperation = useCallback((type: string) => {
    setError(null);
    buildFrames(type);
  }, [buildFrames]);

  return (
    <Card tone="coding" interactive className={["max-w-4xl mx-auto", className].filter(Boolean).join(" ")}>
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="font-bold text-text-primary text-sm">Dynamic Programming Laboratory</h3>
            <p className="text-xs text-text-muted">
              Tabulation, state transitions, optimal substructure, overlapping subproblems
            </p>
          </div>
          <select
            className="text-xs font-mono text-text-muted bg-white px-2 py-1 rounded border border-border"
            value={problemType}
            onChange={(e) => {
              onAction?.("change_problem", { problem_type: e.target.value });
              runOperation(e.target.value);
            }}
            disabled={sessionError !== null}
          >
            <option value="fibonacci">Fibonacci (1D DP)</option>
            <option value="knapsack">0/1 Knapsack (2D DP)</option>
            <option value="lcs">Longest Common Subsequence</option>
            <option value="lis">Longest Increasing Subsequence</option>
            <option value="coin_change">Coin Change</option>
            <option value="grid_paths">Grid Paths</option>
            <option value="edit_distance">Edit Distance</option>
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
            {/* DP Table Visualization */}
            <div>
              <h4 className="font-bold text-text-primary text-sm mb-2">DP Table</h4>
              <div className="overflow-x-auto">
                {dpTable.length > 0 && dpTable[0] && (
                  <table className="w-full border-collapse font-mono text-xs">
                    <tbody>
                      {dpTable[0].map((_, colIdx) => (
                        <tr key={colIdx}>
                          {dpTable.map((row, rowIdx) => {
                            const cell = frames[stepIndex]?.cell;
                            const isCurrent = cell && cell.i === rowIdx && cell.j === colIdx;
                            const isDep = frames[stepIndex]?.dependencies?.some(d => d.i === rowIdx && d.j === colIdx);
                            return (
                              <td
                                key={rowIdx}
                                className={`w-10 h-10 text-center border border-border ${
                                  isCurrent ? "bg-blue-100 text-blue-800 font-bold" :
                                  isDep ? "bg-amber-100 text-amber-800 font-bold" :
                                  "bg-white text-text-primary"
                                }`}
                              >
                                {row[colIdx] === Infinity ? "∞" : row[colIdx]}
                              </td>
                            );
                          })}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                )}
              </div>
            </div>

            {frames.length > 0 && (
              <div className="p-3 rounded-lg bg-blue-50 border border-blue-200">
                <div className="flex items-center justify-between">
                  <span className="font-bold text-text-primary text-sm">Step {stepIndex + 1} / {frames.length}</span>
                  <span className="text-xs font-mono text-blue-600">{frames[stepIndex]?.action}</span>
                </div>
                <p className="text-sm text-text-secondary mt-1">{frames[stepIndex]?.description}</p>
              </div>
            )}

            {result !== null && (
              <div className="p-3 rounded-lg bg-emerald-50 border border-emerald-200">
                <span className="font-bold text-emerald-800">Result: </span>
                <span className="font-mono text-emerald-600">{result}</span>
              </div>
            )}

            {error && (
              <div className="rounded-lg border border-rose-400/30 p-3 bg-rose-500/5">
                <span className="text-xs text-rose-600">{error}</span>
              </div>
            )}

            <div className="flex flex-wrap gap-2">
              <Button variant="outline" size="sm" onClick={stepBackward} disabled={stepIndex <= 0}>
                Previous
              </Button>
              <Button variant="outline" size="sm" onClick={stepForward} disabled={stepIndex >= frames.length - 1}>
                Next Step
              </Button>
              <Button variant="ghost" size="sm" onClick={reset}>
                Reset
              </Button>
            </div>
          </div>

          <div className="w-full lg:w-72 space-y-3">
            <OperationCounter label="Table Size" value={`${dpTable.length}×${dpTable[0]?.length || 0}`} tone="neutral" />
            <OperationCounter label="Steps" value={frames.length} tone="success" />
            <OperationCounter label="Current" value={stepIndex + 1} tone="warn" />
            <div className="rounded-lg border border-border bg-surface p-3 text-[11px]">
              <div className="font-bold text-text-primary mb-2">Problems</div>
              <div className="space-y-1">
                <Button variant="outline" size="xs" className="w-full justify-start" onClick={() => runOperation("fibonacci")} disabled={sessionError !== null}>Fibonacci</Button>
                <Button variant="outline" size="xs" className="w-full justify-start" onClick={() => runOperation("knapsack")} disabled={sessionError !== null}>Knapsack</Button>
                <Button variant="outline" size="xs" className="w-full justify-start" onClick={() => runOperation("lcs")} disabled={sessionError !== null}>LCS</Button>
                <Button variant="outline" size="xs" className="w-full justify-start" onClick={() => runOperation("lis")} disabled={sessionError !== null}>LIS</Button>
                <Button variant="outline" size="xs" className="w-full justify-start" onClick={() => runOperation("coin_change")} disabled={sessionError !== null}>Coin Change</Button>
                <Button variant="outline" size="xs" className="w-full justify-start" onClick={() => runOperation("grid_paths")} disabled={sessionError !== null}>Grid Paths</Button>
                <Button variant="outline" size="xs" className="w-full justify-start" onClick={() => runOperation("edit_distance")} disabled={sessionError !== null}>Edit Distance</Button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </Card>
  );
};

export default DPLab;