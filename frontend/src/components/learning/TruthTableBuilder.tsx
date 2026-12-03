"use client";

import { useState, useCallback } from "react";
import { Card, Button } from "@/components/design-system";

interface TruthTableBuilderProps {
  task: string;
  onComplete?: (result: any) => void;
}

const TRUTH_TABLES: Record<string, {
  title: string;
  expression: string;
  rows: { a: boolean; b: boolean; result: boolean }[];
}> = {
  boolean_logic: {
    title: "AND truth table",
    expression: "A AND B",
    rows: [
      { a: true, b: true, result: true },
      { a: true, b: false, result: false },
      { a: false, b: true, result: false },
      { a: false, b: false, result: false },
    ],
  },
  truth_table: {
    title: "AND truth table (verify all rows)",
    expression: "A AND B",
    rows: [
      { a: true, b: true, result: true },
      { a: true, b: false, result: false },
      { a: false, b: true, result: false },
      { a: false, b: false, result: false },
    ],
  },
};

export const TruthTableBuilder: React.FC<TruthTableBuilderProps> = ({
  task,
  onComplete,
}) => {
  const table = TRUTH_TABLES[task] || TRUTH_TABLES.boolean_logic;
  const [answers, setAnswers] = useState<Record<number, boolean>>({});
  const [checked, setChecked] = useState<boolean | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);

  const toggle = useCallback((rowIndex: number, value: boolean) => {
    if (checked !== null) return;
    setAnswers((prev) => ({ ...prev, [rowIndex]: value }));
  }, [checked]);

  const check = useCallback(() => {
    let correct = true;
    table.rows.forEach((row, i) => {
      if (answers[i] !== row.result) correct = false;
    });
    const allAnswered = table.rows.every((_, i) => i in answers);
    setChecked(true);
    setFeedback(correct && allAnswered
      ? "Correct — every row of the truth table is right."
      : `Not quite. AND is true only when both inputs are true. Missing or wrong rows: ${table.rows.map((r, i) => `${r.a} AND ${r.b} = ${r.result}`).join(", ")}`);
    onComplete?.((correct && allAnswered) ? { task, score: 100 } : { task, score: 50 });
  }, [answers, table, checked, onComplete]);

  const reset = useCallback(() => {
    setAnswers({});
    setChecked(null);
    setFeedback(null);
  }, []);

  return (
    <Card variant="outlined" padding="lg" className="w-full max-w-md">
      <div className="mb-4">
        <h3 className="text-sm font-bold text-text-primary mb-1">
          Truth Table Builder — {table.title}
        </h3>
        <p className="text-xs text-text-secondary">
          Expression: <code className="font-mono">{table.expression}</code>. Fill in every result cell.
        </p>
      </div>

      <div className="overflow-x-auto mb-4">
        <table className="w-full text-left border-collapse border border-white/10">
          <thead>
            <tr className="border-b border-white/10">
              <th className="px-3 py-2 text-xs text-text-secondary">A</th>
              <th className="px-3 py-2 text-xs text-text-secondary">B</th>
              <th className="px-3 py-2 text-xs text-text-secondary font-semibold">Result</th>
            </tr>
          </thead>
          <tbody>
            {table.rows.map((row, i) => (
              <tr key={i} className="border-b border-white/5">
                <td className="px-3 py-2 text-xs font-mono text-text-secondary">{String(row.a)}</td>
                <td className="px-3 py-2 text-xs font-mono text-text-secondary">{String(row.b)}</td>
                <td className="px-3 py-2">
                  <div className="flex gap-2">
                    <button
                      type="button"
                      onClick={() => toggle(i, true)}
                      disabled={checked !== null}
                      className={`px-2 py-1 rounded text-xs ${
                        answers[i] === true
                          ? checked
                            ? row.result === true
                              ? "bg-brand-sky/20 text-brand-sky border border-brand-sky"
                              : "bg-red-500/20 text-red-300 border border-red-500"
                            : "bg-brand-sky/20 text-brand-sky border border-brand-sky"
                          : "bg-white/5 border border-white/10 text-text-secondary hover:bg-white/10"
                      }`}>
                      True
                    </button>
                    <button
                      type="button"
                      onClick={() => toggle(i, false)}
                      disabled={checked !== null}
                      className={`px-2 py-1 rounded text-xs ${
                        answers[i] === false
                          ? checked
                            ? row.result === false
                              ? "bg-brand-sky/20 text-brand-sky border border-brand-sky"
                              : "bg-red-500/20 text-red-300 border border-red-500"
                            : "bg-brand-sky/20 text-brand-sky border border-brand-sky"
                          : "bg-white/5 border border-white/10 text-text-secondary hover:bg-white/10"
                      }`}>
                      False
                    </button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="flex items-center justify-between gap-2">
        <Button variant="outline" size="sm" onClick={reset} disabled={checked !== null}>
          Reset
        </Button>
        <Button
          variant="primary"
          size="sm"
          onClick={check}
          disabled={checked !== null || Object.keys(answers).length < table.rows.length}
        >
          Check table
        </Button>
      </div>

      {feedback && (
        <div className={`mt-4 rounded-lg p-3 text-xs ${
          feedback.startsWith("Correct")
            ? "border-green-500/30 bg-green-500/10 text-green-200"
            : "border-red-500/30 bg-red-500/10 text-red-200"
        }`}>{feedback}</div>
      )}
    </Card>
  );
};

export default TruthTableBuilder;
