"use client";

import { useState, useCallback } from "react";
import { Card, Button } from "@/components/design-system";

interface AlgorithmDesignerProps {
  task: string;
  onComplete?: (result: any) => void;
}

const ALGORITHM_SCENARIOS: Record<string, {
  title: string;
  prompt: string;
  steps: string[];
  correctOrder: number[];
  explanation: string;
}> = {
  step_by_step: {
    title: "Find max in a list",
    prompt: "Order these steps to find the maximum value in a list:",
    steps: [
      "Return best",
      "Set best to the first item",
      "For each remaining item, if item > best, update best",
    ],
    correctOrder: [1, 2, 0],
    explanation: "Initialize best to the first item, compare each remaining item, then return best.",
  },
  growth_analysis: {
    title: "Linear vs binary search cost",
    prompt: "Order these concepts from slowest to fastest growth:",
    steps: [
      "Binary search — O(log n)",
      "Linear search — O(n)",
      "Constant time — O(1)",
    ],
    correctOrder: [2, 0, 1],
    explanation: "Slowest to fastest growth: O(1) constant is slowest growth, O(log n) logarithmic grows slowly, O(n) linear grows fastest.",
  },
  search_selection: {
    title: "Choose search algorithm",
    prompt: "Order these decisions when picking a search:",
    steps: [
      "Is data sorted? → use binary search",
      "Data is unsorted → use linear search",
      "Start: examine the data structure",
    ],
    correctOrder: [2, 0, 1],
    explanation: "First examine the data. If sorted, binary search. If unsorted, linear search.",
  },
  sort_selection: {
    title: "Choose sorting algorithm",
    prompt: "Order these facts about sorting:",
    steps: [
      "Bubble sort — simple but O(n²)",
      "Merge sort — fast O(n log n), stable",
      "Use built-in sorted() for production",
    ],
    correctOrder: [0, 1, 2],
    explanation: "Understand the options, pick the efficient one, then use the built-in in practice.",
  },
  algorithm_design: {
    title: "Algorithm design steps",
    prompt: "Order the algorithm design process:",
    steps: [
      "Implement in code",
      "List steps precisely (pseudocode)",
      "Understand input → process → output",
    ],
    correctOrder: [2, 1, 0],
    explanation: "Understand the problem first, design steps precisely, then implement.",
  },
  evaluation_criteria: {
    title: "Evaluation dimensions",
    prompt: "Order these evaluation questions by importance:",
    steps: [
      "Does it produce the correct answer?",
      "Is it fast enough for the input size?",
      "Is the code readable and maintainable?",
    ],
    correctOrder: [0, 1, 2],
    explanation: "Correctness first, then efficiency, then readability.",
  },
  metrics_calculation: {
    title: "Accuracy calculation",
    prompt: "Order these steps to compute accuracy:",
    steps: [
      "Divide correct by total",
      "Count correct predictions",
      "Count total predictions",
    ],
    correctOrder: [2, 1, 0],
    explanation: "Count total, count correct, then divide correct by total.",
  },
  heuristic_design: {
    title: "Heuristic design",
    prompt: "Order these heuristic principles:",
    steps: [
      "Accept approximate solutions for hard problems",
      "Define a fast rule of thumb",
      "Check if exact solution is too expensive",
    ],
    correctOrder: [2, 1, 0],
    explanation: "First check if exact is feasible, then define a heuristic, then accept approximation.",
  },
  recursion_vs_iteration: {
    title: "Recursion vs iteration",
    prompt: "Order these comparison points:",
    steps: [
      "Recursion: elegant but uses stack",
      "Iteration: loop with constant memory",
      "Choose based on problem structure and performance needs",
    ],
    correctOrder: [0, 1, 2],
    explanation: "Understand both approaches, then choose based on needs.",
  },
  full_cycle: {
    title: "Problem-solving cycle",
    prompt: "Order the full computational thinking cycle:",
    steps: [
      "Test, debug, evaluate",
      "Decompose, abstract, pattern-match, algorithm",
      "Code, refine",
    ],
    correctOrder: [1, 2, 0],
    explanation: "Design first, implement, then test/debug/evaluate.",
  },
  pseudocode: {
    title: "Pseudocode first",
    prompt: "Order these planning steps:",
    steps: [
      "Write actual code",
      "Write pseudocode in plain English",
      "Understand the problem requirements",
    ],
    correctOrder: [2, 1, 0],
    explanation: "Understand requirements, plan in pseudocode, then implement.",
  },
  capstone_grade_analyzer: {
    title: "Grade analyzer capstone",
    prompt: "Order these capstone steps:",
    steps: [
      "Read scores, compute average/min/max, report",
      "Test with edge cases (empty list, single score)",
      "Decompose: read → compute → report",
    ],
    correctOrder: [2, 0, 1],
    explanation: "Decompose first, implement, then test edge cases.",
  },
  problem_solving_cycle: {
    title: "Problem solving cycle",
    prompt: "Order the complete cycle:",
    steps: [
      "Evaluate and refine",
      "Decompose → abstract → pattern-match → algorithm",
      "Code → test → debug",
    ],
    correctOrder: [1, 2, 0],
    explanation: "Design, implement, then evaluate/refine.",
  },
  ct_recap: {
    title: "CT recap",
    prompt: "Order these CT principles:",
    steps: [
      "Build projects to solidify knowledge",
      "Decompose, abstract, recognize patterns, design algorithms",
      "Apply to real problems systematically",
    ],
    correctOrder: [1, 2, 0],
    explanation: "Learn the pillars, apply them, then build projects.",
  },
};

export const AlgorithmDesigner: React.FC<AlgorithmDesignerProps> = ({
  task,
  onComplete,
}) => {
  const scenario = ALGORITHM_SCENARIOS[task] || ALGORITHM_SCENARIOS.step_by_step;
  const [order, setOrder] = useState<number[]>(scenario.steps.map((_, i) => i));
  const [checked, setChecked] = useState<boolean | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);

  const move = useCallback((from: number, to: number) => {
    if (checked !== null) return;
    setOrder((prev) => {
      const next = [...prev];
      const item = next.splice(from, 1)[0];
      next.splice(to, 0, item);
      return next;
    });
  }, [checked]);

  const check = useCallback(() => {
    const correct = JSON.stringify(order) === JSON.stringify(scenario.correctOrder);
    setChecked(true);
    setFeedback(correct
      ? `Correct — ${scenario.explanation}`
      : `Not quite. ${scenario.explanation}`);
    onComplete?.(correct ? { task, score: 100 } : { task, score: 50 });
  }, [order, scenario, checked, onComplete]);

  const reset = useCallback(() => {
    setOrder(scenario.steps.map((_, i) => i));
    setChecked(null);
    setFeedback(null);
  }, []);

  return (
    <Card variant="outlined" padding="lg" className="w-full max-w-md">
      <div className="mb-4">
        <h3 className="text-sm font-bold text-text-primary mb-1">
          Algorithm Designer — {scenario.title}
        </h3>
        <p className="text-xs text-text-secondary">
          {scenario.prompt}
        </p>
      </div>

      <div className="space-y-2 mb-4" aria-label="Order the steps">
        {order.map((stepIndex, position) => (
          <div key={stepIndex} className="flex items-center gap-2 rounded-lg border border-white/10 bg-surface-base px-3 py-2">
            <span className="w-6 shrink-0 text-center font-mono text-xs text-brand-sky">
              {position + 1}
            </span>
            <span className="min-w-0 flex-1 text-sm text-text-primary">
              {scenario.steps[stepIndex]}
            </span>
            <button
              type="button"
              aria-label="Move up"
              disabled={position === 0 || checked !== null}
              onClick={() => move(position, position - 1)}
              className="rounded-md p-1 hover:bg-white/10 disabled:opacity-30"
            >
              <svg className="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M5 15l7-7 7 7"/></svg>
            </button>
            <button
              type="button"
              aria-label="Move down"
              disabled={position === order.length - 1 || checked !== null}
              onClick={() => move(position, position + 1)}
              className="rounded-md p-1 hover:bg-white/10 disabled:opacity-30"
            >
              <svg className="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M19 9l-7 7-7-7"/></svg>
            </button>
          </div>
        ))}
      </div>

      <div className="flex items-center justify-between gap-2">
        <Button variant="outline" size="sm" onClick={reset} disabled={checked !== null}>
          Reset
        </Button>
        <Button
          variant="primary"
          size="sm"
          onClick={check}
          disabled={checked !== null}
        >
          Check order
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

export default AlgorithmDesigner;
