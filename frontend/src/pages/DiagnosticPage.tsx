import { useState, useEffect, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import { motion, AnimatePresence } from "framer-motion";
import {
  ArrowLeft, Play, CheckCircle, Clock, Brain, Target,
  BookOpen, Shield, BarChart3, RefreshCw
} from "lucide-react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";
import api from "@/services/api";

export default function DiagnosticPage() {
  const navigate = useNavigate();
  const [state, setState] = useState<{
    currentQuestionIndex: number;
    questions: any[];
    answers: Record<string, any>;
    startTime: number | null;
    completed: boolean;
    results: any[];
  }>({
    currentQuestionIndex: 0,
    questions: [],
    answers: {},
    startTime: null,
    completed: false,
    results: [],
  });
  const [skills, setSkills] = useState<Record<string, { score: number; mastery_level: string }>>({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;
    const init = async () => {
      try {
        setLoading(true);
        const result = await api.adaptive.getSkillAssessment();
        if (cancelled) return;
        const data = result?.data ?? result ?? {};
        const skillMap = data.skills ?? {};
        setSkills(skillMap);

        const questions = Object.entries(skillMap).map(([skillId, info]: [string, any], idx) => ({
          id: `q_${idx}`,
          skill_id: skillId,
          skill_name: info.name || skillId.replace(/_/g, " ").replace(/\b\w/g, (l) => l.toUpperCase()),
          domain: info.domain || "general",
          current_score: info.score ?? 0,
          question_type: "multiple_choice",
          prompt: `Assess your knowledge of ${info.name || skillId}`,
        }));
        setState((s) => ({ ...s, questions, startTime: Date.now() }));
      } catch (err) {
        setError("Failed to load assessment");
      } finally {
        if (!cancelled) setLoading(false);
      }
    };
    init();
    return () => { cancelled = true; };
  }, []);

  const currentQuestion = state.questions[state.currentQuestionIndex];
  const progress = state.questions.length > 0
    ? ((state.currentQuestionIndex + 1) / state.questions.length) * 100
    : 0;

  const handleAnswer = useCallback(
    async (answer: any) => {
      const q = currentQuestion;
      if (!q) return;

      const newAnswers = { ...state.answers, [q.id]: answer };
      const newResults = [
        ...state.results,
        {
          question_id: q.id,
          skill_id: q.skill_id,
          question: q.prompt,
          answer,
          correct: answer.correct ?? true,
          confidence: answer.confidence || 0.5,
          time_spent: state.startTime ? Date.now() - state.startTime : 0,
        },
      ];

      setState((s) => ({
        ...s,
        answers: newAnswers,
        results: newResults,
        startTime: Date.now(),
      }));

      if (state.currentQuestionIndex + 1 < state.questions.length) {
        setState((s) => ({ ...s, currentQuestionIndex: s.currentQuestionIndex + 1 }));
      } else {
        await completeAssessment(newResults);
      }
    },
    [currentQuestion, state.currentQuestionIndex, state.answers, state.results, state.startTime]
  );

  const completeAssessment = useCallback(async (results: any[]) => {
    try {
      setLoading(true);
      await api.adaptive.recordActivity({
        activity_type: "diagnostic_complete",
        results,
        total_questions: results.length,
        correct_count: results.filter((r) => r.correct).length,
      });

      const result = await api.adaptive.getSkillAssessment();
      const data = result?.data ?? result ?? {};
      setSkills(data.skills ?? {});

      setState((s) => ({ ...s, completed: true }));
    } catch (err) {
      setError("Failed to complete assessment");
    } finally {
      setLoading(false);
    }
  }, []);

  const correctCount = state.results.filter((r) => r.correct).length;
  const accuracy = state.results.length > 0
    ? Math.round((correctCount / state.results.length) * 100)
    : 0;

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center min-h-screen">
        <div className="w-10 h-10 rounded-full border-4 border-primary border-t-transparent rounded-full animate-spin mb-4" />
        <p className="text-sm text-text-muted">Loading assessment…</p>
      </div>
    );
  }

  if (state.completed) {
    return (
      <div className="min-h-screen bg-canvas">
        <header className="px-6 py-4 border-b border-border bg-canvas/95 backdrop-blur sticky top-0 z-20">
          <div className="flex items-center justify-between">
            <Button variant="ghost" size="sm" onClick={() => navigate("/today")}>
              <ArrowLeft size={16} className="mr-2" /> Back to Today
            </Button>
          </div>
        </header>
        <div className="px-6 py-8 max-w-2xl mx-auto">
          <Card tone="bounty" interactive={false} className="text-center py-12">
            <div className="text-5xl mb-4">🎯</div>
            <h3 className="font-bold text-text-primary text-lg mb-2">Diagnostic Complete!</h3>
            <p className="text-sm text-text-secondary mb-6">
              You've assessed {state.results.length} skills. Your personalized
              roadmap has been updated based on your results.
            </p>
            <div className="grid grid-cols-3 gap-4 mb-8">
              <div className="p-4 rounded-lg bg-surface border border-border">
                <span className="text-xs text-text-muted">Questions</span>
                <div className="text-lg font-bold text-text-primary">{state.results.length}</div>
              </div>
              <div className="p-4 rounded-lg bg-surface border border-border">
                <span className="text-xs text-text-muted">Correct</span>
                <div className="text-lg font-bold text-emerald-600">{correctCount}</div>
              </div>
              <div className="p-4 rounded-lg bg-surface border border-border">
                <span className="text-xs text-text-muted">Accuracy</span>
                <div className="text-lg font-bold text-text-primary">{accuracy}%</div>
              </div>
            </div>
            <Button variant="primary" onClick={() => navigate("/today")} className="w-full">
              Start Your Personalized Journey
            </Button>
          </Card>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-canvas">
      <header className="px-6 py-4 border-b border-border bg-canvas/95 backdrop-blur sticky top-0 z-20">
        <div className="flex items-center justify-between">
          <Button variant="ghost" size="sm" onClick={() => navigate("/today")}>
            <ArrowLeft size={16} className="mr-2" /> Back to Today
          </Button>
          <div className="flex items-center gap-4">
            <span className="text-xs font-mono text-text-muted">
              Question {state.currentQuestionIndex + 1} of {state.questions.length}
            </span>
            <div className="w-24 h-2 bg-surface rounded-full overflow-hidden">
              <div className={`h-full bg-primary transition-all duration-300`} style={{ width: `${progress}%` }} />
            </div>
          </div>
        </div>
      </header>

      <div className="px-6 py-8 max-w-lg mx-auto">
        <motion.div
          initial={{ opacity: 0, x: 20 }}
          animate={{ opacity: 1, x: 0 }}
          exit={{ opacity: 0, x: -20 }}
        >
          <Card interactive={false} className="mb-6">
            <div className="p-6">
              <div className="flex items-center justify-between">
                <div>
                  <h3 className="font-bold text-text-primary text-lg">
                    {currentQuestion?.skill_name || "Assessment Question"}
                  </h3>
                  <p className="text-xs text-text-muted">{currentQuestion?.domain || "General"}</p>
                </div>
                <span className="text-xs font-bold text-text-muted">
                  Current: {currentQuestion?.current_score ?? 0}%
                </span>
              </div>
              <p className="text-sm text-text-secondary mt-4">
                {currentQuestion?.prompt || "Evaluate your knowledge of this skill."}
              </p>
            </div>
          </Card>

          <Card interactive={false} className="mb-6">
            <div className="p-6">
              <p className="text-xs font-bold text-text-muted mb-4 uppercase tracking-wider">
                Select your confidence level
              </p>
              <div className="space-y-3">
                {[
                  { label: "I don't know this", value: false, confidence: 0.1 },
                  { label: "I've heard of it", value: false, confidence: 0.3 },
                  { label: "I understand the basics", value: true, confidence: 0.6 },
                  { label: "I'm confident in this", value: true, confidence: 0.8 },
                  { label: "I've mastered this", value: true, confidence: 1.0 },
                ].map((opt) => (
                  <Button
                    key={opt.label}
                    variant="outline"
                    size="sm"
                    onClick={() =>
                      handleAnswer({ correct: opt.value, confidence: opt.confidence })
                    }
                    className="w-full text-left justify-start p-4"
                  >
                    <span className="font-medium text-text-primary">{opt.label}</span>
                  </Button>
                ))}
              </div>
            </div>
          </Card>

          <div className="flex justify-end mt-6">
            <Button
              variant="outline"
              size="sm"
              onClick={() => navigate("/today")}
              disabled={state.currentQuestionIndex === 0}
            >
              Skip Assessment
            </Button>
          </div>
        </motion.div>
      </div>
    </div>
  );
}
