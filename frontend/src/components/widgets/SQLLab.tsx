import { useState, useCallback, useMemo } from "react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";
import {
  MemoryCell,
  OperationCounter,
} from "@/components/visual-primitives";

export interface SQLLabProps {
  skillId?: string;
  sessionId?: string | null;
  sessionStudentId?: string | null;
  parameters?: Record<string, unknown>;
  onAction?: (action: string, payload: Record<string, unknown>) => void;
  className?: string;
}

const SQLLab = ({
  skillId,
  sessionId,
  sessionStudentId,
  parameters,
  onAction,
  className,
}: SQLLabProps) => {
  const operation = (parameters?.operation as string) || "select"; // select, filter, join, aggregate, group_by, having, subquery
  const initialTables = (parameters?.tables as Record<string, Array<Record<string, any>>>) || {
    employees: [
      { id: 1, name: "Arun", dept_id: 10, salary: 50000 },
      { id: 2, name: "Priya", dept_id: 20, salary: 60000 },
      { id: 3, name: "Ravi", dept_id: 10, salary: 55000 },
      { id: 4, name: "Sita", dept_id: 30, salary: 70000 },
    ],
    departments: [
      { id: 10, name: "Engineering", location: "Bangalore" },
      { id: 20, name: "Finance", location: "Mumbai" },
      { id: 30, name: "Marketing", location: "Delhi" },
    ],
    projects: [
      { id: 1, name: "Project Alpha", dept_id: 10, budget: 100000 },
      { id: 2, name: "Project Beta", dept_id: 20, budget: 200000 },
      { id: 3, name: "Project Gamma", dept_id: 10, budget: 150000 },
    ],
  };

  const [tables, setTables] = useState<Record<string, Array<Record<string, any>>>>(() => {
    const result: Record<string, Array<Record<string, any>>> = {};
    for (const [name, rows] of Object.entries(initialTables)) {
      result[name] = rows.map(r => ({ ...r }));
    }
    return result;
  });
  const [currentResult, setCurrentResult] = useState<Array<Record<string, any>>>([]);
  const [stepIndex, setStepIndex] = useState(0);
  const [frames, setFrames] = useState<Array<{
    tables: Record<string, Array<Record<string, any>>>;
    result: Array<Record<string, any>>;
    action: string;
    description: string;
    query?: string;
  }>>([]);
  const [query, setQuery] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [completed, setCompleted] = useState(false);

  const isScored = parameters?.scored === true;
  const sessionError = isScored && (!sessionId || !sessionStudentId)
    ? "This scored activity requires an authorized server session. Please refresh the lesson."
    : null;

  const buildFrames = useCallback((op: string) => {
    const newFrames: Array<{
      tables: Record<string, Array<Record<string, any>>>;
      result: Array<Record<string, any>>;
      action: string;
      description: string;
      query?: string;
    }> = [];

    const cloneTables = () => {
      const result: Record<string, Array<Record<string, any>>> = {};
      for (const [name, rows] of Object.entries(tables)) {
        result[name] = rows.map(r => ({ ...r }));
      }
      return result;
    };

    if (op === "select") {
      const tableName = "employees";
      const columns = ["id", "name", "salary"];
      const result = tables[tableName].map(row => {
        const selected: Record<string, any> = {};
        for (const col of columns) selected[col] = row[col];
        return selected;
      });
      newFrames.push({
        tables: cloneTables(),
        result,
        action: "select",
        description: `SELECT ${columns.join(", ")} FROM ${tableName}`,
        query: `SELECT ${columns.join(", ")} FROM ${tableName};`,
      });
    }

    if (op === "filter") {
      const tableName = "employees";
      const condition = { dept_id: 10 };
      const result = tables[tableName]
        .filter(row => row.dept_id === condition.dept_id)
        .map(row => ({ ...row }));
      newFrames.push({
        tables: cloneTables(),
        result,
        action: "filter",
        description: `SELECT * FROM ${tableName} WHERE dept_id = 10`,
        query: `SELECT * FROM ${tableName} WHERE dept_id = 10;`,
      });
    }

    if (op === "join") {
      const leftTable = "employees";
      const rightTable = "departments";
      const onColumn = "dept_id";
      const joinType = "inner";

      const result: Array<Record<string, any>> = [];
      for (const leftRow of tables[leftTable]) {
        for (const rightRow of tables[rightTable]) {
          if (leftRow[onColumn] === rightRow.id) {
            const merged: Record<string, any> = { ...leftRow };
            for (const [key, value] of Object.entries(rightRow)) {
              if (key !== onColumn) merged[`${rightTable}_${key}`] = value;
            }
            merged[onColumn] = leftRow[onColumn];
            result.push(merged);
          }
        }
      }

      newFrames.push({
        tables: cloneTables(),
        result,
        action: "join",
        description: `${joinType.toUpperCase()} JOIN ${leftTable} with ${rightTable} ON ${onColumn}`,
        query: `SELECT * FROM ${leftTable} ${joinType.toUpperCase()} JOIN ${rightTable} ON ${leftTable}.${onColumn} = ${rightTable}.id;`,
      });
    }

    if (op === "aggregate") {
      const tableName = "employees";
      const groupBy = "dept_id";
      const aggColumn = "salary";
      const aggFunc = "avg";

      const groups: Record<string, Array<Record<string, any>>> = {};
      for (const row of tables[tableName]) {
        const key = String(row[groupBy]);
        if (!groups[key]) groups[key] = [];
        groups[key].push(row);
      }

      const result: Array<Record<string, any>> = [];
      for (const [key, groupRows] of Object.entries(groups)) {
        let value: any;
        if (aggFunc === "count") value = groupRows.length;
        else if (aggFunc === "sum") value = groupRows.reduce((sum, r) => sum + (r[aggColumn] || 0), 0);
        else if (aggFunc === "avg") value = groupRows.reduce((sum, r) => sum + (r[aggColumn] || 0), 0) / groupRows.length;
        else if (aggFunc === "min") value = Math.min(...groupRows.map(r => r[aggColumn] || 0));
        else if (aggFunc === "max") value = Math.max(...groupRows.map(r => r[aggColumn] || 0));
        result.push({ [groupBy]: key, [`${aggFunc}_${aggColumn}`]: value });
      }

      newFrames.push({
        tables: cloneTables(),
        result,
        action: "aggregate",
        description: `SELECT ${groupBy}, ${aggFunc.toUpperCase()}(${aggColumn}) FROM ${tableName} GROUP BY ${groupBy}`,
        query: `SELECT ${groupBy}, ${aggFunc.toUpperCase()}(${aggColumn}) FROM ${tableName} GROUP BY ${groupBy};`,
      });
    }

    if (op === "subquery") {
      // Find employees earning more than average salary
      const avgSalary = tables.employees.reduce((sum, r) => sum + r.salary, 0) / tables.employees.length;
      const result = tables.employees
        .filter(row => row.salary > avgSalary)
        .map(row => ({ ...row }));
      newFrames.push({
        tables: cloneTables(),
        result,
        action: "subquery",
        description: `SELECT * FROM employees WHERE salary > (SELECT AVG(salary) FROM employees)`,
        query: `SELECT * FROM employees WHERE salary > (SELECT AVG(salary) FROM employees);`,
      });
    }

    if (op === "left_join") {
      const leftTable = "employees";
      const rightTable = "departments";
      const onColumn = "dept_id";

      const result: Array<Record<string, any>> = [];
      for (const leftRow of tables[leftTable]) {
        let matched = false;
        for (const rightRow of tables[rightTable]) {
          if (leftRow[onColumn] === rightRow.id) {
            const merged: Record<string, any> = { ...leftRow };
            for (const [key, value] of Object.entries(rightRow)) {
              if (key !== onColumn) merged[`${rightTable}_${key}`] = value;
            }
            merged[onColumn] = leftRow[onColumn];
            result.push(merged);
            matched = true;
          }
        }
        if (!matched) {
          const merged: Record<string, any> = { ...leftRow };
          for (const key of Object.keys(tables[rightTable][0])) {
            if (key !== onColumn) merged[`${rightTable}_${key}`] = null;
          }
          merged[onColumn] = leftRow[onColumn];
          result.push(merged);
        }
      }

      newFrames.push({
        tables: cloneTables(),
        result,
        action: "left_join",
        description: `LEFT JOIN ${leftTable} with ${rightTable} — all employees retained`,
        query: `SELECT * FROM ${leftTable} LEFT JOIN ${rightTable} ON ${leftTable}.${onColumn} = ${rightTable}.id;`,
      });
    }

    setFrames(newFrames);
    setStepIndex(0);
    setCompleted(false);
    setCurrentResult(newFrames[0]?.result || []);
  }, [tables]);

  const stepForward = useCallback(() => {
    if (stepIndex >= frames.length - 1) return;
    const nextFrame = frames[stepIndex + 1];
    setStepIndex(i => i + 1);
    setCurrentResult(nextFrame.result);
    onAction?.("step_forward", { step: stepIndex + 1, action: nextFrame.action });
  }, [stepIndex, frames, onAction]);

  const stepBackward = useCallback(() => {
    if (stepIndex <= 0) return;
    const prevFrame = frames[stepIndex - 1];
    setStepIndex(i => i - 1);
    setCurrentResult(prevFrame.result);
    onAction?.("step_backward", { step: stepIndex - 1, action: prevFrame.action });
  }, [stepIndex, frames, onAction]);

  const reset = useCallback(() => {
    setCurrentResult([]);
    setFrames([]);
    setStepIndex(0);
    setError(null);
    setCompleted(false);
    onAction?.("reset", {});
  }, [onAction]);

  const runOperation = useCallback((op: string) => {
    setError(null);
    buildFrames(op);
  }, [buildFrames]);

  const allColumns = useMemo(() => {
    if (currentResult.length === 0) return [];
    return Object.keys(currentResult[0]);
  }, [currentResult]);

  return (
    <Card tone="coding" interactive className={["max-w-4xl mx-auto", className].filter(Boolean).join(" ")}>
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="font-bold text-text-primary text-sm">SQL Laboratory</h3>
            <p className="text-xs text-text-muted">
              SELECT, WHERE, JOIN, GROUP BY, HAVING, subqueries
            </p>
          </div>
          <select
            className="text-xs font-mono text-text-muted bg-white px-2 py-1 rounded border border-border"
            value={operation}
            onChange={(e) => {
              onAction?.("change_operation", { operation: e.target.value });
              runOperation(e.target.value);
            }}
            disabled={sessionError !== null}
          >
            <option value="select">SELECT columns</option>
            <option value="filter">WHERE filter</option>
            <option value="join">INNER JOIN</option>
            <option value="left_join">LEFT JOIN</option>
            <option value="aggregate">GROUP BY + aggregate</option>
            <option value="subquery">Subquery</option>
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
            {/* Tables */}
            <div>
              <h4 className="font-bold text-text-primary text-sm mb-2">Tables</h4>
              <div className="space-y-3">
                {Object.entries(tables).map(([name, rows]) => (
                  <div key={name} className="border border-border rounded-lg overflow-hidden">
                    <div className="px-3 py-1 bg-slate-50 border-b border-border font-bold text-sm">{name}</div>
                    <div className="overflow-x-auto">
                      <table className="w-full text-xs font-mono">
                        <thead>
                          <tr className="bg-white border-b border-border">
                            {rows[0] ? Object.keys(rows[0]).map(col => (
                              <th key={col} className="px-2 py-1 text-left text-text-muted">{col}</th>
                            )) : null}
                          </tr>
                        </thead>
                        <tbody>
                          {rows.slice(0, 5).map((row, idx) => (
                            <tr key={idx} className={idx % 2 === 0 ? "bg-white" : "bg-slate-50"}>
                              {Object.values(row).map((val, colIdx) => (
                                <td key={colIdx} className="px-2 py-1 border-b border-border/50">{val}</td>
                              ))}
                            </tr>
                          ))}
                          {rows.length > 5 && (
                            <tr className="bg-slate-50">
                              <td colSpan={rows[0] ? Object.keys(rows[0]).length : 1} className="px-2 py-1 text-center text-text-muted">
                                +{rows.length - 5} more rows
                              </td>
                            </tr>
                          )}
                        </tbody>
                      </table>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Result */}
            <div>
              <h4 className="font-bold text-text-primary text-sm mb-2">Query Result</h4>
              {frames.length > 0 && frames[stepIndex]?.query && (
                <div className="mb-2 p-2 rounded bg-slate-50 font-mono text-xs text-slate-700 overflow-x-auto">
                  {frames[stepIndex].query}
                </div>
              )}
              <div className="overflow-x-auto">
                {currentResult.length === 0 ? (
                  <div className="text-text-muted text-center py-8">No result — run an operation</div>
                ) : (
                  <table className="w-full text-xs font-mono border-collapse">
                    <thead>
                      <tr className="bg-primary text-white">
                        {allColumns.map(col => (
                          <th key={col} className="px-3 py-2 text-left">{col}</th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {currentResult.map((row, idx) => (
                        <tr key={idx} className={idx % 2 === 0 ? "bg-white" : "bg-slate-50"}>
                          {allColumns.map(col => (
                            <td key={col} className="px-3 py-1 border border-border/50">{row[col]}</td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                )}
              </div>
              <p className="text-xs text-text-muted mt-1">{currentResult.length} row(s) returned</p>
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
            <OperationCounter label="Tables" value={Object.keys(tables).length} tone="neutral" />
            <OperationCounter label="Total Rows" value={Object.values(tables).reduce((sum, r) => sum + r.length, 0)} tone="success" />
            <OperationCounter label="Result Rows" value={currentResult.length} tone="warn" />
            <div className="rounded-lg border border-border bg-surface p-3 text-[11px]">
              <div className="font-bold text-text-primary mb-2">Operations</div>
              <div className="space-y-1">
                <Button variant="outline" size="xs" className="w-full justify-start" onClick={() => runOperation("select")} disabled={sessionError !== null}>SELECT</Button>
                <Button variant="outline" size="xs" className="w-full justify-start" onClick={() => runOperation("filter")} disabled={sessionError !== null}>WHERE</Button>
                <Button variant="outline" size="xs" className="w-full justify-start" onClick={() => runOperation("join")} disabled={sessionError !== null}>INNER JOIN</Button>
                <Button variant="outline" size="xs" className="w-full justify-start" onClick={() => runOperation("left_join")} disabled={sessionError !== null}>LEFT JOIN</Button>
                <Button variant="outline" size="xs" className="w-full justify-start" onClick={() => runOperation("aggregate")} disabled={sessionError !== null}>GROUP BY</Button>
                <Button variant="outline" size="xs" className="w-full justify-start" onClick={() => runOperation("subquery")} disabled={sessionError !== null}>Subquery</Button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </Card>
  );
};

export default SQLLab;