import { useState, useCallback, useRef } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Link, useNavigate } from "react-router-dom";
import api from "@/services/api";
import { Card } from "@/components/design-system/Card";
import { Button } from "@/components/design-system/Button";
import { QuestionRenderer } from "@/components/QuestionRenderer";
import { useAuthStore } from "@/store/authStore";
import { QuestionItem } from "@/services/api/types";
import { ChevronDown, Clock, BookOpen, ExternalLink, ArrowRight, CheckCircle, XCircle, RotateCcw, AlertCircle } from "lucide-react";

const DIFFICULTY_COLORS: Record<string, string> = {
  easy: "bg-subject-verbal/10 text-subject-verbal border border-subject-verbal/20",
  medium: "bg-subject-aptitude/10 text-subject-aptitude border border-subject-aptitude/20",
  hard: "bg-subject-boss/10 text-subject-boss border border-subject-boss/20",
  expert: "bg-subject-interview/10 text-subject-interview border border-subject-interview/20",
};

const MOCK_TEMPLATES = [
  { id: "full-stack-coding", label: "Full-Stack Coding Mock", icon: <ArrowRight size={12} />, questions: 5, minutes: 60 },
  { id: "aptitude-quick", label: "Aptitude Quick Test", icon: <Clock size={12} />, questions: 10, minutes: 20 },
  { id: "sql-practitioner", label: "SQL Practitioner", icon: <BookOpen size={12} />, questions: 8, minutes: 30 },
  { id: "reasoning-challenge", label: "Reasoning Challenge", icon: <ArrowRight size={12} />, questions: 6, minutes: 25 },
];

export default function MockArena() {
  const { user } = useAuthStore();
  const navigate = useNavigate();
  const [selectedMock, setSelectedMock] = useState<string | null>(null);
  const [session, setSession] = useState<{ id: string; questions: QuestionItem[]; timeLimitSeconds: number } | null>(null);
  const [currentQuestionIndex, setCurrentQuestionIndex] = useState(0);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [submitted, setSubmitted] = useState<string[]>([]);
  const [feedback, setFeedback] = useState<Record<string, { score: number; feedback: string }>>({});
  const [showResults, setShowResults] = useState(false);
  const [timerActive, setTimerActive] = useState(false);
  const [timerSeconds, setTimerSeconds] = useState(0);
  const timerRef = useRef<number | null>(null);
  const [loading, setLoading] = useState(false);
  const [sessionError, setSessionError] = useState<string | null>(null);

  const currentQuestion = session?.questions[currentQuestionIndex];
  const totalQuestions = session?.questions.length ?? 0;
  const answeredCount = Object.keys(answers).length;
  const submittedCount = submitted.length;

  const formatTime = (seconds: number) => {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins}:${secs.toString().padStart(2, "0")}`;
  };

  const startMock = async (mockId: string) => {
    setLoading(true);
    setSessionError(null);
    try {
      const response = await api.questions.startAssessment(mockId);
      const { sessionId, questions, timeLimitSeconds } = response;
      setSession({ id: sessionId, questions: questions as QuestionItem[], timeLimitSeconds });
      setCurrentQuestionIndex(0);
      setAnswers({});
      setSubmitted([]);
      setFeedback({});
      setShowResults(false);
      setTimerSeconds(timeLimitSeconds);
      setTimerActive(true);
      timerRef.current = window.setInterval(() => {
        setTimerSeconds((prev) => {
          if (prev <= 1) {
            if (timerRef.current) window.clearInterval(timerRef.current);
            setTimerActive(false);
            return 0;
          }
          return prev - 1;
        });
      }, 1000);
    } catch (err: any) {
      setSessionError(err.message || "Failed to start assessment");
    } finally {
      setLoading(false);
    }
  };

  const handleAnswer = (questionId: string, answer: string) => {
    setAnswers((prev) => ({ ...prev, [questionId]: answer }));
  };

  const submitQuestion = async (questionId: string, answer: string) => {
    if (submitted.includes(questionId)) return;
    try {
      const result = await api.submitQuestionAnswer(questionId, answer, session?.id);
      setFeedback((prev) => ({ ...prev, [questionId]: result }));
      setSubmitted((prev) => [...prev, questionId]);
    } catch (err) {
      console.error(err);
    }
  };

  const goToQuestion = (index: number) => {
    setCurrentQuestionIndex(index);
  };

  const calculateScore = () => {
    const maxScore = totalQuestions * 10;
    if (maxScore === 0) return 0;
    const total = Object.values(feedback).reduce((sum, f) => sum + f.score, 0);
    return Math.round((total / maxScore) * 100);
  };

  const submitAssessment = async () => {
    setLoading(true);
    try {
      await api.submitAssessment(session!.id, answers);
      setShowResults(true);
    } catch (err: any) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  if (loading && !selectedMock) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary" />
      </div>
    );
  }

  if (!selectedMock) {
    return (
      <div className="page-surface min-h-screen py-6 px-3 sm:px-4">
        <div className="mx-auto max-w-4xl">
          <div className="mb-8">
            <div className="inline-flex items-center gap-2 rounded-full border border-primary/20 bg-primary/10 px-3 py-1 text-[10px] font-mono uppercase tracking-[0.28em] text-primary">
              <Clock size={10} />
              Mock Arena
            </div>
            <h1 className="mt-2 text-3xl font-black tracking-tight text-text md:text-4xl">
              Timed Assessments
            </h1>
            <p className="mt-2 max-w-xl text-sm leading-6 text-text-secondary">
              Simulate real placement assessments with timed mock tests.
              Build speed, accuracy, and exam temperament under pressure.
            </p>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {MOCK_TEMPLATES.map((mock) => (
              <Card
                key={mock.id}
                tone="coding"
                interactive
                onClick={() => startMock(mock.id)}
                className="group cursor-pointer"
              >
                <div className="p-5">
                  <div className="flex items-center justify-between mb-3">
                    <div className="flex items-center gap-2">
                      {mock.icon}
                      <span className="text-[10px] font-bold uppercase tracking-wider text-text-muted">
                        Mock Test
                      </span>
                    </div>
                    <span className="rounded-full bg-primary/10 px-2 py-0.5 text-[10px] font-bold text-primary">
                      {mock.minutes} min
                    </span>
                  </div>
                  <h3 className="text-lg font-black text-text-primary mb-1">{mock.label}</h3>
                  <p className="text-xs text-text-muted">
                    {mock.questions} questions • Timed assessment
                  </p>
                </div>
              </Card>
            ))}
          </div>
        </div>
      </div>
    );
  }

  if (showResults) {
    const score = calculateScore();
    return (
      <div className="page-surface min-h-screen py-6 px-3 sm:px-4">
        <div className="mx-auto max-w-3xl">
          <div className="flex items-center justify-between mb-6">
            <Button variant="outline" asChild>
              <Link to="/practice-arena">Back to Practice Arena</Link>
            </Button>
          </div>
          <Card tone="coding">
            <div className="p-6">
              <div className="flex items-center justify-between mb-6">
                <div>
                  <h2 className="text-2xl font-black text-text-primary">Results</h2>
                  <p className="text-sm text-text-muted">{selectedMock}</p>
                </div>
                <div className="text-center">
                  <div className="text-4xl font-black text-text-primary">{score}%</div>
                  <div className="text-xs text-text-muted">Score</div>
                </div>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div className="p-4 rounded-xl border border-border bg-white">
                  <div className="text-[10px] font-bold uppercase tracking-wider text-text-muted">Questions Attempted</div>
                  <div className="text-2xl font-black text-text-primary">{answeredCount}/{totalQuestions}</div>
                </div>
                <div className="p-4 rounded-xl border border-border bg-white">
                  <div className="text-[10px] font-bold uppercase tracking-wider text-text-muted">Correct Answers</div>
                  <div className="text-2xl font-black text-subject-verbal">{Object.keys(feedback).filter((qid) => feedback[qid].score >= 8).length}</div>
                </div>
                <div className="p-4 rounded-xl border border-border bg-white">
                  <div className="text-[10px] font-bold uppercase tracking-wider text-text-muted">Time Remaining</div>
                  <div className="text-2xl font-black text-text-primary">{formatTime(timerSeconds)}</div>
                </div>
              </div>
              <div className="mt-6 space-y-4">
                <h3 className="text-sm font-bold text-text-primary uppercase tracking-wider">Question Review</h3>
                <div className="space-y-2">
                  {session?.questions.map((q) => {
                    const fb = feedback[q.id];
                    return (
                      <Card key={q.id} pad="sm">
                        <div className="flex items-center justify-between mb-2">
                          <span className="text-[10px] font-bold text-text-muted">{q.question_title || q.question}</span>
                          <span className={`text-[10px] font-bold ${fb && fb.score >= 8 ? "text-subject-verbal" : "text-subject-boss"}`}>
                            {fb ? `${fb.score}/10` : "—"}
                          </span>
                        </div>
                        <div className="text-xs text-text-secondary">
                          {fb?.feedback || "No answer submitted"}
                        </div>
                      </Card>
                    );
                  })}
                </div>
              </div>
              <Button variant="primary" onClick={() => setShowResults(false)} className="w-full">
                Review Again
              </Button>
            </div>
          </Card>
        </div>
      </div>
    );
  }

  return (
    <div className="page-surface min-h-screen py-6 px-3 sm:px-4">
      <div className="mx-auto max-w-4xl">
        <div className="flex items-center justify-between mb-6">
          <Button variant="outline" asChild>
            <Link to="/practice-arena">Back to Practice Arena</Link>
          </Button>
          <div className="flex items-center gap-2">
            <ClockIcon size={14} className="text-primary" />
            <span className="tabular-nums text-primary font-bold">{formatTime(timerSeconds)}</span>
          </div>
        </div>
        <Card tone="coding">
          <div className="p-6">
            <div className="flex items-center justify-between mb-4">
              <div>
                <h2 className="text-lg font-black text-text-primary">{currentQuestion?.question_title || currentQuestion?.question || "Loading question..."}</h2>
                <p className="text-xs text-text-muted">{currentQuestion?.topic || "General"} • {currentQuestion?.difficulty || "Medium"}</p>
              </div>
              <div className="flex items-center gap-2">
                <span className="text-[10px] font-mono text-text-muted">
                  {currentQuestionIndex + 1} / {totalQuestions}
                </span>
                <div className="w-full h-1 bg-border/30 mt-1">
                  <div className="h-1 bg-primary rounded-full" style={{ width: `${((currentQuestionIndex + 1) / totalQuestions) * 100}%` }} />
                </div>
              </div>
            </div>
            <QuestionRenderer
              question={currentQuestion}
              answer={answers[currentQuestion.id] || ""}
              setAnswer={(ans) => handleAnswer(currentQuestion.id, ans)}
              submitting={submitting}
              disabled={submitted.includes(currentQuestion.id)}
            />
            <QuestionHint
              question={currentQuestion}
              level={1}
              onHint={() => {}}
            />
            <div className="mt-6 flex gap-3">
              <Button
                variant="outline"
                size="sm"
                onClick={() => goToQuestion(Math.max(0, currentQuestionIndex - 1))}
                disabled={currentQuestionIndex === 0}
              >
                Previous
              </Button>
              <Button
                variant="primary"
                size="sm"
                onClick={() => submitQuestion(currentQuestion.id, answers[currentQuestion.id] || "")}
                disabled={submitted.includes(currentQuestion.id) || !answers[currentQuestion.id]}
              >
                {submitted.includes(currentQuestion.id) ? "Submitted" : "Submit Answer"}
              </Button>
              <Button
                variant="outline"
                size="sm"
                onClick={() => goToQuestion(Math.min(totalQuestions - 1, currentQuestionIndex + 1))}
                disabled={currentQuestionIndex >= totalQuestions - 1}
              >
                Next
              </Button>
            </div>
            {submitted.includes(currentQuestion.id) && feedback[currentQuestion.id] && (
              <div className="mt-4 p-3 rounded-lg border border-primary/10 bg-primary/5">
                <div className="flex items-center gap-2 mb-2">
                  <CheckCircle size={14} className="text-subject-verbal" />
                  <span className="text-[10px] font-bold text-primary">Feedback</span>
                </div>
                <div className="text-xs text-text-secondary">{feedback[currentQuestion.id].feedback}</div>
              </div>
            )}
          </div>
        </Card>
      </div>
    </div>
  );
}

const ClockIcon = Clock;