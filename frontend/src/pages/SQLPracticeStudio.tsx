import { useCallback, useEffect, useMemo, useState } from "react";
import { motion } from "framer-motion";
import {
  Database, Play, Copy, RotateCcw, Filter, Search, FileText,
  Terminal, Clock, Bot, Sparkles, CheckCircle2, XCircle, ArrowRight
} from "lucide-react";
import api from "@/services/api";
import { Mentor } from "@/design-system/Mentor";
import { Button } from "@/design-system/Button";
import { Card } from "@/design-system/Card";
import useReducedMotion from "@/hooks/useReducedMotion";

const DEFAULT_SCHEMA = {
  tables: [
    {
      name: "employees",
      columns: [
        { name: "employee_id", type: "INT", nullable: false, key: "PRI" },
        { name: "first_name", type: "VARCHAR(50)", nullable: false },
        { name: "last_name", type: "VARCHAR(50)", nullable: false },
        { name: "email", type: "VARCHAR(100)", nullable: true },
        { name: "department_id", type: "INT", nullable: true },
        { name: "salary", type: "DECIMAL(10,2)", nullable: true },
        { name: "hire_date", type: "DATE", nullable: true },
      ],
      sample_rows: 5,
    },
    {
      name: "departments",
      columns: [
        { name: "department_id", type: "INT", nullable: false, key: "PRI" },
        { name: "department_name", type: "VARCHAR(50)", nullable: false },
        { name: "location", type: "VARCHAR(100)", nullable: true },
      ],
      sample_rows: 3,
    },
    {
      name: "projects",
      columns: [
        { name: "project_id", type: "INT", nullable: false, key: "PRI" },
        { name: "project_name", type: "VARCHAR(100)", nullable: false },
        { name: "department_id", type: "INT", nullable: true },
        { name: "budget", type: "DECIMAL(12,2)", nullable: true },
        { name: "start_date", type: "DATE", nullable: true },
      ],
      sample_rows: 4,
    },
  ],
};

const DEFAULT_QUERY = `-- Find all employees with their department names
SELECT e.first_name, e.last_name, d.department_name, e.salary
FROM employees e
JOIN departments d ON e.department_id = d.department_id
WHERE e.salary > 50000
ORDER BY e.salary DESC;`;

export default function SQLPracticeStudio() {
  const reduced = useReducedMotion();
  const [schema, setSchema] = useState(DEFAULT_SCHEMA);
  const [query, setQuery] = useState(DEFAULT_QUERY);
  const [running, setRunning] = useState(false);
  const [result, setResult] = useState<any>(null);
  const [error, setError] = useState<string>("");
  const [mode, setMode] = useState<"editor" | "result" | "schema">("editor");
  const [captainMessage, setCaptainMessage] = useState<string>("");
  const [captainLoading, setCaptainLoading] = useState(false);
  const [captainMood, setCaptainMood] = useState<"welcome" | "briefing" | "proud" | "encouraging" | "serious" | "celebrating">("encouraging");
  const [captainHintsUsed, setCaptainHintsUsed] = useState(0);
  const [captainTimeStarted, setCaptainTimeStarted] = useState<number | null>(null);

  const tables = useMemo(() => schema.tables, [schema]);

  const runQuery = useCallback(async () => {
    if (!captainTimeStarted) setCaptainTimeStarted(Date.now());
    setRunning(true);
    setError("");
    setResult(null);
    setMode("result");
    try {
      const data = await api.executeCompilerCode({
        code: query,
        language: "sql",
        stdin: "",
        timeout: 15,
      });
      setResult({ kind: "run", ...data });
    } catch (err: any) {
      setError(err?.message || "Failed to execute SQL query");
    } finally {
      setRunning(false);
    }
  }, [query, captainTimeStarted]);

  const askCaptainByte = useCallback(async () => {
    setCaptainLoading(true);
    setCaptainMood("encouraging");
    setCaptainHintsUsed((prev) => prev + 1);
    try {
      const timeSpent = captainTimeStarted ? Math.floor((Date.now() - captainTimeStarted) / 1000) : 0;
      const data = await api.captainByte.respond({
        activity_type: "practice",
        skill_id: "sql.query",
        language: "sql",
        code: query,
        output: result?.stdout || result?.output || undefined,
        error_message: error || undefined,
        test_results: result?.results || undefined,
        hints_used: captainHintsUsed + 1,
        attempt_number: 1,
        time_spent_seconds: timeSpent,
        question_id: "sql-practice",
        metadata: {
          topic: "SQL",
          verdict: error ? "Error" : result?.all_passed ? "Accepted" : "Draft",
        },
      });
      setCaptainMessage(data.message || "Captain Byte is thinking...");
    } catch (err: any) {
      setCaptainMessage("Captain Byte is taking a break. Try writing a query first, then ask for help.");
    } finally {
      setCaptainLoading(false);
    }
  }, [query, result, error, captainHintsUsed, captainTimeStarted]);

  const handleCopy = async () => {
    await navigator.clipboard?.writeText(query);
  };

  const handleReset = () => {
    setQuery(DEFAULT_QUERY);
    setResult(null);
    setError("");
    setMode("editor");
  };

  const verdict = result
    ? result.all_passed || result.solved
      ? { label: "Query OK", tone: "text-emerald-600" as const }
      : { label: "Query Error", tone: "text-brand-coral" as const }
    : { label: "Ready", tone: "text-brand-muted" as const };

  return (
    <motion.section
      initial={reduced ? {} : { opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      className={`min-h-[calc(100vh-64px)] bg-[radial-gradient(circle_at_top,rgba(79,143,87,0.06),transparent_34%),linear-gradient(180deg,#FAFAF6_0%,#F4EFE4_100%)] flex h-full min-h-0 flex-col overflow-hidden`}
    >
      <div className="mx-auto flex min-h-0 max-w-[1600px] flex-col px-3 py-3 md:px-4 md:py-4">
        <div className="sticky top-0 z-20 mb-3 rounded-2xl border border-brand-primary/10 bg-white border-border/90 px-3 py-2 shadow-soft backdrop-blur md:px-4">
          <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
            <div className="flex min-w-0 items-center gap-3">
              <button
                onClick={() => {}}
                className="rounded-full border border-brand-primary/10 bg-brand-bg px-3 py-1.5 text-xs font-semibold text-brand-muted transition-colors hover:text-text-primary"
              >
                Back
              </button>
              <div className="min-w-0">
                <div className="text-[10px] font-mono uppercase tracking-[0.24em] text-brand-muted">SQL Practice Studio</div>
                <h1 className="truncate text-sm font-semibold text-text-primary md:text-base">
                  Write and execute SQL queries
                </h1>
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              {!running ? (
                <div className="relative">
                  <button
                    onClick={() => {}}
                    className="inline-flex items-center gap-2 rounded-full border border-brand-primary/10 bg-brand-bg px-3 py-2 text-xs font-semibold text-brand-muted transition-colors hover:text-text-primary"
                  >
                    <Clock size={14} />
                    Start timer
                    <ArrowRight size={12} />
                  </button>
                </div>
              ) : (
                <div className="flex items-center gap-2 rounded-full border border-brand-primary/10 bg-brand-bg px-3 py-1.5 text-xs font-semibold">
                  <Clock size={14} className="text-brand-secondary" />
                </div>
              )}
            </div>
          </div>
        </div>

        <div className="grid min-h-0 flex-1 gap-3 lg:grid-cols-[1fr_1fr]">
          <div className="flex flex-col gap-3 min-h-0">
            <motion.div
              initial={reduced ? {} : { opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              className="min-h-0 overflow-hidden rounded-3xl border border-brand-primary/10 bg-white shadow-soft-lg"
            >
              <div className="border-b border-brand-primary/10 bg-gradient-to-r from-white to-brand-gold-pale px-4 py-3">
                <div className="flex items-center gap-2 text-[10px] font-mono uppercase tracking-[0.24em] text-brand-muted">
                  <Database size={11} />
                  Schema Explorer
                </div>
              </div>
              <div className="p-4 space-y-3">
                {tables.map((table) => (
                  <div key={table.name} className="rounded-2xl border border-brand-primary/10 bg-brand-bg p-4">
                    <div className="flex justify-between items-start mb-2">
                      <div className="font-semibold text-text-primary">{table.name}</div>
                      <span className="text-[10px] font-mono text-brand-muted">{table.sample_rows} rows</span>
                    </div>
                    <div className="overflow-x-auto">
                      <table className="w-full text-xs">
                        <thead>
                          <tr className="text-brand-muted">
                            {table.columns.map((col) => (
                              <th key={col.name} className="px-2 py-1 text-left font-medium text-text-primary">
                                {col.name}
                              </th>
                            ))}
                            <th key="type" className="px-2 py-1 text-left font-medium text-text-primary">
                              Type
                            </th>
                            <th key="key" className="px-2 py-1 text-left font-medium text-text-primary">
                              Key
                            </th>
                          </tr>
                        </thead>
                        <tbody>
                          {table.columns.map((col) => (
                            <tr key={col.name} className="border-t border-brand-primary/5">
                              <td className="px-2 py-1 font-mono text-text">{col.name}</td>
                              <td className="px-2 py-1 font-mono text-brand-muted">{col.type}</td>
                              <td className="px-2 py-1 font-mono text-brand-muted">{col.key || "-"}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                ))}
              </div>
            </motion.div>

            <motion.div
              initial={reduced ? {} : { opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              className="min-h-[320px] flex-1 overflow-hidden rounded-3xl border border-brand-primary/10 bg-white shadow-soft-lg"
            >
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-brand-primary/10 bg-gradient-to-r from-white to-brand-gold-pale px-4 py-3">
                <div className="min-w-0">
                  <div className="text-[10px] font-mono uppercase tracking-[0.24em] text-brand-muted">Query</div>
                  <div className="text-sm font-semibold text-text-primary">SQL Editor</div>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  <button
                    onClick={runQuery}
                    disabled={running}
                    className="inline-flex items-center gap-1.5 rounded-xl bg-brand-secondary px-3 py-2 text-xs font-semibold text-text-primary transition-colors hover:bg-nature-moss disabled:opacity-50"
                  >
                    <Play size={12} />
                    Run
                  </button>
                  <button
                    onClick={handleCopy}
                    className="inline-flex items-center gap-1.5 rounded-xl border border-brand-primary/15 bg-white px-3 py-2 text-xs font-semibold text-brand-muted transition-colors hover:text-text-primary"
                  >
                    <Copy size={12} />
                    Copy
                  </button>
                  <button
                    onClick={handleReset}
                    className="inline-flex items-center gap-1.5 rounded-xl border border-brand-primary/15 bg-white px-3 py-2 text-xs font-semibold text-brand-muted transition-colors hover:text-text-primary"
                  >
                    <RotateCcw size={12} />
                    Reset
                  </button>
                  <button
                    onClick={askCaptainByte}
                    disabled={captainLoading}
                    className="inline-flex items-center gap-1.5 rounded-xl border border-brand-primary/15 bg-white px-3 py-2 text-xs font-semibold text-brand-muted transition-colors hover:text-text-primary disabled:opacity-50"
                  >
                    <Bot size={12} />
                    Captain Byte
                  </button>
                </div>
              </div>
              <textarea
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                className="w-full h-full p-4 font-mono text-sm text-text-primary focus:outline-none resize-none"
                rows={20}
                spellCheck={false}
              />
            </motion.div>
          </div>

          <div className="flex flex-col gap-3 min-h-0">
            <motion.div
              initial={reduced ? {} : { opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              className="min-h-0 overflow-hidden rounded-3xl border border-brand-primary/10 bg-white shadow-soft-lg"
            >
              <div className="border-b border-brand-primary/10 bg-gradient-to-r from-white to-brand-gold-pale px-4 py-3">
                <div className="flex items-center gap-2 text-[10px] font-mono uppercase tracking-[0.24em] text-brand-muted">
                  <Terminal size={11} />
                  Results
                </div>
                <div className={`mt-1 text-sm font-semibold ${verdict.tone}`}>{verdict.label}</div>
              </div>
              <div className="min-h-[320px] flex-1 overflow-y-auto bg-white px-4 py-4">
                {running && (
                  <div className="rounded-2xl border border-brand-primary/10 bg-brand-bg p-4 text-sm text-brand-muted">
                    Executing query...
                  </div>
                )}
                {error && (
                  <div className="rounded-2xl border border-brand-coral/20 bg-brand-coral-pale p-4 text-sm text-brand-coral">
                    {error}
                  </div>
                )}
                {result && !error && (
                  <div className="space-y-3">
                    <div className={`rounded-2xl border p-4 ${result.all_passed || result.solved ? "border-emerald-200 bg-emerald-50" : "border-brand-gold/20 bg-brand-gold-pale"}`}>
                      <div className={`text-sm font-semibold ${result.all_passed || result.solved ? "text-emerald-700" : "text-brand-coral"}`}>
                        {result.summary || verdict.label}
                      </div>
                      <div className="mt-2 flex flex-wrap gap-3 text-xs text-brand-muted">
                        {typeof result.score === "number" && <span>Score: {result.score}%</span>}
                        {typeof result.execution_time === "number" && <span>Time: {result.execution_time.toFixed(3)}s</span>}
                        {result.rows_affected !== undefined && <span>Rows: {result.rows_affected}</span>}
                      </div>
                    </div>
                    {result.results?.length > 0 && (
                      <div className="space-y-2">
                        {result.results.map((row: any, index: number) => (
                          <div key={index} className={`flex items-center gap-3 rounded-2xl border px-4 py-3 ${row.passed ? "border-emerald-200 bg-emerald-50" : "border-brand-coral/20 bg-brand-coral-pale"}`}>
                            {row.passed ? <CheckCircle2 size={16} className="text-emerald-600" /> : <XCircle size={16} className="text-brand-coral" />}
                            <div className="min-w-0 flex-1">
                              <div className="text-sm font-medium text-text-primary">Result {index + 1}</div>
                              {!row.passed && row.actual && <div className="mt-1 text-xs text-brand-muted">Actual: {row.actual}</div>}
                            </div>
                            {typeof row.execution_time === "number" && <div className="text-xs font-mono text-brand-muted">{row.execution_time.toFixed(3)}s</div>}
                          </div>
                        ))}
                      </div>
                    )}
                    {result.stdout && (
                      <div className="rounded-2xl border border-brand-primary/10 bg-brand-bg p-4">
                        <div className="text-[10px] font-mono uppercase tracking-[0.24em] text-brand-muted mb-2">Output</div>
                        <pre className="whitespace-pre-wrap rounded-xl bg-white p-3 font-mono text-xs text-text-primary">{result.stdout}</pre>
                      </div>
                    )}
                  </div>
                )}
                {!result && !running && !error && (
                  <div className="rounded-2xl border border-dashed border-brand-primary/20 bg-brand-bg p-8 text-sm text-brand-muted text-center">
                    Run your SQL query to see results here.
                  </div>
                )}
              </div>
            </motion.div>

            {captainMessage && (
              <Mentor
                mood={captainMood}
                message={captainMessage}
                size="full"
                className="rounded-2xl border border-brand-primary/10 bg-brand-bg p-4"
              />
            )}
            {captainLoading && (
              <div className="rounded-2xl border border-brand-primary/10 bg-brand-bg p-4 flex items-center gap-2">
                <div className="h-4 w-4 animate-spin rounded-full border-2 border-brand-primary/20 border-t-brand-primary" />
                <span className="text-xs text-brand-muted">Captain Byte thinking...</span>
              </div>
            )}
          </div>
        </div>
      </div>
    </motion.section>
  );
}
