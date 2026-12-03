import { useState, useEffect, useCallback, useRef } from "react";
import { useNavigate } from "react-router-dom";
import { motion, AnimatePresence } from "framer-motion";
import { ArrowLeft, Play, CheckCircle, Clock, Brain, Target, BookOpen, Shield, BarChart3, RefreshCw, Bot, Sparkles, AlertCircle } from "lucide-react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";
import api from "@/services/api";

type CTQuestion = {
  id: string;
  type: string;
  format: string;
  difficulty: string;
  question: string;
  options?: string[];
  objective_id?: string;
};

type CTDiagnosticState = {
  sessionId: string | null;
  skillId: string;
  questions: CTQuestion[];
  currentQuestionIndex: number;
  answers: Record<string, { answer: any; correct: boolean | null; timeSpent: number }>;
  completed: boolean;
  results: any;
  loading: boolean;
  error: string;
  startTime: number | null;
};

export default function CTDiagnosticPage() {
  const navigate = useNavigate();
  const [state, setState] = useState<CTDiagnosticState>({
    sessionId: null,
    skillId: "computational_thinking.understanding_problems",
    questions: [],
    currentQuestionIndex: 0,
    answers: {},
    completed: false,
    results: null,
    loading: true,
    error: "",
    startTime: null,
  });

  const [captainMsg, setCaptainMsg] = useState<string | null>(null);
  const [showCaptain, setShowCaptain] = useState(false);

  // Refs for text inputs/textareas that need to capture values on submit
  const textInputRef = useRef<HTMLTextAreaElement>(null);
  const textInputRef2 = useRef<HTMLInputElement>(null);

  // Initialize: create diagnostic session
  useEffect(() => {
    let cancelled = false;
    const loadToday = async () => {
      try {
        setState((s) => ({ ...s, loading: true }));
        const result = await api.ctDiagnostic.createSession({
          skill_id: state.skillId,
        });
        if (cancelled) return;
        const data = result?.data ?? result ?? {};
        if (data.session_id) {
          setState((s) => ({
            ...s,
            sessionId: data.session_id,
            questions: data.questions || [],
            startTime: Date.now(),
            loading: false,
          }));
        } else {
          setState((s) => ({ ...s, error: "Failed to create diagnostic session", loading: false }));
        }
      } catch (err: any) {
        setState((s) => ({ ...s, error: err.message || "Failed to start diagnostic", loading: false }));
      }
    };

    loadToday();

    return () => { cancelled = true; };
  }, [state.skillId]);

  const currentQuestion = state.questions[state.currentQuestionIndex];
  const progress = state.questions.length > 0
    ? ((state.currentQuestionIndex + 1) / state.questions.length) * 100
    : 0;

  const handleAnswer = useCallback(
    async (answer: any) => {
      const q = currentQuestion;
      if (!q || !state.sessionId) return;

      const start = state.startTime ?? Date.now();
      const timeSpent = Math.max(0, Date.now() - start);

      try {
        setState((s) => ({ ...s, loading: true }));
        const result = await api.ctDiagnostic.submitAnswer(state.sessionId, {
          question_id: q.id,
          answer,
          time_spent_seconds: Math.round(timeSpent / 1000),
          hints_used: 0,
        });
        if (!state.sessionId) return;

        const data = result?.data ?? result ?? {};
        const isCorrect = data.correct ?? false;

        setState((s) => ({
          ...s,
          answers: {
            ...s.answers,
            [q.id]: { answer, correct: isCorrect, timeSpent: Math.round(timeSpent / 1000) },
          },
          currentQuestionIndex: s.currentQuestionIndex + 1,
          startTime: Date.now(),
          loading: false,
        }));

        if (!isCorrect && q.format !== "short_answer") {
          setCaptainMsg("Captain Byte: Not quite. Trace through step by step and try again.");
          setShowCaptain(true);
        }

        if (data.session_status === "completed") {
          await completeSession();
        }
      } catch (err: any) {
        setState((s) => ({ ...s, error: err.message || "Failed to submit answer", loading: false }));
      }
    },
    [currentQuestion, state.sessionId, state.startTime, state.currentQuestionIndex, state.answers]
  );

  let cancelledRef = { current: false };
  useEffect(() => {
    cancelledRef.current = false;
    return () => { cancelledRef.current = true; };
  }, []);

  const completeSession = useCallback(async () => {
    if (!state.sessionId) return;
    try {
      setState((s) => ({ ...s, loading: true }));
      const result = await api.ctDiagnostic.completeSession(state.sessionId);
      if (cancelledRef.current) return;
      const data = result?.data ?? result ?? {};
      setState((s) => ({ ...s, completed: true, results: data, loading: false }));
    } catch (err: any) {
      setState((s) => ({ ...s, error: err.message || "Failed to complete diagnostic", loading: false }));
    }
  }, [state.sessionId]);

  const correctCount = Object.values(state.answers).filter((a) => a.correct).length;
  const accuracy = state.questions.length > 0
    ? Math.round((correctCount / state.questions.length) * 100)
    : 0;

  if (state.loading) {
    return (
      <div className="flex flex-col items-center justify-center min-h-screen">
        <div className="w-10 h-10 rounded-full border-4 border-primary border-t-transparent animate-spin mb-4" />
        <p className="text-sm text-text-muted">Starting diagnostic…</p>
      </div>
    );
  }

  if (state.error) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-canvas">
        <Card interactive={false} className="max-w-md p-8 text-center">
          <div className="text-4xl mb-4">⚠️</div>
          <h3 className="font-bold text-text-primary mb-2">{state.error}</h3>
          <Button variant="outline" onClick={() => navigate("/today")}>Back to Today</Button>
        </Card>
      </div>
    );
  }

  if (state.completed && state.results) {
    const r = state.results;
    return (
      <div className="min-h-screen bg-canvas py-6 px-4 md:px-8">
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          className="max-w-3xl mx-auto"
        >
          <div className="flex items-center justify-between mb-8">
            <div>
              <h1 className="text-2xl font-bold text-text-primary mb-1">CT Diagnostic Complete</h1>
              <p className="text-sm text-text-muted">Computational Thinking — {r.skill_id}</p>
            </div>
            <Button variant="ghost" size="sm" onClick={() => navigate("/today")}>
              <ArrowLeft size={16} className="mr-2" /> Back to Today
            </Button>
          </div>

          <Card tone="bounty" interactive={false} className="mb-6 text-center py-10">
            <div className="text-5xl mb-4">
              {accuracy >= 80 ? "🎯" : accuracy >= 50 ? "📚" : "🌱"}
            </div>
            <h3 className="font-bold text-text-primary text-lg mb-2">Diagnostic Results</h3>
            <div className="grid grid-cols-3 gap-4 mb-6">
              <div className="p-4 rounded-lg bg-surface border border-border">
                <span className="text-xs text-text-muted">Questions</span>
                <div className="text-lg font-bold text-text-primary">{r.total_questions}</div>
              </div>
              <div className="p-4 rounded-lg bg-surface border border-border">
                <span className="text-xs text-text-muted">Correct</span>
                <div className="text-lg font-bold text-emerald-600">{r.correct_count}</div>
              </div>
              <div className="p-4 rounded-lg bg-surface border border-border">
                <span className="text-xs text-text-muted">Accuracy</span>
                <div className="text-lg font-bold text-text-primary">{r.accuracy * 100}%</div>
              </div>
            </div>
            <div className="mb-4">
              <span className="text-xs font-bold text-text-muted uppercase tracking-wider">Student Profile</span>
              <div className="mt-2 p-3 rounded-lg bg-surface border border-border">
                <p className="text-sm text-text-primary">{r.student_profile?.description || "Assessment complete"}</p>
              </div>
            </div>
          </Card>

          {r.misconceptions && r.misconceptions.length > 0 && (
            <div className="mb-6">
              <h3 className="font-bold text-text-primary text-lg mb-4">
                <AlertCircle size={18} className="mr-2 text-brand-coral" /> Misconceptions Detected
              </h3>
              <div className="space-y-3">
                {r.misconceptions.map((m: any) => (
                  <Card key={m.misconception_id} interactive={false} tone="default" className="p-5">
                    <div className="flex items-start justify-between gap-4">
                      <div className="flex-1">
                        <div className="flex items-center gap-2 mb-1">
                          <span className="text-xs font-bold text-brand-coral">
                            {Math.round((m.confidence || 0) * 100)}% confidence
                          </span>
                        </div>
                        <h4 className="font-bold text-text-primary text-base mb-1">{m.name}</h4>
                        <p className="text-sm text-text-muted mb-3">
                          {m.targeted_explanation || "Review this concept and complete the repair activity."}
                        </p>
                        <div className="flex items-center gap-3">
                          <Button
                            variant="outline"
                            size="sm"
                            onClick={() => navigate(`/mistake-notebook?misconception=${m.misconception_id}`)}
                          >
                            <Bot size={12} className="mr-1" /> Start Repair
                          </Button>
                        </div>
                      </div>
                    </div>
                  </Card>
                ))}
              </div>
            </div>
          )}

          {r.next_action && (
            <Card interactive={false} tone="default" className="mb-6 p-6">
              <div className="flex items-start gap-3">
                <Sparkles size={18} className="text-brand-primary shrink-0" />
                <div className="flex-1">
                  <h4 className="font-bold text-text-primary text-base mb-1">Recommended Next Step</h4>
                  <p className="text-sm text-text-muted">{r.next_action.reason || "Continue your learning journey."}</p>
                  <div className="mt-3">
                    <span className="text-[10px] font-mono text-text-muted uppercase tracking-wider">
                      {r.next_action.kind || "practice"}
                    </span>
                  </div>
                </div>
              </div>
              <div className="mt-4 flex justify-end">
                <Button variant="primary" onClick={() => navigate("/today")}>
                  <Play size={14} className="mr-2" /> Continue to Today
                </Button>
              </div>
            </Card>
          )}

          <div className="mt-6 flex justify-center">
            <Button variant="outline" onClick={() => navigate("/ct-diagnostic")}>
              <RefreshCw size={14} className="mr-2" /> Retake Diagnostic
            </Button>
          </div>
        </motion.div>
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
            <div className="w-32 h-2 bg-surface rounded-full overflow-hidden">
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
          {/* Question card */}
          <Card interactive={false} className="mb-6">
            <div className="p-6">
              <div className="flex items-center justify-between mb-4">
                <div>
                  <h3 className="font-bold text-text-primary text-lg">
                    {currentQuestion?.format?.replace(/_/g, " ").toUpperCase() || "Question"}
                  </h3>
                  <p className="text-xs text-text-muted">
                    {currentQuestion?.difficulty || "medium"} · {currentQuestion?.objective_id || ""}
                  </p>
                </div>
                <span className="text-xs font-bold text-text-muted">
                  {currentQuestion?.type || "mcq"}
                </span>
              </div>
              <p className="text-sm text-text-primary leading-relaxed">
                {currentQuestion?.question || "Loading question…"}
              </p>
            </div>
          </Card>

          {/* Answer input */}
          <Card interactive={false} className="mb-6">
            <div className="p-6">
              {currentQuestion?.options && (
                <div className="space-y-3">
                  {currentQuestion.options.map((opt, i) => (
                    <Button
                      key={i}
                      variant="outline"
                      size="sm"
                      onClick={() => handleAnswer(i)}
                      className="w-full text-left justify-start p-4"
                    >
                      <span className="font-medium text-text-primary">{opt}</span>
                    </Button>
                  ))}
                </div>
              )}
              {currentQuestion?.format === "short_answer" && (
                <div className="space-y-3">
                  <textarea
                    ref={textInputRef}
                    className="w-full p-3 rounded-lg border border-border bg-surface focus:ring-2 focus:ring-primary text-sm"
                    rows={4}
                    placeholder="Type your answer here…"
                  />
                  <Button variant="primary" size="sm" onClick={() => handleAnswer(textInputRef.current?.value || "")}>
                    Submit Answer
                  </Button>
                </div>
              )}
              {currentQuestion?.format === "code_ordering" || currentQuestion?.format === "flowchart_interpretation" && (
                <div className="space-y-3">
                  <p className="text-xs text-text-muted">Order the steps (comma-separated numbers):</p>
                  <input
                    ref={textInputRef2}
                    className="w-full p-3 rounded-lg border border-border bg-surface text-sm"
                    placeholder="e.g. 2, 4, 1, 3, 5"
                  />
                  <Button variant="primary" size="sm" onClick={() => handleAnswer(textInputRef2.current?.value || "")}>
                    Submit Order
                  </Button>
                </div>
              )}
              {currentQuestion?.format === "pseudocode_construction" && (
                <div className="space-y-3">
                  <textarea
                    ref={textInputRef}
                    className="w-full p-3 rounded-lg border border-border bg-surface font-mono text-sm"
                    rows={6}
                    placeholder="Write your pseudocode here…"
                  />
                  <Button variant="primary" size="sm" onClick={() => handleAnswer(textInputRef.current?.value || "")}>
                    Submit Pseudocode
                  </Button>
                </div>
              )}
              {currentQuestion?.format === "bug_identification" && (
                <div className="space-y-3">
                  <textarea
                    ref={textInputRef}
                    className="w-full p-3 rounded-lg border border-border bg-surface text-sm"
                    rows={4}
                    placeholder="Describe the bug and the fix…"
                  />
                  <Button variant="primary" size="sm" onClick={() => handleAnswer(textInputRef.current?.value || "")}>
                    Submit Analysis
                  </Button>
                </div>
              )}
              {currentQuestion?.format === "test_case_design" || currentQuestion?.format === "boundary_case_analysis" && (
                <div className="space-y-3">
                  <textarea
                    ref={textInputRef}
                    className="w-full p-3 rounded-lg border border-border bg-surface text-sm"
                    rows={4}
                    placeholder="List your test cases…"
                  />
                  <Button variant="primary" size="sm" onClick={() => handleAnswer(textInputRef.current?.value || "")}>
                    Submit Test Cases
                  </Button>
                </div>
              )}
              {currentQuestion?.format === "algorithm_comparison" || currentQuestion?.format === "unfamiliar_problem_solving" && (
                <div className="space-y-3">
                  <textarea
                    ref={textInputRef}
                    className="w-full p-3 rounded-lg border border-border bg-surface text-sm"
                    rows={6}
                    placeholder="Describe your approach…"
                  />
                  <Button variant="primary" size="sm" onClick={() => handleAnswer(textInputRef.current?.value || "")}>
                    Submit Solution
                  </Button>
                </div>
              )}
              {!currentQuestion?.options &&
                !["short_answer", "code_ordering", "flowchart_interpretation", "pseudocode_construction", "bug_identification", "test_case_design", "boundary_case_analysis", "algorithm_comparison", "unfamiliar_problem_solving"].includes(currentQuestion?.format || "") && (
                <div className="space-y-3">
                  <p className="text-xs text-text-muted">Enter your answer:</p>
                  <input
                    ref={textInputRef2}
                    className="w-full p-3 rounded-lg border border-border bg-surface text-sm"
                    placeholder="Type your answer…"
                  />
                  <Button variant="primary" size="sm" onClick={() => handleAnswer(textInputRef2.current?.value || "")}>
                    Submit Answer
                  </Button>
                </div>
              )}
            </div>
          </Card>

          {showCaptain && captainMsg && (
            <Card interactive={false} tone="default" className="mb-6 p-4 border border-brand-primary/20 bg-brand-bg/50">
              <div className="flex items-start gap-3">
                <Bot size={16} className="text-brand-primary shrink-0 mt-0.5" />
                <p className="text-sm text-text-primary">{captainMsg}</p>
              </div>
            </Card>
          )}

          <div className="flex justify-end mt-6">
            <Button variant="outline" size="sm" onClick={() => navigate("/today")} disabled={state.currentQuestionIndex === 0}>
              Skip Diagnostic
            </Button>
          </div>
        </motion.div>
      </div>
    </div>
  );
}
