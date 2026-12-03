"use client";

import { useState, useCallback } from "react";
import { Card, Button } from "@/components/design-system";

interface DecompositionBuilderProps {
  task: string;
  onComplete?: (result: any) => void;
}

const DECOMP_SCENARIOS: Record<string, {
  title: string;
  problem: string;
  subtasks: { id: string; label: string; dependsOn: string[] }[];
}> = {
  split_subtasks: {
    title: "Build a website",
    problem: "You need to build a small business website. Break it into independent sub-tasks.",
    subtasks: [
      { id: "design", label: "Create visual design (colors, layout)", dependsOn: [] },
      { id: "html", label: "Write HTML structure", dependsOn: ["design"] },
      { id: "css", label: "Add CSS styling", dependsOn: ["html"] },
      { id: "js", label: "Add JavaScript interactivity", dependsOn: ["html", "css"] },
      { id: "test", label: "Test on different browsers", dependsOn: ["js"] },
      { id: "deploy", label: "Deploy to hosting", dependsOn: ["test"] },
    ],
  },
  recursive_split: {
    title: "Calculate factorial recursively",
    problem: "Break factorial(n) into recursive decomposition.",
    subtasks: [
      { id: "base", label: "Base case: factorial(0) = 1", dependsOn: [] },
      { id: "recursive", label: "Recursive step: n * factorial(n-1)", dependsOn: ["base"] },
      { id: "combine", label: "Combine base and recursive cases", dependsOn: ["recursive"] },
    ],
  },
  single_responsibility: {
    title: "Process user registration",
    problem: "Decompose user registration into single-responsibility functions.",
    subtasks: [
      { id: "validate", label: "validateInput() — check email/password format", dependsOn: [] },
      { id: "hash", label: "hashPassword() — securely hash password", dependsOn: [] },
      { id: "save", label: "saveUser() — store in database", dependsOn: ["validate", "hash"] },
      { id: "email", label: "sendWelcomeEmail() — notify user", dependsOn: ["save"] },
    ],
  },
  data_structure: {
    title: "Choose data structure for a task",
    problem: "You need to look up user profiles by username quickly. Decompose the data needs.",
    subtasks: [
      { id: "identify", label: "Identify operation: lookup by key", dependsOn: [] },
      { id: "choose", label: "Choose structure: hash map / dictionary", dependsOn: ["identify"] },
      { id: "insert", label: "Insert user: map[username] = profile", dependsOn: ["choose"] },
      { id: "lookup", label: "Lookup user: map[username]", dependsOn: ["insert"] },
    ],
  },
  independent_steps: {
    title: "Morning routine decomposition",
    problem: "Which steps can happen independently (in parallel)?",
    subtasks: [
      { id: "brush", label: "Brush teeth", dependsOn: [] },
      { id: "shower", label: "Take shower", dependsOn: [] },
      { id: "dress", label: "Get dressed", dependsOn: ["shower"] },
      { id: "breakfast", label: "Eat breakfast", dependsOn: [] },
      { id: "leave", label: "Leave for work", dependsOn: ["dress", "breakfast"] },
    ],
  },
  pipeline_decomposition: {
    title: "Data processing pipeline",
    problem: "Decompose a pipeline: clean → validate → compute → save.",
    subtasks: [
      { id: "clean", label: "cleanData() — remove invalid entries", dependsOn: [] },
      { id: "validate", label: "validateData() — check constraints", dependsOn: ["clean"] },
      { id: "compute", label: "computeStats() — calculate results", dependsOn: ["validate"] },
      { id: "save", label: "saveResults() — write output", dependsOn: ["compute"] },
    ],
  },
};

export const DecompositionBuilder: React.FC<DecompositionBuilderProps> = ({
  task,
  onComplete,
}) => {
  const scenario = DECOMP_SCENARIOS[task] || DECOMP_SCENARIOS.split_subtasks;
  const [completed, setCompleted] = useState<Set<string>>(new Set());
  const [checked, setChecked] = useState<boolean | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);

  const toggle = useCallback((id: string) => {
    if (checked !== null) return;
    setCompleted((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  }, [checked]);

  const check = useCallback(() => {
    const allDone = scenario.subtasks.every((s) => completed.has(s.id));
    const depsRespected = scenario.subtasks.every((s) =>
      s.dependsOn.every((d) => completed.has(d))
    );
    const correct = allDone && depsRespected;
    setChecked(true);
    setFeedback(correct
      ? "Correct — you decomposed the problem into independent, well-ordered sub-tasks."
      : "Not quite. Make sure every subtask is completed and dependencies are respected.");
    onComplete?.(correct ? { task, score: 100 } : { task, score: 50 });
  }, [completed, scenario, checked, onComplete]);

  const reset = useCallback(() => {
    setCompleted(new Set());
    setChecked(null);
    setFeedback(null);
  }, []);

  return (
    <Card variant="outlined" padding="lg" className="w-full max-w-md">
      <div className="mb-4">
        <h3 className="text-sm font-bold text-text-primary mb-1">
          Decomposition Builder — {scenario.title}
        </h3>
        <p className="text-xs text-text-secondary">
          {scenario.problem}
        </p>
      </div>

      <div className="space-y-2 mb-4">
        {scenario.subtasks.map((subtask) => {
          const isDone = completed.has(subtask.id);
          const depsDone = subtask.dependsOn.every((d) => completed.has(d));
          const canDo = subtask.dependsOn.length === 0 || depsDone;
          return (
            <div key={subtask.id} className="flex items-start gap-2">
              <input
                type="checkbox"
                id={subtask.id}
                checked={isDone}
                onChange={() => toggle(subtask.id)}
                disabled={checked !== null || !canDo}
                className="mt-1 shrink-0"
              />
              <label
                htmlFor={subtask.id}
                className={`text-sm text-text-secondary cursor-pointer ${
                  isDone ? "line-through text-brand-sky" : ""
                } ${!canDo ? "opacity-40" : ""}`}
              >
                {subtask.label}
                {subtask.dependsOn.length > 0 && (
                  <span className="ml-1 text-[10px] text-text-muted">
                    (after: {subtask.dependsOn.join(", ")})
                  </span>
                )}
              </label>
            </div>
          );
        })}
      </div>

      <div className="flex items-center justify-between gap-2">
        <Button variant="outline" size="sm" onClick={reset} disabled={checked !== null || completed.size === 0}>
          Reset
        </Button>
        <Button
          variant="primary"
          size="sm"
          onClick={check}
          disabled={checked !== null || completed.size === 0}
        >
          Check decomposition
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

export default DecompositionBuilder;
