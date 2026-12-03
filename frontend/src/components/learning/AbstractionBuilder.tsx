"use client";

import { useState, useCallback } from "react";
import { Card, CardGrid, Button } from "@/components/design-system";

interface AbstractionBuilderProps {
  task: string;
  onComplete?: (result: any) => void;
}

const ABSTRACT_SCENARIOS: Record<string, {
  title: string;
  details: { label: string; essential: boolean }[];
  essentialCount: number;
}> = {
  identify_irrelevant: {
    title: "Model a bank account",
    details: [
      { label: "Account balance", essential: true },
      { label: "Account owner name", essential: true },
      { label: "Bank branch city", essential: false },
      { label: "ATM machine color", essential: false },
      { label: "Deposit and withdraw operations", essential: true },
      { label: "Bank manager's phone number", essential: false },
    ],
    essentialCount: 3,
  },
  hide_internals: {
    title: "Model a calculator",
    details: [
      { label: "Add / subtract / multiply / divide buttons", essential: true },
      { label: "Display screen showing result", essential: true },
      { label: "Internal circuit board layout", essential: false },
      { label: "Button plastic color", essential: false },
      { label: "Result of last calculation", essential: true },
      { label: "Factory where it was made", essential: false },
    ],
    essentialCount: 3,
  },
  adt_operations: {
    title: "Stack Abstract Data Type",
    details: [
      { label: "push(item) — add to top", essential: true },
      { label: "pop() — remove from top", essential: true },
      { label: "peek() — see top without removing", essential: true },
      { label: "isEmpty() — check if empty", essential: true },
      { label: "Array vs linked list implementation", essential: false },
      { label: "Memory address of stack bottom", essential: false },
    ],
    essentialCount: 4,
  },
  layer_identification: {
    title: "Software stack layers",
    details: [
      { label: "Your Python program code", essential: true },
      { label: "Python interpreter", essential: true },
      { label: "Operating system", essential: true },
      { label: "CPU instruction set", essential: true },
      { label: "Your monitor's brand name", essential: false },
      { label: "Keyboard layout", essential: false },
    ],
    essentialCount: 4,
  },
  oop_encapsulation: {
    title: "Circle class abstraction",
    details: [
      { label: "area() method — public interface", essential: true },
      { label: "radius attribute — public", essential: true },
      { label: "pi constant used internally", essential: false },
      { label: "Formula 3.14 * r * r implementation", essential: false },
      { label: "Circle can report its area", essential: true },
      { label: "Developer who wrote the class", essential: false },
    ],
    essentialCount: 3,
  },
};

export const AbstractionBuilder: React.FC<AbstractionBuilderProps> = ({
  task,
  onComplete,
}) => {
  const scenario = ABSTRACT_SCENARIOS[task] || ABSTRACT_SCENARIOS.identify_irrelevant;
  const [selected, setSelected] = useState<Set<string>>(new Set());
  const [checked, setChecked] = useState<boolean | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);

  const toggle = useCallback((label: string) => {
    if (checked !== null) return;
    setSelected((prev) => {
      const next = new Set(prev);
      if (next.has(label)) next.delete(label);
      else next.add(label);
      return next;
    });
  }, [checked]);

  const check = useCallback(() => {
    const essential = scenario.details.filter((d) => d.essential).map((d) => d.label);
    const selectedLabels = Array.from(selected);
    const correct = essential.every((e) => selectedLabels.includes(e)) &&
      selectedLabels.length === essential.length;
    setChecked(true);
    setFeedback(correct
      ? "Correct — you kept only the essential details and removed irrelevant ones."
      : "Not quite. Keep the essential details, remove the irrelevant ones.");
    onComplete?.(correct ? { task, score: 100 } : { task, score: 50 });
  }, [selected, scenario, checked, onComplete]);

  const reset = useCallback(() => {
    setSelected(new Set());
    setChecked(null);
    setFeedback(null);
  }, []);

  return (
    <Card variant="outlined" padding="lg" className="w-full max-w-md">
      <div className="mb-4">
        <h3 className="text-sm font-bold text-text-primary mb-1">
          Abstraction Builder — {scenario.title}
        </h3>
        <p className="text-xs text-text-secondary">
          Select only the details that belong in the model. Ignore the rest.
        </p>
      </div>

      <CardGrid cols={1} className="mb-4">
        {scenario.details.map((detail, i) => {
          const isSelected = selected.has(detail.label);
          return (
            <button
              key={i}
              type="button"
              onClick={() => toggle(detail.label)}
              disabled={checked !== null}
              className={`w-full text-left rounded-lg border p-3 mb-2 transition-all ${isSelected
                ? checked
                  ? detail.essential
                    ? "border-brand-sky/50 bg-brand-sky/10 text-brand-sky"
                    : "border-red-500/50 bg-red-500/10 text-red-300"
                  : "border-brand-sky/50 bg-brand-sky/10 text-brand-sky"
                : "border-white/10 bg-white/5 text-text-secondary hover:border-white/20 hover:bg-white/5"}`}
            >
              <span className="mr-2 flex-shrink-0">
                {isSelected ? "✓" : "○"}
              </span>
              {detail.label}
            </button>
          );
        })}
      </CardGrid>

      <div className="flex items-center justify-between gap-2">
        <Button variant="outline" size="sm" onClick={reset} disabled={checked !== null || selected.size === 0}>
          Reset
        </Button>
        <Button
          variant="primary"
          size="sm"
          onClick={check}
          disabled={checked !== null || selected.size === 0}
        >
          Check model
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

export default AbstractionBuilder;
