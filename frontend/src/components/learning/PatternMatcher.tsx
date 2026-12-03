"use client";

import { useState, useCallback } from "react";
import { Card, Button } from "@/components/design-system";

interface PatternMatcherProps {
  task: string;
  onComplete?: (result: any) => void;
}

const PATTERN_SCENARIOS: Record<string, {
  title: string;
  sequence: string[];
  pattern: string;
  next: string;
  explanation: string;
}> = {
  find_similarities: {
    title: "Number pattern",
    sequence: ["2", "4", "6", "8", "10", "?"],
    pattern: "Add 2 to the previous number",
    next: "12",
    explanation: "Each number increases by 2. The next number after 10 is 12.",
  },
  sequence_pattern: {
    title: "Fibonacci-like pattern",
    sequence: ["1", "1", "2", "3", "5", "8", "?"],
    pattern: "Each number is the sum of the two previous numbers",
    next: "13",
    explanation: "5 + 8 = 13. Each term equals the sum of the two preceding terms.",
  },
  pattern_library: {
    title: "Repeating pattern",
    sequence: ["A", "B", "C", "A", "B", "C", "A", "B", "?"],
    pattern: "The sequence ABC repeats",
    next: "C",
    explanation: "After A, B comes C. The pattern ABC repeats indefinitely.",
  },
  algorithm_pattern: {
    title: "Doubling pattern",
    sequence: ["1", "2", "4", "8", "16", "?"],
    pattern: "Each number doubles the previous one",
    next: "32",
    explanation: "16 × 2 = 32. Each term is 2 times the previous term.",
  },
};

export const PatternMatcher: React.FC<PatternMatcherProps> = ({
  task,
  onComplete,
}) => {
  const scenario = PATTERN_SCENARIOS[task] || PATTERN_SCENARIOS.find_similarities;
  const [answer, setAnswer] = useState("");
  const [checked, setChecked] = useState<boolean | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);

  const check = useCallback(() => {
    const correct = answer.trim() === scenario.next;
    setChecked(true);
    setFeedback(correct
      ? `Correct — ${scenario.explanation}`
      : `Not quite. The pattern is: ${scenario.pattern}. The next value is ${scenario.next}.`);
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
          Pattern Matcher — {scenario.title}
        </h3>
        <p className="text-xs text-text-secondary">
          Identify the pattern and predict the next element.
        </p>
      </div>

      <div className="mb-4">
        <div className="flex items-center gap-2 mb-3">
          {scenario.sequence.map((item, i) => (
            <span
              key={i}
              className={`rounded-lg px-2.5 py-1.5 text-xs font-mono ${
                i === scenario.sequence.length - 1
                  ? "bg-brand-sky/20 border border-brand-sky text-brand-sky"
                  : "bg-white/5 border border-white/10 text-text-secondary"
              }`}
            >
              {item === "?" ? "?" : item}
            </span>
          ))}
        </div>
        <p className="text-xs text-text-secondary mb-2">
          What comes next in the sequence?
        </p>
        <input
          type="text"
          value={answer}
          onChange={(e) => setAnswer(e.target.value)}
          placeholder="Enter the next value"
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

export default PatternMatcher;
