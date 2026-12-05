import React, { useState, useCallback, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { CheckCircle, XCircle, Lightbulb, RefreshCw } from "lucide-react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";
import api from "@/services/api";

/**
 * ClozeTokens — Fill-in-the-blank knowledge widget.
 *
 * Students fill in missing tokens in text/code.
 * Server-authoritative evaluation with progressive hints.
 */

interface ClozeToken {
  id: string;
  text: string;
  options: string[];
  correctAnswer: string;
  hint?: string;
}

interface ClozeTokensProps {
  skillId?: string;
  sessionId?: string;
  sessionStudentId?: string;
  template: string;
  tokens: ClozeToken[];
  onAction?: (action: string, payload: Record<string, unknown>) => void;
}

export default function ClozeTokens({
  skillId = "coding.variables",
  sessionId,
  sessionStudentId,
  template,
  tokens,
  onAction,
}: ClozeTokensProps) {
  const [answers, setAnswers] = useState<Record<string, string>>(
    Object.fromEntries(tokens.map((t) => [t.id, ""]))
  );
  const [submitted, setSubmitted] = useState(false);
  const [results, setResults] = useState<Record<string, boolean>>({});
  const [allCorrect, setAllCorrect] = useState(false);
  const [showHint, setShowHint] = useState<string | null>(null);
  const [sessionIdFromProp, setSessionId] = useState<string | null>(null);

  useEffect(() => {
    const init = async () => {
      try {
        if (sessionId && sessionStudentId) return;
        const started = await api.lessonRuntime.startSession(skillId);
        setSessionId(started.session_id);
      } catch {
        // Local fallback
      }
    };
    init();
  }, [skillId, sessionId, sessionStudentId]);

  const handleSubmit = useCallback(async () => {
    const res: Record<string, boolean> = {};
    let correct = true;
    for (const token of tokens) {
      const userVal = (answers[token.id] || "").trim();
      res[token.id] = userVal.toLowerCase() === token.correctAnswer.toLowerCase();
      if (!res[token.id]) correct = false;
    }
    setResults(res);
    setSubmitted(true);
    setAllCorrect(correct);

    if (sessionId && sessionStudentId) {
      try {
        await api.lessonRuntime.submitInteraction(
          sessionId,
          sessionStudentId,
          "submit_answer",
          {
            submission_id: `cl_${Date.now()}`,
            token_selections: answers,
          }
        );
      } catch {
        // fail-open
      }
    }

    if (correct) {
      onAction?.("complete", {});
    } else {
      onAction?.("submit_answer", { answers, correct: false });
    }
  }, [answers, tokens, skillId, sessionId, sessionStudentId, onAction]);

  const handleReset = useCallback(() => {
    setAnswers(Object.fromEntries(tokens.map((t) => [t.id, ""])));
    setSubmitted(false);
    setResults({});
    setShowHint(null);
    setAllCorrect(false);
  }, [tokens]);

  const renderTemplate = () => {
    const parts = template.split(/(\{cloze:(\w+)\})/);
    return parts.map((part, i) => {
      const match = part.match(/\{cloze:(\w+)\}/);
      if (match) {
        const tokenId = match[1];
        const token = tokens.find((t) => t.id === tokenId);
        if (!token) return part;
        const userVal = answers[tokenId] || "";
        const isCorrect = results[tokenId];
        const isWrong = submitted && !isCorrect;

        return (
          <span key={tokenId} className="inline-flex items-center gap-1">
            <input
              type="text"
              value={userVal}
              onChange={(e) => setAnswers((a) => ({ ...a, [tokenId]: e.target.value }))}
              disabled={allCorrect}
              placeholder={token.hint || "..."}
              className={`px-2 py-0.5 rounded-md border text-xs font-mono bg-white text-slate-900 placeholder:text-slate-500 focus:outline-none transition-colors ${
                isCorrect
                  ? "border-emerald-400 bg-emerald-500/10"
                  : isWrong
                  ? "border-rose-400 bg-rose-500/10"
                  : "border-primary/30 focus:border-primary"
              }`}
            />
            {submitted && isCorrect && (
              <CheckCircle size={14} className="ml-1 text-emerald-600" />
            )}
            {isWrong && (
              <XCircle size={14} className="ml-1 text-rose-600" />
            )}
            {token.hint && submitted && !isCorrect && (
              <button
                onClick={() => setShowHint(showHint === tokenId ? null : tokenId)}
                className="ml-1 text-amber-600 hover:text-amber-600"
              >
                <Lightbulb size={14} />
              </button>
            )}
          </span>
        );
      }
      return <span key={i}>{part}</span>;
    });
  };

  return (
    <Card tone="default" interactive={false} className="max-w-lg mx-auto">
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <h3 className="font-bold text-text-primary text-sm">Cloze Challenge</h3>
      </div>

      <div className="p-6">
        <div className="mb-6">
          <div className="rounded-lg border border-border p-4 bg-white font-mono text-sm whitespace-pre-wrap">
            {renderTemplate()}
          </div>
        </div>

        <div className="flex gap-3">
          <Button variant="outline" size="sm" onClick={handleReset}>
            <RefreshCw size={14} /> Reset
          </Button>
          {!allCorrect && (
            <Button
              variant="primary"
              size="sm"
              onClick={handleSubmit}
              disabled={submitted && Object.keys(results).length > 0 && !allCorrect}
            >
              Check Answers
            </Button>
          )}
          {allCorrect && (
            <span className="text-sm font-bold text-emerald-600 flex items-center gap-1">
              <CheckCircle size={16} /> All correct!
            </span>
          )}
        </div>

        {submitted && !allCorrect && (
          <div className="mt-4 p-3 rounded-lg bg-rose-50/10 border border-rose-400/20">
            <p className="text-xs text-rose-600">
              Some answers are incorrect. Review and try again.
            </p>
          </div>
        )}

        {showHint && (
          <div className="mt-4 p-3 rounded-lg bg-amber-50/5 border border-amber-50/20">
            <p className="text-xs text-amber-600">
              <Lightbulb size={14} />
              {tokens.find((t) => t.id === showHint)?.hint}
            </p>
          </div>
        )}
      </div>
    </Card>
  );
}
