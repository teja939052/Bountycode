"use client";

import { useState, useCallback } from "react";
import { Card, Button } from "@/components/design-system";

interface MemoryDiagramProps {
  task: string;
  onComplete?: (result: any) => void;
}

const MEMORY_SCENARIOS: Record<string, {
  title: string;
  code: string;
  question: string;
  correctAnswer: string;
  explanation: string;
  variables: { name: string; initial: string }[];
}> = {
  variable_model: {
    title: "Variable assignment trace",
    code: "x = 5\nx = x + 1\nprint(x)",
    question: "What does print(x) output?",
    correctAnswer: "6",
    explanation: "x = 5 puts 5 in box x. x = x + 1 computes 5 + 1 = 6, then stores 6 in box x. print(x) outputs 6.",
    variables: [{ name: "x", initial: "5" }],
  },
  variable_assignment: {
    title: "Variable copy vs link",
    code: "x = 3\ny = x\nx = 7\nprint(y)",
    question: "What is y?",
    correctAnswer: "3",
    explanation: "x = 3 puts 3 in box x. y = x copies 3 into box y (y is 3). x = 7 changes box x to 7, but box y still holds 3.",
    variables: [{ name: "x", initial: "3" }, { name: "y", initial: "" }],
  },
  variable_container: {
    title: "Assignment evaluates right side first",
    code: "a = 10\nb = a + 5\na = 20\nprint(b)",
    question: "What is b?",
    correctAnswer: "15",
    explanation: "a = 10. b = a + 5 computes 10 + 5 = 15, stores in box b. a = 20 changes box a but not box b. print(b) outputs 15.",
    variables: [{ name: "a", initial: "10" }, { name: "b", initial: "" }],
  },
};

export const MemoryDiagram: React.FC<MemoryDiagramProps> = ({
  task,
  onComplete,
}) => {
  const scenario = MEMORY_SCENARIOS[task] || MEMORY_SCENARIOS.variable_model;
  const [answer, setAnswer] = useState("");
  const [checked, setChecked] = useState<boolean | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);

  const check = useCallback(() => {
    const correct = answer.trim() === scenario.correctAnswer;
    setChecked(true);
    setFeedback(correct
      ? `Correct — ${scenario.explanation}`
      : `Not quite. ${scenario.explanation} The answer is ${scenario.correctAnswer}.`);
    onComplete?.(correct ? { task, score: 100 } : { task, score: 50 });
  }, [answer, scenario, checked, onComplete]);

  const reset = useCallback(() => {
    setAnswer("");
    setChecked(null);
    setFeedback(null);
  }, []);

  return (
    <Card variant="outlined" padding="lg" className="w-full max-w-md">
      <div className="mb-4">
        <h3 className="text-sm font-bold text-text-primary mb-1">
          Memory Diagram — {scenario.title}
        </h3>
        <p className="text-xs text-text-secondary">
          Trace the variables as labeled boxes holding values.
        </p>
      </div>

      <div className="mb-4">
        <pre className="overflow-x-auto rounded-lg bg-[#101820] p-3 font-mono text-xs leading-5 text-slate-100">
          {scenario.code}
        </pre>
      </div>

      <div className="mb-4">
        <h4 className="text-[10px] font-bold uppercase tracking-wider text-text-secondary mb-2">
          Variable boxes
        </h4>
        <div className="grid gap-2">
          {scenario.variables.map((v) => (
            <div key={v.name} className="flex items-center gap-2 rounded-lg border border-white/10 bg-surface-base p-2">
              <span className="w-16 shrink-0 text-xs font-mono text-brand-sky">{v.name}</span>
              <span className="flex-1 text-xs text-text-secondary">{v.initial || "—"}</span>
            </div>
          ))}
        </div>
        <p className="mt-2 text-[10px] text-text-secondary">
          Assignment copies the evaluated right-side value into the variable's box.
        </p>
      </div>

      <div className="mb-4">
        <p className="text-xs text-text-secondary mb-2">{scenario.question}</p>
        <input
          type="text"
          value={answer}
          onChange={(e) => setAnswer(e.target.value)}
          placeholder="Your answer"
          disabled={checked !== null}
          className="w-full rounded-lg border border-white/10 bg-surface-base px-3 py-2 text-sm text-text-primary outline-none focus:border-brand-sky disabled:opacity-60"
        />
      </div>

      <div className="flex items-center justify-between gap-2">
        <Button variant="outline" size="sm" onClick={reset} disabled={checked !== null}>
          Reset
        </Button>
        <Button
          variant="primary"
          size="sm"
          onClick={check}
          disabled={checked !== null || !answer.trim()}
        >
          Check answer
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

export default MemoryDiagram;
