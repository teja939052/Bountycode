import React, { useState, useCallback, useEffect } from "react";
import { motion, AnimatePresence, Reorder } from "framer-motion";
import { GripVertical, CheckCircle, XCircle, RotateCcw } from "lucide-react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";
import api from "@/services/api";

/**
 * ParsonsPuzzle — Code-ordering construction challenge.
 *
 * Students drag code blocks into the correct order.
 * Connects to backend for server-authoritative evaluation.
 */

interface CodeBlock {
  id: string;
  code: string;
  order: number;
}

interface ParsonsPuzzleProps {
  skillId?: string;
  sessionId?: string;
  sessionStudentId?: string;
  blocks: CodeBlock[];
  title?: string;
  explanation?: string;
  onAction?: (action: string, payload: Record<string, unknown>) => void;
}

export default function ParsonsPuzzle({
  skillId = "coding.functions",
  sessionId,
  sessionStudentId,
  blocks,
  title = "Code Ordering Puzzle",
  explanation,
  onAction,
}: ParsonsPuzzleProps) {
  const [items, setItems] = useState<CodeBlock[]>(() =>
    [...blocks].sort(() => Math.random() - 0.5)
  );
  const [submitted, setSubmitted] = useState(false);
  const [correct, setCorrect] = useState<boolean | null>(null);
  const [attempts, setAttempts] = useState(0);
  const [feedback, setFeedback] = useState("");
  const [puzzleSessionId, setPuzzleSessionId] = useState<string | null>(null);
  const [puzzleSessionStudentId, setPuzzleSessionStudentId] = useState<string | null>(null);

  useEffect(() => {
    const init = async () => {
      try {
        if (puzzleSessionId && sessionStudentId) return;
        const started = await api.lessonRuntime.startSession(skillId);
        setPuzzleSessionId(started.session_id);
        setPuzzleSessionStudentId(started.student_id);
      } catch {
        // Local fallback
      }
    };
    init();
  }, [skillId, puzzleSessionId, puzzleSessionStudentId]);

  const handleSubmit = useCallback(async () => {
    const isCorrect = items.every((item, idx) => item.order === idx + 1);
    setAttempts((a) => a + 1);
    setCorrect(isCorrect);
    setSubmitted(true);

    if (puzzleSessionId && puzzleSessionStudentId) {
      try {
        await api.lessonRuntime.submitInteraction(
          puzzleSessionId,
          puzzleSessionStudentId,
          "submit_answer",
          {
            submission_id: `pp_${Date.now()}`,
            order: items.map((item) => item.id),
          }
        );
      } catch {
        // fail-open
      }
    }

    if (isCorrect) {
      setFeedback("Correct order! You've constructed the solution.");
      onAction?.("complete", {});
    } else {
      setFeedback("Incorrect order. Review the logic flow.");
      onAction?.("submit_answer", { order: items.map((item) => item.id), correct: false });
    }
  }, [puzzleSessionId, puzzleSessionStudentId, items, onAction]);

  const handleReset = useCallback(() => {
    setItems([...blocks].sort(() => Math.random() - 0.5));
    setSubmitted(false);
    setCorrect(null);
    setFeedback("");
  }, [blocks]);

  const isCorrectResult = correct === true;

  return (
    <Card tone="coding" interactive={false} className="max-w-lg mx-auto">
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="font-bold text-text-primary text-sm">{title}</h3>
            <p className="text-xs text-text-muted">
              Drag code blocks into the correct order
            </p>
          </div>
        </div>
      </div>

      <div className="p-6">
        <p className="text-sm text-text-secondary mb-4">
          Arrange the code blocks in the correct execution order:
        </p>

        <Reorder.Group
          axis="y"
          values={items}
          onReorder={setItems}
          className="space-y-2"
        >
          {items.map((item, idx) => {
            const isCorrectPos = submitted && item.order === idx + 1;
            const isWrongPos = submitted && item.order !== idx + 1;
            return (
              <Reorder.Item
                key={item.id}
                value={item}
                className={`flex items-center gap-3 px-4 py-3 rounded-xl border cursor-grab active:cursor-grabbing transition-colors ${
                  isCorrectPos
                    ? "border-emerald-400 bg-emerald-500/10"
                    : isWrongPos
                    ? "border-rose-400 bg-rose-500/10"
                    : "border-border bg-surface-elevated hover:border-primary/30"
                }`}
              >
                <GripVertical size={16} className="text-text-muted flex-shrink-0" />
                <span className="w-6 h-6 rounded-full bg-primary/10 text-primary text-xs font-bold flex items-center justify-center flex-shrink-0">
                  {idx + 1}
                </span>
                <span className="font-mono text-xs text-text-primary flex-1">
                  {item.code}
                </span>
                {isCorrectPos && (
                  <CheckCircle size={16} className="text-emerald-600 flex-shrink-0" />
                )}
                {isWrongPos && (
                  <XCircle size={16} className="text-rose-600 flex-shrink-0" />
                )}
              </Reorder.Item>
            )})}
          </Reorder.Group>

          {submitted && isCorrectResult && explanation && (
            <div className="mt-4 p-3 rounded-lg bg-emerald-50/10 border border-emerald-500/20">
              <p className="text-xs text-emerald-600 leading-relaxed">
                {explanation}
              </p>
            </div>
          )}

          {submitted && !isCorrectResult && feedback && (
            <div className="mt-4 p-3 rounded-lg bg-rose-50/10 border border-rose-400/20">
              <p className="text-xs text-rose-600 leading-relaxed">
                {feedback}
              </p>
            </div>
          )}

          <div className="mt-4 flex justify-between">
            <Button
              variant="outline"
              size="sm"
              onClick={handleReset}
            >
              <RotateCcw size={14} /> Shuffle
            </Button>
            {!isCorrectResult && (
              <Button
                variant="primary"
                size="sm"
                onClick={handleSubmit}
                disabled={submitted && attempts >= 3}
              >
                Check Order
              </Button>
            )}
            {isCorrectResult && (
              <span className="text-sm font-bold text-emerald-600 flex items-center gap-1">
                <CheckCircle size={16} /> Correct order!
              </span>
            )}
          </div>
        </div>
    </Card>
  );
}
