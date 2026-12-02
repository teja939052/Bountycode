import { useState, useCallback } from "react";
import { useParams, useNavigate } from "react-router-dom";
import {
  Database, Play, Square, RefreshCw, Code2, Copy, CheckCircle, XCircle
} from "lucide-react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";
import api from "@/services/api";

interface SQLWorkspaceProps {
  lessonId?: string;
  schema?: string;
  starterQuery?: string;
}

export default function SQLWorkspace({
  lessonId,
  schema,
  starterQuery = "SELECT * FROM ",
}: SQLWorkspaceProps) {
  const [query, setQuery] = useState(starterQuery);
  const [results, setResults] = useState<any[]>([]);
  const [columns, setColumns] = useState<string[]>([]);
  const [isRunning, setIsRunning] = useState(false);
  const [result, setResult] = useState<{ ok: boolean; text: string; error?: string } | null>(null);
  const navigate = useNavigate();

  const handleRun = useCallback(async () => {
    setIsRunning(true);
    setResult(null);
    try {
      const response = await api.lessonRuntime.executeSQL?.({
        query,
        schema,
      }) || await api.compiler.execute({
        language: "sql",
        code: query,
      });
      setResults(response.results || response.data || []);
      setColumns(response.columns || Object.keys(response.results?.[0] || {}));
      setResult({ ok: true, text: "Query executed successfully" });
    } catch (err: any) {
      setResult({ ok: false, text: "", error: err?.message || "Query failed" });
    } finally {
      setIsRunning(false);
    }
  }, [query, schema]);

  const handleReset = useCallback(() => {
    setQuery(starterQuery);
    setResults([]);
    setColumns([]);
    setResult(null);
  }, [starterQuery]);

  return (
    <Card tone="sql" interactive={false} className="max-w-5xl mx-auto">
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Database size={14} className="text-text-primary" />
            <span className="font-mono text-xs text-text-secondary">SQL</span>
          </div>
          <div className="flex items-center gap-2">
            <span className={`w-2 h-2 rounded-full ${isRunning ? "bg-emerald-500 animate-pulse" : "bg-text-muted"}`} />
            <span className="text-[10px] text-text-muted">{isRunning ? "Executing..." : "Idle"}</span>
          </div>
        </div>
      </div>

      <div className="p-0 flex flex-col h-[650px]">
        {/* Query Editor */}
        <div className="flex-1 border-b border-border/50 flex flex-col">
          <div className="px-4 py-2 bg-black/20 border-b border-border/50 flex items-center justify-between">
            <span className="text-[10px] font-mono text-text-muted">query.sql</span>
            <div className="flex items-center gap-2">
              <Button variant="ghost" size="xs" onClick={handleRun} disabled={isRunning}>
                {isRunning ? <Square size={12} /> : <Play size={12} />} Execute
              </Button>
              <Button variant="ghost" size="xs" onClick={handleReset}>
                <RefreshCw size={12} /> Reset
              </Button>
            </div>
          </div>
          <textarea
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            className="w-full h-full font-mono text-sm text-text-primary bg-black p-4 focus:outline-none resize-none"
            placeholder="Write your SQL query here..."
          />
        </div>

        {/* Results Table */}
        <div className="h-1/2 border-t border-border/50 bg-black/20 flex flex-col">
          <div className="px-4 py-2 border-b border-border/50 flex items-center justify-between">
            <span className="text-[10px] font-mono text-text-muted">Results ({results.length} rows)</span>
            {result && (
              <span className={`text-[10px] font-bold ${result.ok ? "text-emerald-600" : "text-rose-600"}`}>
                {result.ok ? "✓ Success" : "✗ Error"}
              </span>
            )}
          </div>
          <div className="flex-1 overflow-auto p-4">
            {result?.error ? (
              <div className="p-4 text-rose-500 text-xs font-mono">{result.error}</div>
            ) : results.length > 0 ? (
              <div className="overflow-x-auto">
                <table className="w-full text-left border-collapse text-xs">
                  <thead>
                    <tr className="border-b border-border/30">
                      {columns.map((col) => (
                        <th key={col} className="px-3 py-2 text-text-muted font-mono uppercase tracking-wider">{col}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {results.map((row, rowIdx) => (
                        <tr key={rowIdx} className={`${rowIdx % 2 === 0 ? "bg-white/5" : ""} border-b border-border/10`}>
                        {columns.map((col) => (
                          <td key={col} className="px-3 py-2 text-text-secondary font-mono">
                            {row[col] !== undefined ? row[col] : "NULL"}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <div className="flex flex-col items-center justify-center h-full text-[10px] text-text-muted">
                <Code2 size={24} className="mb-2 opacity-20" />
                <span>No results yet</span>
              </div>
            )}
          </div>
        </div>
      </div>

      {lessonId && (
        <div className="p-4 border-t border-border/50 bg-surface-elevated/50">
          <div className="flex items-center justify-between">
            <Button
              variant="outline"
              size="sm"
              onClick={() => navigate(`/learn/lesson/${lessonId}`)}
            >
              <Code2 size={14} className="mr-2" /> Back to Lesson
            </Button>
            <Button
              variant="primary"
              size="sm"
              onClick={() => {
                if (result?.ok) {
                  navigate(`/learn/lesson/${lessonId}?step=complete`);
                }
              }}
              disabled={!result?.ok}
            >
              <CheckCircle size={14} className="mr-2" /> Mark Step Complete
            </Button>
          </div>
        </div>
      )}
    </Card>
  );
}
