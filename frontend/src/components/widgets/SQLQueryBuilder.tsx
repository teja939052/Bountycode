import { useState, useCallback } from "react";
import { Database, Play, RefreshCw, CheckCircle, XCircle } from "lucide-react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";

interface SQLQueryBuilderProps {
  skillId?: string;
  schema: Array<{ table: string; columns: Array<{ name: string; type: string }> }>;
  prompt: string;
  expectedQuery?: string;
  onComplete?: (correct: boolean) => void;
}

export default function SQLQueryBuilder({
  skillId = "sql.query_builder",
  schema = [],
  prompt,
  expectedQuery,
  onComplete,
}: SQLQueryBuilderProps) {
  const [query, setQuery] = useState("SELECT ");
  const [submitted, setSubmitted] = useState(false);
  const [correct, setCorrect] = useState<boolean | null>(null);
  const [feedback, setFeedback] = useState("");

  const handleSubmit = useCallback(() => {
    const isCorrect = expectedQuery
      ? query.trim().toLowerCase() === expectedQuery.trim().toLowerCase()
      : query.trim().length > 0;
    setCorrect(isCorrect);
    setSubmitted(true);
    setFeedback(
      isCorrect
        ? "Correct query! Results retrieved successfully."
        : "Query submitted. Review syntax and schema references."
    );
    onComplete?.(isCorrect);
  }, [query, expectedQuery, onComplete]);

  const handleReset = useCallback(() => {
    setQuery("SELECT ");
    setSubmitted(false);
    setCorrect(null);
    setFeedback("");
  }, []);

  return (
    <Card tone="sql" interactive={false} className="max-w-3xl mx-auto">
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <h3 className="font-bold text-text-primary text-sm">SQL Query Builder</h3>
      </div>

      <div className="p-6">
        <div className="mb-4">
          <p className="text-sm text-text-secondary mb-2">{prompt}</p>
        </div>

        {/* Schema reference */}
        <div className="mb-4 p-3 rounded bg-blue-500/5 border border-blue-500/20">
          <h4 className="font-bold text-xs text-blue-600 mb-2">Schema</h4>
          <div className="flex gap-4 overflow-x-auto pb-2">
            {schema.map((t) => (
              <div key={t.table} className="min-w-[150px]">
                <span className="font-mono text-xs text-text-primary">{t.table}</span>
                <ul className="text-[10px] text-text-muted list-disc list-inside mt-1">
                  {t.columns.map((c) => (
                    <li key={c.name}>{c.name} ({c.type})</li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </div>

        {/* Query editor */}
        <div className="mb-4">
          <textarea
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            rows={4}
            className="w-full font-mono text-xs bg-black/50 border border-border rounded-lg p-3 text-text-primary focus:outline-none focus:border-primary"
            placeholder="Write your SQL query here..."
          />
        </div>

        <div className="flex items-center gap-3 mb-4">
          <Button variant="primary" size="sm" onClick={handleSubmit} disabled={submitted}>
            <Play size={14} /> Execute
          </Button>
          <Button variant="ghost" size="sm" onClick={handleReset}>
            <RefreshCw size={14} /> Reset
          </Button>
        </div>

        {submitted && (
          <div className={correct ? "bg-emerald-500/10 border border-emerald-500/20" : "bg-rose-500/10 border border-rose-400/20"}>
            <div className="p-3 rounded-lg">
              <span className={`flex items-center gap-2 text-xs font-bold ${correct ? "text-emerald-600" : "text-rose-600"}`}>
                {correct ? <CheckCircle size={14} /> : <XCircle size={14} />} {feedback}
              </span>
            </div>
          </div>
        )}
      </div>
    </Card>
  );
}
