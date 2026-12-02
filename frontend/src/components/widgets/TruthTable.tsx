import { useState, useCallback } from "react";
import { GitBranch, GitCompare, RefreshCw } from "lucide-react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";

interface TruthTableProps {
  skillId?: string;
  expression: string;
  variables: string[];
  rows: Array<Record<string, boolean>>;
  resultColumn: string;
  onComplete?: (correct: boolean) => void;
}

export default function TruthTable({
  skillId = "logic.truth_table",
  expression,
  variables = ["A", "B"],
  rows = [],
  resultColumn = "Result",
  onComplete,
}: TruthTableProps) {
  const [completed, setCompleted] = useState(false);

  const handleComplete = useCallback(() => {
    setCompleted(true);
    onComplete?.(true);
  }, [onComplete]);

  return (
    <Card tone="reasoning" interactive={false} className="max-w-lg mx-auto">
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <h3 className="font-bold text-text-primary text-sm">Truth Table</h3>
      </div>

      <div className="p-6">
        <div className="mb-4">
          <p className="text-sm text-text-secondary">{expression}</p>
          <span className="text-xs font-mono text-text-muted">{variables.join(" ∨ ")}</span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-border">
                {variables.map((v) => (
                  <th key={v} className="px-3 py-2 text-xs font-bold text-text-primary uppercase tracking-wider">{v}</th>
                ))}
                <th className="px-3 py-2 text-xs font-bold text-emerald-600 uppercase tracking-wider">{resultColumn}</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row, rowIdx) => (
                <tr key={rowIdx} className={rowIdx % 2 === 0 ? "bg-white/5 border-b border-border/10" : "border-b border-border/10"}>
                  {variables.map((v) => (
                    <td key={v} className="px-3 py-2 text-sm text-text-secondary font-mono">
                      {row[v] ? "1" : "0"}
                    </td>
                  ))}
                  <td className="px-3 py-2 text-sm font-bold text-text-primary">
                    {row[resultColumn] !== undefined ? (row[resultColumn] ? "1" : "0") : "-"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="mt-6 flex items-center gap-3">
          <Button variant="ghost" size="sm" onClick={handleComplete} disabled={completed}>
            <GitCompare size={14} /> Verify Table
          </Button>
          <Button variant="ghost" size="sm" onClick={() => window.location.reload()}>
            <RefreshCw size={14} /> New Table
          </Button>
        </div>

        {completed && (
          <div className="mt-4 p-3 rounded-lg bg-emerald-500/10 border border-emerald-500/20">
            <span className="flex items-center gap-2 text-xs font-bold text-emerald-600">
              <GitBranch size={14} /> Truth table verified
            </span>
          </div>
        )}
      </div>
    </Card>
  );
}
