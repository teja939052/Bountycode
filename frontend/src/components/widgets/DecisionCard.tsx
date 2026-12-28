import React, { useState, useCallback } from "react";
import { CheckCircle, XCircle, RefreshCw } from "lucide-react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";
import api from "@/services/api";

interface Option {
  id: string;
  text: string;
}

interface DecisionCardProps {
  skillId?: string;
  sessionId?: string;
  sessionStudentId?: string;
  question: string;
  options: Array<Option | string>;
  correctIndex?: number;
  explanation?: string;
  scored?: boolean;
  formativeOnly?: boolean;
  misconceptionFeedback?: Record<string, string>;
  onAction?: (action: string, payload: Record<string, unknown>) => void;
}

export default function DecisionCard({
  skillId = "coding.variables",
  sessionId,
  sessionStudentId,
  question,
  options,
  correctIndex,
  explanation = "",
  scored = true,
  formativeOnly = false,
  misconceptionFeedback,
  onAction,
}: DecisionCardProps) {
  const ungraded = formativeOnly || !scored;
  const normalizedOptions = options.map((option, index) => typeof option === "string" ? { id: String(index), text: option } : option);
  const [selected, setSelected] = useState<number | null>(null);
  const [answered, setAnswered] = useState(false);
  const [correct, setCorrect] = useState<boolean | null>(null);
  const [feedback, setFeedback] = useState("");

  const handleSelect = useCallback(
    async (idx: number) => {
      if (answered) return;
      setSelected(idx);
      if (ungraded) {
        setAnswered(true);
        setCorrect(null);
        setFeedback(explanation ? `Choice recorded. ${explanation}` : "Choice recorded. Use the next experiment to compare your reasoning.");
        onAction?.("select_option", { selected_index: idx, selected_option_id: normalizedOptions[idx]?.id });
        return;
      }
      const isCorrect = idx === correctIndex;
      setCorrect(isCorrect);
      setAnswered(true);

      if (isCorrect) {
        setFeedback(explanation);
      } else {
        const miscKey = "option_" + idx;
        const miscFeedback = misconceptionFeedback?.[miscKey];
        setFeedback(miscFeedback || explanation);
      }

      // Server-authoritative evaluation via lesson runtime
      if (sessionId && sessionStudentId) {
        try {
          await api.lessonRuntime.submitInteraction(
            sessionId,
            sessionStudentId,
            "submit_answer",
            {
              submission_id: "dc_" + Date.now(),
              selected_index: idx,
            }
          );
        } catch {
          // fail-open - local result still shown
        }
      }

      // Notify parent of submission for progression tracking
      onAction?.("submit_answer", {
        submission_id: "dc_" + Date.now(),
        selected_index: idx,
        correct,
        skill_id: skillId,
      });
    },
    [skillId, sessionId, sessionStudentId, correctIndex, explanation, ungraded, normalizedOptions, misconceptionFeedback, onAction, answered]
  );

  const handleReset = useCallback((): void => {
    setSelected(null);
    setAnswered(false);
    setCorrect(null);
    setFeedback("");
  }, []);

  const getBtnStyle = (idx: number): string => {
    const isCorrect = idx === correctIndex;
    const isSelected = idx === selected;
    if (answered) {
      if (ungraded) return isSelected ? "border-primary bg-primary/5" : "border-border opacity-60";
      if (isCorrect) return "border-emerald-400 bg-emerald-500/10";
      if (isSelected && !isCorrect) return "border-rose-400 bg-rose-500/10";
      return "border-border opacity-50";
    }
    return "border-border hover:border-primary/50 hover:bg-primary/5";
  };

  const fbStyle = ungraded ? "p-3 rounded-lg bg-surface border border-border" : correct
    ? "p-3 rounded-lg bg-emerald-500/10 border border-emerald-500/20"
    : "p-3 rounded-lg bg-rose-500/10 border border-rose-400/20";
  const fbTxtStyle = ungraded ? "text-xs text-text-secondary" : correct
    ? "text-xs font-bold text-emerald-600 flex items-center gap-1"
    : "text-xs font-bold text-rose-600 flex items-center gap-1";

  return (
    <Card tone="default" interactive={false} className="max-w-lg mx-auto">
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <h3 className="font-bold text-text-primary text-sm">Decision Challenge</h3>
      </div>

      <div className="p-6">
        <div className="mb-6">
          <p className="text-sm text-text-secondary mb-4">{question}</p>
          <div className="space-y-2">
            {normalizedOptions.map((opt, idx) => {
              const style = getBtnStyle(idx);
              return (
                <button
                  key={opt.id}
                  onClick={() => handleSelect(idx)}
                  disabled={answered}
                  className={"w-full text-left px-4 py-3 rounded-xl border text-sm transition-all " + style}
                >
                  <span className="font-medium text-text-primary">{opt.text}</span>
                  {!ungraded && answered && idx === correctIndex && <CheckCircle size={14} className="inline ml-2 text-emerald-600" />}
                  {!ungraded && answered && idx === selected && !isCorrectAt(idx, correctIndex) && <XCircle size={14} className="inline ml-2 text-rose-600" />}
                </button>
              );
            })}
          </div>
        </div>

        {answered && (
          <div className={fbStyle}>
            <span className={fbTxtStyle}>
              {!ungraded && (correct ? <CheckCircle size={12} /> : <XCircle size={12} />)}
              {feedback}
            </span>
          </div>
        )}

        <div className="flex justify-end mt-4">
          {!answered && (
            <Button variant="ghost" size="sm" onClick={handleReset}>
              <RefreshCw size={14} /> Reset
            </Button>
          )}
        </div>
      </div>
    </Card>
  );
}

function isCorrectAt(idx: number, cIdx?: number): boolean {
  return idx === cIdx;
}
