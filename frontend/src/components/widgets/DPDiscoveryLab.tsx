import { useState, useCallback, useMemo } from "react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";
import { OperationCounter } from "@/components/visual-primitives";

interface DPCell {
  i: number;
  j: number;
  value: number | null;
  locked: boolean;
  computed: boolean;
}

interface DPTableState {
  rows: number;
  cols: number;
  cells: DPCell[][];
  dependencies: Map<string, Array<{ i: number; j: number }>>;
}

const DPDiscoveryLab = ({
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
  const problemType = (parameters?.problem_type as string) || "fibonacci";
  const n = Number(parameters?.n) || 6;
  const W = Number(parameters?.capacity) || 10;

  const [table, setTable] = useState<DPCell[][]>([]);
  const [stepIndex, setStepIndex] = useState(0);
  const [frames, setFrames] = useState<Array<{
    table: DPCell[][];
    action: string;
    description: string;
    cell?: { i: number; j: number };
    dependencies?: Array<{ i: number; j: number }>;
  }>>([]);
  const [result, setResult] = useState<number | null>(null);
  const [completed, setCompleted] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [isConstructionMode, setIsConstructionMode] = useState(false);

  const isScored = parameters?.scored === true;
  const sessionError = isScored && (!sessionId || !sessionStudentId)
    ? "This scored activity requires an authorized server session. Please refresh the lesson."
    : null;

  const buildTable = useCallback(() => {
    const rows = problemType === "knapsack" ? n + 1 : n + 1;
    const cols = problemType === "knapsack" ? W + 1 : 1;
    const initialCells: DPCell[][] = Array.from({ length: rows }, () =>
      Array.from({ length: cols }, () => ({ i: 0, j: 0, value: null, locked: false, computed: false }))
    );

    // Initialize base cases
    if (problemType === "fibonacci") {
      initialCells[0][0] = { i: 0, j: 0, value: 0, locked: true, computed: true };
      if (n >= 1) initialCells[1][0] = { i: 1, j: 0, value: 1, locked: true, computed: true };
    } else if (problemType === "knapsack") {
      // Initialize row 0 and col 0 as 0
      for (let i = 0; i <= n; i++) initialCells[i][0] = { i, j: 0, value: 0, locked: true, computed: true };
      for (let j = 0; j <= W; j++) initialCells[0][j] = { i: 0, j, value: 0, locked: true, computed: true };
    }

    setTable(initialCells);
    setStepIndex(0);
    setFrames([]);
    setResult(null);
    setCompleted(false);
    setError(null);
  }, [n, W, problemType]);

  const computeCell = useCallback((i: number, j: number): number | null => {
    const current = table[i]?.[j];
    if (current?.computed && current.value !== null) return current.value;

    let value: number | null = null;
    const deps: Array<{ i: number; j: number }> = [];

    if (problemType === "fibonacci") {
      if (i <= 1) return i;
      deps.push({ i: i - 1, j: 0 }, { i: i - 2, j: 0 });
      const v1 = table[i - 1]?.[0]?.value;
      const v2 = table[i - 2]?.[0]?.value;
      if (v1 !== null && v2 !== null) value = v1 + v2;
    } else if (problemType === "knapsack") {
      const weights = [2, 3, 4, 5];
      const values = [3, 4, 5, 6];
      deps.push({ i: i - 1, j });
      const prev = table[i - 1]?.[j]?.value;
      if (prev !== null) value = prev;
      if (weights[i - 1] <= j) {
        deps.push({ i: i - 1, j: j - weights[i - 1] });
        const withItem = table[i - 1]?.[j - weights[i - 1]]?.value;
        if (withItem !== null) {
          const candidate = withItem + values[i - 1];
          if (value === null || candidate > value) value = candidate;
        }
      }
    }

    return value;
  }, [table, problemType, n, W]);

  const setCellValue = useCallback((i: number, j: number, value: number) => {
    setTable((prev) => {
      const next = prev.map((row, rowIdx) =>
        row.map((cell, colIdx) => {
          if (rowIdx === i && colIdx === j) {
            return { ...cell, value, computed: true, locked: false };
          }
          return cell;
        })
      );
      return next;
    });
    onAction?.("compute_cell", { i, j, value });
  }, [onAction]);

  const autoComplete = useCallback(() => {
    if (problemType === "fibonacci") {
      for (let i = 2; i <= n; i++) {
        const val = computeCell(i, 0);
        if (val !== null) setCellValue(i, 0, val);
      }
      setResult(computeCell(n, 0) || 0);
    } else if (problemType === "knapsack") {
      const weights = [2, 3, 4, 5];
      const values = [3, 4, 5, 6];
      for (let i = 1; i <= n; i++) {
        for (let j = 1; j <= W; j++) {
          let best = table[i - 1]?.[j]?.value ?? 0;
          if (weights[i - 1] <= j) {
            const prev = table[i - 1]?.[j - weights[i - 1]]?.value ?? 0;
            best = Math.max(best, prev + values[i - 1]);
          }
          setCellValue(i, j, best);
        }
      }
      setResult(table[n]?.[W]?.value ?? 0);
    }
    setCompleted(true);
  }, [problemType, n, W, table, computeCell, setCellValue]);

  const reset = useCallback(() => {
    buildTable();
    onAction?.("reset", {});
  }, [buildTable, onAction]);

  const cellValue = useMemo(() => {
    return table.flat().filter((c) => c.value !== null).length;
  }, [table]);

  return (
    <Card tone="coding" interactive className={["max-w-4xl mx-auto", className].filter(Boolean).join(" ")}>
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="font-bold text-text-primary text-sm">DP Table Construction Laboratory</h3>
            <p className="text-xs text-text-muted">
              Build the DP table cell by cell — discover optimal substructure
            </p>
          </div>
          <select
            className="text-xs font-mono text-text-muted bg-white px-2 py-1 rounded border border-border"
            value={problemType}
            onChange={(e) => {
              onAction?.("change_problem", { problem_type: e.target.value });
              buildTable();
            }}
            disabled={sessionError !== null}
          >
            <option value="fibonacci">Fibonacci (1D DP)</option>
            <option value="knapsack">0/1 Knapsack (2D DP)</option>
          </select>
          <button
            onClick={autoComplete}
            className="text-xs font-mono text-text-muted bg-white px-2 py-1 rounded border border-border hover:bg-primary/5"
            disabled={sessionError !== null || completed}
          >
            Auto-complete
          </button>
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
            {/* DP Table */}
            <div>
              <h4 className="font-bold text-text-primary text-sm mb-2">DP Table</h4>
              <div className="overflow-x-auto">
                <table className="w-full border-collapse font-mono text-xs">
                  <tbody>
                    {table.map((row, i) => (
                      <tr key={i}>
                        {row.map((cell, j) => {
                          const isLocked = cell.locked;
                          const isComputed = cell.computed;
                          const isEditable = !isLocked && isConstructionMode;
                          return (
                            <td
                              key={j}
                              className={`w-12 h-12 text-center border border-border ${
                                isLocked ? "bg-slate-100 text-slate-500" :
                                isComputed ? "bg-blue-50 text-blue-800 font-bold" :
                                "bg-white text-text-primary"
                              }`}
                              onClick={() => {
                                if (!isEditable) return;
                                const val = computeCell(cell.i, cell.j);
                                if (val !== null) setCellValue(cell.i, cell.j, val);
                              }}
                              title={cell.locked ? "Base case (locked)" : isComputed ? `Computed: ${cell.value}` : "Click to compute"}
                            >
                              {cell.value !== null ? cell.value : "—"}
                            </td>
                          );
                        })}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            {/* Controls */}
            <div className="flex flex-wrap gap-2">
              <button
                onClick={() => setIsConstructionMode((v) => !v)}
                className={`text-xs font-mono px-3 py-1.5 rounded border ${isConstructionMode ? "bg-primary text-white border-primary" : "bg-white border-border text-text-primary"}`}
              >
                {isConstructionMode ? "Auto Mode" : "Manual Mode"}
              </button>
              <button onClick={reset} className="text-xs font-mono px-3 py-1.5 rounded border border-border text-text-primary">
                Reset Table
              </button>
              <button
                onClick={() => {
                  const val = computeCell(table.length - 1, table[0]?.length - 1);
                  if (val !== null) setCellValue(table.length - 1, table[0]?.length - 1, val);
                }}
                className="text-xs font-mono px-3 py-1.5 rounded border border-border text-text-primary"
                disabled={completed}
              >
                Compute Next Cell
              </button>
              {error && (
                <div className="rounded-lg border border-rose-400/30 p-3 bg-rose-500/5">
                  <span className="text-xs text-rose-600">{error}</span>
                </div>
              )}
            </div>

            <div className="mt-4 p-4 rounded-lg border border-border bg-surface-light">
              <p className="text-xs text-text-muted">
                <span className="font-bold text-text-primary">How it works:</span>{" "}
                Build each cell using previously computed values. In manual mode,
                click a cell to compute it from its dependencies.
              </p>
            </div>
          </div>

          <div className="w-full lg:w-72 space-y-3">
            <OperationCounter label="Cells computed" value={cellValue} tone="neutral" />
            <OperationCounter label="Total cells" value={table.flat().length} tone="success" />
            <OperationCounter label="Problem size" value={n} tone="warn" />
            <div className="rounded-lg border border-border bg-surface p-3 text-[11px]">
              <div className="font-bold text-text-primary mb-2">DP Problem</div>
              <div className="space-y-1 text-[10px]">
                <div><span className="text-text-muted">Type: </span><span className="font-mono text-text-primary capitalize">{problemType.replace("_", " ")}</span></div>
                <div><span className="text-text-muted">Size: </span><span className="font-mono text-text-primary">{n}</span></div>
                <div><span className="text-text-muted">Progress: </span><span className="font-mono text-text-primary">{Math.round((cellValue / table.flat().length) * 100)}%</span></div>
                {completed && (
                  <div className="text-emerald-600 font-medium mt-1">
                    Result: {result}
                  </div>
                )}
              </div>
            </div>
          </div>
        </div>
      </div>
    </Card>
  );
};

export default DPDiscoveryLab;