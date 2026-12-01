import { useState, useCallback } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Link, useNavigate } from "react-router-dom";
import api from "@/services/api";
import { Card } from "@/components/design-system/Card";
import { Button } from "@/components/design-system/Button";
import { useAuthStore } from "@/store/authStore";
import { QuestionItem } from "@/services/api/types";
import { AlertTriangle, ArrowRight } from "lucide-react";

const DIFFICULTY_COLORS: Record<string, string> = {
  easy: "bg-subject-verbal/10 text-subject-verbal border border-subject-verbal/20",
  medium: "bg-subject-aptitude/10 text-subject-aptitude border border-subject-aptitude/20",
  hard: "bg-subject-boss/10 text-subject-boss border border-subject-boss/20",
  expert: "bg-subject-interview/10 text-subject-interview border border-subject-interview/20",
};

export default function MistakeNotebook() {
  const { user } = useAuthStore();
  const navigate = useNavigate();
  const [mistakes, setMistakes] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState<"all" | "unresolved" | "resolved">("all");
  const [reviewed, setReviewed] = useState<Set<string>>(new Set());

  const loadMistakes = async () => {
    setLoading(true);
    try {
      const data = await api.getUserAttempts();
      const mistakeList = Object.entries(data).map(([id, attempt]: [string, any]) => ({
        id,
        question: attempt.question || {},
        score: attempt.score || 0,
        feedback: attempt.feedback || "",
        last_attempt: attempt.created_at || "",
      })).filter((a: any) => a.score < 7);
      setMistakes(mistakeList);
    } catch (err) {
      console.error(err);
      setMistakes([]);
    } finally {
      setLoading(false);
    }
  };

  const handleRetry = (questionId: string) => {
    navigate(`/solve/${questionId}`);
  };

  const markReviewed = (questionId: string) => {
    setReviewed((prev) => {
      const next = new Set(prev);
      next.add(questionId);
      return next;
    });
  };

  const filteredMistakes = mistakes.filter((m) => {
    if (filter === "unresolved") return !reviewed.has(m.id);
    if (filter === "resolved") return reviewed.has(m.id);
    return true;
  });

  const isPro = user?.plan === "pro" || user?.plan === "lifetime";

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary" />
      </div>
    );
  }

  return (
    <div className="page-surface min-h-screen py-6 px-3 sm:px-4">
      <div className="mx-auto max-w-4xl">
        <div className="mb-6 flex flex-col lg:flex-row lg:items-end lg:justify-between gap-4">
          <div>
            <div className="inline-flex items-center gap-2 rounded-full border border-alert/20 bg-alert/10 px-3 py-1 text-[10px] font-mono uppercase tracking-[0.28em] text-alert">
              <AlertTriangle size={10} />
              Mistake Notebook
            </div>
            <h1 className="mt-2 text-3xl font-black tracking-tight text-text md:text-4xl">
              Mistake Review
            </h1>
            <p className="mt-2 max-w-xl text-sm leading-6 text-text-secondary">
              Review your previous mistakes, understand what went wrong,
              and retry with targeted practice.
            </p>
          </div>
          <div className="flex gap-2">
            <Button variant="outline" size="sm" onClick={() => navigate("/question-bank")}>
              Browse Questions
            </Button>
          </div>
        </div>

        <div className="flex gap-1 mb-6">
          {[["all", "All"], ["unresolved", "Unresolved"], ["resolved", "Reviewed"]].map(
            ([key, label]) => (
              <Button
                key={key}
                variant={filter === key ? "primary" : "outline"}
                size="sm"
                onClick={() => setFilter(key)}
              >
                {label}
              </Button>
            )
          )}
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
          <Card pad="md">
            <div className="text-[10px] font-bold uppercase tracking-wider text-text-muted mb-1 block">
              Total Mistakes
            </div>
            <div className="text-2xl font-black text-text-primary">{mistakes.length}</div>
          </Card>
          <Card pad="md">
            <div className="text-[10px] font-bold uppercase tracking-wider text-text-muted mb-1 block">
              Reviewed
            </div>
            <div className="text-2xl font-black text-subject-verbal">{reviewed.size}</div>
          </Card>
          <Card pad="md">
            <div className="text-[10px] font-bold uppercase tracking-wider text-text-muted mb-1 block">
              Remaining
            </div>
            <div className="text-2xl font-black text-subject-boss">
              {mistakes.length - reviewed.size}
            </div>
          </Card>
        </div>

        {filteredMistakes.length === 0 ? (
          <Card tone="default" className="text-center py-12">
            <AlertTriangle size={48} className="mx-auto text-text-muted mb-4" />
            <p className="text-text-muted mb-2">
              {filter === "unresolved"
                ? "No unresolved mistakes. Great job!"
                : filter === "resolved"
                ? "No reviewed mistakes yet."
                : "No mistakes recorded yet."}
            </p>
            <p className="text-[10px] text-text-muted">
              Keep practicing to build your mistake notebook.
            </p>
            <Button variant="primary" onClick={() => navigate("/question-bank")} mt={4}>
              Start Practicing
            </Button>
          </Card>
        ) : (
          <div className="space-y-2">
            {filteredMistakes.map((m) => {
              const q = m.question as any;
              const isReviewed = reviewed.has(m.id);
              return (
                <motion.div
                  key={m.id}
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  className="group flex items-start gap-3 rounded-2xl border px-4 py-3 transition-all cursor-pointer border-border/30 bg-white hover:border-primary/50 hover:shadow-card-hover"
                >
                  <div className="flex items-center justify-between mb-2">
                    <div className="flex items-center gap-2">
                      <span
                        className={`rounded px-1.5 py-0.5 text-[10px] font-bold ${
                          DIFFICULTY_COLORS[q.difficulty] || ""
                        }`}
                      >
                        {q.difficulty}
                      </span>
                      <span className="text-[10px] font-mono text-text-muted">
                        Score: {m.score}/10
                      </span>
                    </div>
                    <div className="flex items-center gap-2">
                      <Button
                        variant={isReviewed ? "outline" : "primary"}
                        size="xs"
                        onClick={() => markReviewed(m.id)}
                      >
                        {isReviewed ? "Reviewed" : "Mark Reviewed"}
                      </Button>
                    </div>
                  </div>
                  <div className="min-w-0 flex-1">
                    <h3 className="text-sm font-semibold text-text-primary truncate">
                      {q.question_title || q.question || "Unknown Question"}
                    </h3>
                    <p className="text-[10px] text-text-muted mt-1">
                      {q.company || "Unknown"} • {q.topic || "General"} • {m.last_attempt}
                    </p>
                    <div className="mt-2 p-2 rounded-lg border border-border bg-surface/30 text-xs text-text-secondary">
                      {m.feedback || "No feedback available."}
                    </div>
                  </div>
                  <div className="flex items-end gap-2">
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => handleRetry(m.id)}
                      className="text-xs font-medium"
                    >
                      <ArrowRight size={14} />
                      Retry
                    </Button>
                  </div>
                </motion.div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}

const TYPE_COLORS: Record<string, string> = {
  coding: "bg-subject-coding/10 text-subject-coding border border-subject-coding/20",
  aptitude: "bg-subject-aptitude/10 text-subject-aptitude border border-subject-aptitude/20",
  behavioral: "bg-subject-reasoning/10 text-subject-reasoning border border-subject-reasoning/20",
  system_design: "bg-subject-interview/10 text-subject-interview border border-subject-interview/20",
  hr: "bg-subject-reasoning/10 text-subject-reasoning border border-subject-reasoning/20",
};