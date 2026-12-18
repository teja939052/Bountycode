/**
 * Assessment Workspace - Session 2
 * 
 * Server-owned assessment sessions with question navigation, timers,
 * mark for review, answer persistence, and resume behavior.
 */

import { useCallback, useEffect, useRef, useState } from "react";
import { Clock, XCircle, CheckCircle, ArrowLeft, ArrowRight, BookOpen, Flag, Target, Shield, Play } from "lucide-react";
import api from "@/services/api";
import { Button } from "@/design-system/Button";
import { Card } from "@/design-system/Card";
import useReducedMotion from "@/hooks/useReducedMotion";
import CodingWorkspace from "./CodingWorkspace";

interface AssessmentQuestion {
  id: string;
  question: string;
  options?: string[];
  type: "mcq" | "coding" | "sql" | "numeric" | "short-answer";
  subject: string;
  difficulty: string;
  points: number;
  title?: string;
  description?: string;
  constraints?: string[] | string;
  timeLimitSeconds?: number;
  starterCode?: string | Record<string, string>;
  function_name?: string;
  language?: string;
  canonicalSkillId?: string;
  hints?: Array<{ level: number; text: string }>;
  maxAttempts?: number;
  examples?: Array<{ input?: string; output?: string; expected?: string }>;
  testCases?: Array<{ input: string; expected: string }>;
}

interface AssessmentConfig {
  sessionId: string;
  title: string;
  company?: string;
  totalTimeMinutes: number;
  sections: Array<{ id: string; name: string; questionCount: number; timeMinutes: number }>;
  questions: AssessmentQuestion[];
  allowReview: boolean;
  allowResume: boolean;
}

interface AssessmentState {
  currentQuestionIndex: number;
  answers: Record<string, any>;
  flagged: Set<string>;
  timeRemaining: number;
  currentSection: string;
  startedAt: number;
  submitted: boolean;
}

const SUPPORTED_LANGUAGES = ["python", "c", "cpp", "java"] as const;

function questionLanguage(question: AssessmentQuestion) {
  if (question.language && SUPPORTED_LANGUAGES.includes(question.language as (typeof SUPPORTED_LANGUAGES)[number])) {
    return question.language;
  }
  if (question.starterCode && typeof question.starterCode === "object") {
    const available = Object.keys(question.starterCode);
    const match = SUPPORTED_LANGUAGES.find((language) => available.includes(language));
    if (match) return match;
  }
  return "python";
}

function starterForLanguage(question: AssessmentQuestion, language: string) {
  if (typeof question.starterCode === "string") return question.starterCode;
  return question.starterCode?.[language] || question.starterCode?.python || "";
}

function publicCases(question: AssessmentQuestion) {
  return (question.testCases || question.examples || []).map((example: any) => ({
    input: String(example.input ?? ""),
    expected: String(example.expected ?? example.output ?? ""),
  }));
}

export default function AssessmentWorkspace({
  config,
  onComplete,
}: {
  config: AssessmentConfig;
  onComplete: (results: any) => void;
}) {
  const [state, setState] = useState<AssessmentState>({
    currentQuestionIndex: 0,
    answers: {},
    flagged: new Set<string>(),
    timeRemaining: config.totalTimeMinutes * 60,
    currentSection: config.sections[0]?.id || "",
    startedAt: Date.now(),
    submitted: false,
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [showResults, setShowResults] = useState(false);
  const [assessmentResults, setAssessmentResults] = useState<any>(null);
  const timerRef = useRef<number | null>(null);

  useEffect(() => {
    if (state.submitted || showResults) return;
    timerRef.current = window.setInterval(() => {
      setState((prev) => {
        if (prev.timeRemaining <= 0) return prev;
        return { ...prev, timeRemaining: prev.timeRemaining - 1 };
      });
    }, 1000);
    return () => {
      if (timerRef.current) clearInterval(timerRef.current);
    };
  }, [state.submitted, showResults]);

  const currentQuestion = config.questions[state.currentQuestionIndex];
  const totalQuestions = config.questions.length;
  const answeredCount = Object.keys(state.answers).length;
  const flaggedCount = state.flagged.size;

  const formatTime = (seconds: number) => {
    const m = Math.floor(seconds / 60);
    const s = seconds % 60;
    return m + ":" + s.toString().padStart(2, "0");
  };

  const handleAnswerChange = useCallback(
    (questionId: string, answer: any) => {
      setState((prev) => ({
        ...prev,
        answers: { ...prev.answers, [questionId]: answer },
      }));
    },
    []
  );

  const handleFlag = useCallback((questionId: string) => {
    setState((prev) => {
      const newFlagged = new Set(prev.flagged);
      if (newFlagged.has(questionId)) newFlagged.delete(questionId);
      else newFlagged.add(questionId);
      return { ...prev, flagged: newFlagged };
    });
  }, []);

  const handleNext = useCallback(() => {
    setState((prev) => ({
      ...prev,
      currentQuestionIndex: Math.min(prev.currentQuestionIndex + 1, totalQuestions - 1),
    }));
  }, [totalQuestions]);

  const handlePrev = useCallback(() => {
    setState((prev) => ({
      ...prev,
      currentQuestionIndex: Math.max(prev.currentQuestionIndex - 1, 0),
    }));
  }, []);

  const handleSubmitAssessment = useCallback(async () => {
    setLoading(true);
    try {
      const data = await api.companyMocks.complete(config.sessionId);
      setAssessmentResults(data);
      setShowResults(true);
      onComplete?.(data);
    } catch (err: any) {
      setError(err.message || "Failed to submit assessment");
    } finally {
      setLoading(false);
    }
  }, [config.sessionId, onComplete]);

  const progress = totalQuestions > 0 ? (answeredCount / totalQuestions) * 100 : 0;

  if (showResults && assessmentResults) {
    return (
      <div className="min-h-screen bg-canvas py-6 px-4 md:px-8">
        <div className="max-w-2xl mx-auto">
          <div className="text-center mb-10">
            <div className="flex h-24 w-24 items-center justify-center rounded-full bg-brand-primary/10 text-brand-primary mx-auto mb-6">
              <CheckCircle size={48} />
            </div>
            <h1 className="text-3xl font-bold text-text-primary mb-2">Assessment Complete</h1>
            <p className="text-brand-muted">{config.title}</p>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
            <div className="p-6 rounded-3xl border border-brand-primary/10 bg-brand-bg">
              <div className="text-xs font-bold text-text-muted uppercase tracking-wider">Total Score</div>
              <div className="text-4xl font-bold text-text-primary mt-2">{assessmentResults.total_score}</div>
            </div>
            <div className="p-6 rounded-3xl border border-brand-primary/10 bg-brand-bg">
              <div className="text-xs font-bold text-text-muted uppercase tracking-wider">Passing Score</div>
              <div className="text-4xl font-bold text-text-primary mt-2">{assessmentResults.passing_score}</div>
            </div>
            <div className="p-6 rounded-3xl border border-brand-primary/10 bg-brand-bg">
              <div className="text-xs font-bold text-text-muted uppercase tracking-wider">Time Taken</div>
              <div className="text-4xl font-bold text-text-primary mt-2">{formatTime(assessmentResults.time_spent_seconds ?? 0)}</div>
            </div>
          </div>
          <div className="mt-8 flex gap-3">
            <Button variant="outline" size="sm" onClick={() => window.location.reload()}>
              <ArrowRight size={14} className="mr-2 rotate-180" />
              Retake Assessment
            </Button>
            <Button variant="primary" size="sm">
              <ArrowRight size={14} className="ml-2" />
              View Progress
            </Button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-canvas py-4 px-4 md:px-8">
      <div className="max-w-5xl mx-auto">
        <div className="flex items-center justify-between mb-6">
          <div>
            <div className="text-xs font-bold text-text-muted uppercase tracking-wider">{config.title}</div>
            <h2 className="text-lg font-bold text-text-primary">{config.company || "Practice Assessment"}</h2>
          </div>
          <div className="flex items-center gap-3">
            <div className="text-right">
              <div className="text-xs font-bold text-text-muted">Time Left</div>
              <div className={`font-mono text-lg font-bold ${state.timeRemaining < 60 ? "text-brand-coral" : "text-brand-secondary"}`}>
                {formatTime(state.timeRemaining)}
              </div>
            </div>
            <Shield size={16} className="text-brand-secondary" />
            <span className="text-xs font-bold text-brand-secondary">Server-owned session</span>
          </div>
        </div>
        {error && (
          <div className="mb-4 p-3 rounded-xl border border-brand-coral/20 bg-brand-coral-pale text-sm text-brand-coral">
            {error}
          </div>
        )}
        <div className="h-2 bg-surface rounded-full overflow-hidden mb-6">
          <div className={`h-full bg-primary transition-all duration-700 ease-out`} style={{ width: progress + "%" }} />
        </div>
        <div className="flex flex-col lg:flex-row gap-6 h-[70vh]">
          <div className="lg:w-1/4 flex flex-col gap-3">
            <div className="p-3 rounded-2xl border border-brand-primary/10 bg-white shadow-soft">
              <div className="flex items-center justify-between mb-4">
                <h3 className="font-bold text-text-primary text-sm">Question Palette</h3>
                <span className="text-[10px] font-bold text-brand-muted">{answeredCount}/{totalQuestions}</span>
              </div>
              <div className="grid grid-cols-6 gap-1">
                {config.questions.map((q, i) => {
                  const isAnswered = state.answers[q.id] !== undefined;
                  const isFlagged = state.flagged.has(q.id);
                  const isCurrent = i === state.currentQuestionIndex;
                  return (
                    <button
                      key={q.id}
                      onClick={() => setState((prev) => ({ ...prev, currentQuestionIndex: i }))}
                      className={`aspect-square rounded-lg border text-xs font-medium transition-all ${
                        isCurrent
                          ? "bg-brand-primary text-white border-brand-primary"
                          : isAnswered
                          ? "bg-emerald-50 border-emerald-200 text-emerald-700"
                          : isFlagged
                          ? "bg-brand-coral-pale border-brand-coral/20 text-brand-coral"
                          : "bg-brand-bg border-brand-primary/10 text-brand-muted"
                      }`}
                    >
                      {i + 1}
                      {isFlagged && <span className="absolute top-1 right-1 w-2 h-2 rounded-full bg-brand-coral" />}
                    </button>
                  );
                })}
              </div>
            </div>
            <div className="p-3 rounded-2xl border border-brand-primary/10 bg-white shadow-soft">
              <h3 className="font-bold text-text-primary text-sm mb-3">Current Section</h3>
              <div className="space-y-2">
                {config.sections.map((s) => (
                  <div key={s.id} className={`flex items-center gap-2 p-2 rounded-lg ${state.currentSection === s.id ? "bg-brand-primary/10 border-brand-primary/20" : "bg-brand-bg border border-brand-primary/5"}`}>
                    <span className={`text-[10px] font-bold ${state.currentSection === s.id ? "text-brand-primary" : "text-brand-muted"}`}>
                      {s.name}
                    </span>
                    <span className="text-[10px] text-brand-muted ml-auto">{s.questionCount} Q</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
          <div className="lg:w-3/4 flex flex-col h-full">
            <div className="flex items-center justify-between mb-4">
              <div>
                <div className="text-xs font-bold text-text-muted uppercase tracking-wider">
                  Question {state.currentQuestionIndex + 1} of {totalQuestions}
                </div>
                <h3 className="font-bold text-text-primary text-lg">{currentQuestion?.question || "Loading question\u2026"}</h3>
              </div>
              <div className="flex items-center gap-2">
                <button
                  onClick={() => handleFlag(currentQuestion?.id || "")}
                  className={`p-2 rounded-lg transition-colors ${
                    state.flagged.has(currentQuestion?.id || "")
                      ? "bg-brand-coral-pale text-brand-coral"
                      : "bg-brand-bg text-brand-muted border border-brand-primary/10 hover:bg-brand-bg hover:text-text-primary"
                  }`}
                >
                  <Flag size={16} />
                </button>
                <button
                  onClick={handlePrev}
                  disabled={state.currentQuestionIndex === 0}
                  className="p-2 rounded-lg text-brand-muted border border-brand-primary/10 bg-brand-bg hover:text-text-primary disabled:opacity-50"
                >
                  <ArrowLeft size={14} />
                </button>
                <button
                  onClick={handleNext}
                  disabled={state.currentQuestionIndex >= totalQuestions - 1}
                  className="p-2 rounded-lg text-brand-primary border border-brand-primary/10 bg-brand-bg hover:bg-brand-primary/50 disabled:opacity-50"
                >
                  <ArrowRight size={14} />
                </button>
              </div>
            </div>
            <div className="flex-1 overflow-y-auto p-6 bg-white rounded-2xl border border-brand-primary/10 shadow-soft-lg">
              {currentQuestion && (
                <div className="prose-sm text-text-primary whitespace-pre-line mb-6">
                  {currentQuestion.question}
                </div>
              )}
              <div className="rounded-2xl border border-brand-primary/10 bg-brand-bg p-6">
                <div className="text-xs font-bold text-text-muted uppercase tracking-wider mb-3">Answer</div>
                {currentQuestion?.type === "mcq" && currentQuestion.options && (
                  <div className="space-y-2">
                    {currentQuestion.options.map((opt, i) => (
                      <button
                        key={i}
                        onClick={() => handleAnswerChange(currentQuestion.id, i)}
                        className={`w-full text-left p-3 rounded-xl border transition-colors ${
                          state.answers[currentQuestion.id] === i
                            ? "border-emerald-200 bg-emerald-50 text-emerald-700"
                            : "border-brand-primary/10 bg-brand-bg hover:border-brand-primary/30"
                        }`}
                      >
                        {String.fromCharCode(65 + i)}. {opt}
                      </button>
                    ))}
                  </div>
                )}
                  {currentQuestion?.type === "coding" && (
                    <CodingWorkspace
                      configuration={{
                        questionId: currentQuestion.id,
                        draftId: `${config.sessionId}:${currentQuestion.id}`,
                        starterCode: starterForLanguage(currentQuestion, questionLanguage(currentQuestion)),
                        language: questionLanguage(currentQuestion),
                        lockLanguage: true,
                        testCases: publicCases(currentQuestion),
                        problemTitle: currentQuestion.title || "Assessment coding question",
                        problemStatement: currentQuestion.description || currentQuestion.question,
                        constraints: Array.isArray(currentQuestion.constraints)
                          ? currentQuestion.constraints
                          : currentQuestion.constraints ? [currentQuestion.constraints] : [],
                        examples: (currentQuestion.examples || []).map((example: any) => ({
                          input: String(example.input ?? ""),
                          output: String(example.output ?? example.expected ?? ""),
                        })),
                        functionName: currentQuestion.function_name,
                        canonicalSkillId: currentQuestion.canonicalSkillId,
                        hints: currentQuestion.hints || [],
                        maxAttempts: currentQuestion.maxAttempts,
                      }}
                      studentState={{ attempts: 0, hintsUsed: 0, timeSpentSeconds: 0 }}
                      onSubmit={(result) => handleAnswerChange(currentQuestion.id, result.code)}
                      onVerifiedSubmit={async ({ code, language }) => {
                        const response = await api.companyMocks.submitAnswer(config.sessionId, {
                          question_id: currentQuestion.id,
                          code,
                          language,
                        });
                        handleAnswerChange(currentQuestion.id, code);
                        return {
                          score: response.score,
                          passed: response.is_correct,
                          results: [],
                        };
                      }}
                      onHint={() => undefined}
                      onComplete={() => undefined}
                    />
                  )}
                  {currentQuestion?.type === "numeric" && (
                    <input
                      type="text"
                      className="w-full p-3 rounded-xl border border-brand-primary/15 bg-brand-bg focus:outline-none focus:border-brand-primary text-sm"
                      value={state.answers[currentQuestion.id] || ""}
                      onChange={(e) => handleAnswerChange(currentQuestion.id, e.target.value)}
                    />
                  )}
                </div>
              </div>
              <div className="border-t border-brand-primary/10 bg-white px-4 py-3">
                <div className="flex items-center justify-between">
                  <Button variant="outline" size="sm" disabled={state.currentQuestionIndex === 0 || loading} onClick={handlePrev}>
                    <ArrowLeft size={14} className="mr-2" />
                    Previous
                  </Button>
                  <div className="text-xs font-bold text-brand-muted">
                    {answeredCount}/{totalQuestions} answered \u2022 {flaggedCount} flagged
                  </div>
                  <div className="flex items-center gap-2">
                    <Button variant="outline" size="sm" onClick={() => handleFlag(currentQuestion?.id || "")}>
                      <Flag size={14} />
                      {state.flagged.has(currentQuestion?.id || "") ? "Unflag" : "Flag"}
                    </Button>
                    <Button
                      variant="primary"
                      size="sm"
                      disabled={loading || state.submitted}
                      onClick={handleSubmitAssessment}
                    >
                      {loading ? (
                        <span className="flex items-center gap-2">
                          <div className="h-3 w-3 animate-spin rounded-full border-2 border-white/50 border-t-white"></div>
                          <span className="text-xs">Submitting...</span>
                        </span>
                      ) : (
                        <>
                          <Shield size={14} className="mr-2" />
                          Submit Assessment
                        </>
                      )}
                    </Button>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
  );
}
