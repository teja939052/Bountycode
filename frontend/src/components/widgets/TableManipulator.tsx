import React, { useState, useCallback, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { CheckCircle, XCircle, Plus, Minus, Terminal, Database, Play, RefreshCw } from "lucide-react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";
import api from "@/services/api";

/**
 * TableManipulator — SQL relational transformations laboratory.
 *
 * Students manipulate tables through filtering, projection, joining,
 * aggregation, sorting, and limiting.
 *
 * Teaches: INNER JOIN vs LEFT JOIN, unmatched rows, NULL semantics,
 * ON vs WHERE behavior.
 *
 * Connects to backend: relational_table_v1 simulation engine.
 */

interface TableManipulatorProps {
  skillId?: string;
  sessionId?: string;
  sessionStudentId?: string;
  onAction?: (action: string, payload: Record<string, unknown>) => void;
}

const SAMPLE_TABLES = {
  students: [
    { id: 1, name: "Arun", dept_id: 1 },
    { id: 2, name: "Priya", dept_id: 2 },
    { id: 3, name: "Ravi", dept_id: 3 },
  ],
  departments: [
    { id: 1, name: "CSE" },
    { id: 2, name: "ECE" },
  ],
};

export default function TableManipulator({
  skillId = "sql.inner_join",
  sessionId,
  sessionStudentId,
  onAction,
}: TableManipulatorProps) {
  const [tables, setTables] = useState<Record<string, any[]>>(SAMPLE_TABLES);
  const [currentResult, setCurrentResult] = useState<any[] | null>(null);
  const [operationHistory, setOperationHistory] = useState<Array<{ action: string; detail: string }>>([]);
  const [completed, setCompleted] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [sessionIdFromProp, setSessionId] = useState<string | null>(null);
  const [localStudentId,setLocalStudentId] = useState<string | null>(null);

  useEffect(() => {
    const init = async () => {
      try {
        if (sessionId && sessionStudentId) return;
        const started = await api.lessonRuntime.startSession(skillId);
        setSessionId(started.session_id);
        setLocalStudentId(started.student_id);
        const view = await api.lessonRuntime.getSimulationView(
          started.session_id,
          started.student_id,
          `${skillId}_step_0`
        );
        if (Array.isArray(view.view.current_result)) {
          setCurrentResult(view.view.current_result);
        }
        if (Array.isArray(view.view.operation_history) && view.view.operation_history.every(v => v && typeof v.action === "string" && typeof v.detail === "string")) {
          setOperationHistory(view.view.operation_history);
        }
      } catch {
        setTables(SAMPLE_TABLES);
      }
    };
    init();
  }, [skillId, sessionId, sessionStudentId]);

  const handleOperation = useCallback(
    async (action: string, payload: Record<string, unknown>) => {
      const sid = sessionId || sessionIdFromProp;
      const student = sessionStudentId || localStudentId;
      if (!sid || !student) { setError("An authorized lesson session is required for table operations."); return; }

      try {
        await api.lessonRuntime.submitInteraction(
          sid,
          student,
          action,
          { ...payload, submission_id: `sql_${Date.now()}` }
        );

        const view = await api.lessonRuntime.getSimulationView(
          sid,
          student,
          `${skillId}_step_0`
        );

        if (Array.isArray(view.view.current_result)) {
          setCurrentResult(view.view.current_result);
        }
        if (Array.isArray(view.view.operation_history) && view.view.operation_history.every(v => v && typeof v.action === "string" && typeof v.detail === "string")) {
          setOperationHistory(view.view.operation_history);
        }
      } catch (err: any) {
        setError(err?.message || "Operation failed");
      }

      onAction?.(action, payload);
    },
    [sessionId, sessionStudentId, sessionIdFromProp, localStudentId, skillId, onAction]
  );

  const handleFilter = useCallback(() => {
    handleOperation("filter", { table: "students", condition: { dept_id: 1 } });
  }, [handleOperation]);

  const handleJoin = useCallback(() => {
    handleOperation("join", {
      left_table: "students",
      right_table: "departments",
      on_column: "dept_id",
      join_type: "inner",
    });
  }, [handleOperation]);

  const handleLeftJoin = useCallback(() => {
    handleOperation("join", {
      left_table: "students",
      right_table: "departments",
      on_column: "dept_id",
      join_type: "left",
    });
  }, [handleOperation]);

  const handleAggregate = useCallback(() => {
    handleOperation("aggregate", {
      table: "students",
      agg_column: "dept_id",
      agg_func: "count",
    });
  }, [handleOperation]);

  const reset = () => {
    setTables(SAMPLE_TABLES);
    setCurrentResult(null);
    setOperationHistory([]);
    setError(null);
    setCompleted(false);
  };

  return (
    <Card tone="sql" interactive={false} className="max-w-3xl mx-auto">
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="font-bold text-text-primary text-sm">Relational Laboratory</h3>
            <p className="text-xs text-text-muted">
              Construct JOINs, filter rows, observe result tables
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
        {/* Source tables */}
        <div className="mb-6 grid grid-cols-1 md:grid-cols-2 gap-6">
          {Object.entries(tables).map(([name, rows]) => (
            <div key={name} className="rounded-lg border border-border overflow-hidden">
              <div className="px-3 py-2 border-b border-b border-slate-200 bg-surface-elevated font-mono text-xs text-text-primary">
                {name} ({rows.length} rows)
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-xs">
                  <thead>
                    <tr>
                      {Object.keys(rows[0] || {}).map((col) => (
                        <th key={col} className="px-2 py-2 border-b border-slate-200 text-left text-slate-500">
                          {col}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {rows.map((row, ri) => (
                      <tr key={ri} className="border-b border-slate-50/50">
                        {Object.values(row).map((val, ci) => (
                          <td key={ci} className="px-2 py-1 text-text-primary">
                            {val == null ? "NULL" : String(val)}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          ))}
        </div>

        {/* Operations */}
        <div className="mb-6">
          <p className="text-xs font-bold text-text-muted mb-3 uppercase tracking-wider">
            Operations
          </p>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
            <Button variant="outline" size="sm" onClick={handleFilter}>
              Filter (dept=1)
            </Button>
            <Button variant="primary" size="sm" onClick={handleJoin}>
              INNER JOIN
            </Button>
            <Button variant="outline" size="sm" onClick={handleLeftJoin}>
              LEFT JOIN
            </Button>
            <Button variant="outline" size="sm" onClick={handleAggregate}>
              COUNT GROUP BY
            </Button>
          </div>
        </div>

        {/* Result */}
        <div className="mb-6">
          <p className="text-xs font-bold text-text-muted mb-2 uppercase tracking-wider">
            Result
          </p>
          {currentResult ? (
            <div className="rounded-lg border border-border overflow-hidden">
              <div className="px-3 py-2 border-b border-border bg-surface-elevated font-mono text-xs text-text-primary">
                Result ({currentResult.length} rows)
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-xs">
                  <thead>
                    <tr>
                      {Object.keys(currentResult[0] || {}).map((col) => (
                        <th key={col} className="px-2 py-2 border-b border-slate-200 text-left text-slate-500">
                          {col}
                        </th>
                      ))}
                    </tr>
                    </thead>
                    <tbody>
                      {currentResult.map((row, ri) => (
                        <tr key={ri} className="border-b border-slate-50/50">
                          {Object.values(row).map((val, ci) => (
                            <td key={ci} className="px-2 py-1 text-text-primary">
                              {val === null ? <span className="text-text-muted">NULL</span> : String(val)}
                            </td>
                          ))}
                        </tr>
                      ))}
                      {currentResult.length === 0 && (
                        <tr>
                          <td colSpan={Object.keys(currentResult[0] || {}).length} className="px-2 py-2 text-center text-text-muted">
                            (empty result)
                          </td>
                        </tr>
                      )}
                    </tbody>
                  </table>
                </div>
              </div>
          ) : (
            <div className="rounded-lg border border-border p-4 bg-white text-center">
              <span className="text-xs text-text-muted">No result yet — run an operation above</span>
            </div>
          )}
        </div>

        {/* Error */}
        {error && (
          <div className="mb-4 rounded-lg border border-rose-400/30 p-3 bg-rose-500/5">
            <span className="text-xs text-rose-600">{error}</span>
          </div>
        )}

        {/* Operation history */}
        {operationHistory.length > 0 && (
          <div className="mb-6">
            <p className="text-xs font-bold text-text-muted mb-2 uppercase tracking-wider">
              Operation History
            </p>
            <div className="rounded-lg border border-border p-3 bg-white font-mono text-xs">
              {operationHistory.map((h, i) => (
                <div key={i} className="flex justify-between text-text-secondary">
                  <span>{h.action}</span>
                  <span>{h.detail}</span>
                </div>
              ))}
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
