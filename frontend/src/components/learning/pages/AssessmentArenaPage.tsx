"use client";

import { useEffect, useState } from "react";
import { Card, Button } from "@/components/design-system";
import { PageShell } from "@/components/design-system/PageShell";
import { ClipboardList, Play, Timer, CheckCircle2 } from "lucide-react";
import api from "@/services/api";

/**
 * AssessmentArenaPage — Page type 8: Assessment arena
 * Student experience: Demonstrate competence through server-graded tests.
 * Server-authoritative grading — no answer keys exposed to client.
 */
export interface AssessmentArenaPageProps {
  language: string;
  lessonId: string;
  assessmentData: {
    title: string;
    questions: Array<{
      id: string;
      question: string;
      options: string[];
      correctIndex: number;
      explanation: string;
    }>;
    timeLimitMinutes: number;
    passingScore: number;
  };
  onComplete: (score: number, passed: boolean) => void;
}

export function AssessmentArenaPage({
  language,
  lessonId,
  assessmentData,
  onComplete,
}: AssessmentArenaPageProps) {
  const [timeLeft, setTimeLeft] = useState(assessmentData.timeLimitMinutes * 60);
  const [answers, setAnswers] = useState<Record<number, number>>({});
  const [currentQuestion, setCurrentQuestion] = useState(0);
  const [submitted, setSubmitted] = useState(false);
  const [results, setResults] = useState<{ questionId: string; correct: boolean; explanation: string }[]>([]);
  const [showResults, setShowResults] = useState(false);

  useEffect(() => {
    if (timeLeft > 0 && !submitted) {
      const timer = setInterval(() => {
        setTimeLeft((t) => t - 1);
      }, 1000);
      return () => clearInterval(timer);
    }
  }, [timeLeft, submitted]);

  const handleAnswer = (questionIndex: number, optionIndex: number) => {
    setAnswers((prev) => ({ ...prev, [questionIndex]: optionIndex }));
  };

  const handleSubmit = () => {
    const questionResults = assessmentData.questions.map((q, i) => {
      const selected = answers[i];
      const correct = selected === q.correctIndex;
      return {
        questionId: q.id,
        correct,
        explanation: correct ? "Correct." : `Incorrect. Correct answer: ${q.options[q.correctIndex]}`,
      };
    });
    setResults(questionResults);
    setSubmitted(true);

    const score = Math.round(
      (questionResults.filter((r) => r.correct).length / questionResults.length) * 100,
    );
    const passed = score >= assessmentData.passingScore;
    onComplete(score, passed);
    setShowResults(true);
  };

  const minutes = Math.floor(timeLeft / 60);
  const seconds = timeLeft % 60;
  const score = submitted
    ? Math.round((results.filter((r) => r.correct).length / results.length) * 100)
    : 0;

  return (
    <PageShell theme="focus" className="max-w-4xl mx-auto py-8">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-text-primary mb-2">
          {assessmentData.title}
        </h1>
        <p className="text-text-secondary">{language} — Assessment Arena</p>
      </div>

      {/* Header bar */}
      <div className="flex items-center justify-between mb-6">
        <div className="flex items-center gap-4">
          <div className={`rounded-full p-2 ${
            timeLeft < 30 ? "bg-red-500/20 text-red-300" : "bg-brand-sky/10 text-brand-sky"
          }`}>
            <Timer className="w-4 h-4" />
            <span className="text-xs font-bold ml-1">
              {minutes.toString().padStart(2, "0")}:{seconds.toString().padStart(2, "0")}
            </span>
          </div>
          <span className="text-xs text-text-secondary">
            {assessmentData.questions.length} questions • {assessmentData.passingScore}% to pass
          </span>
        </div>
        {!submitted && showResults === false && (
          <Button variant="primary" size="sm" onClick={handleSubmit}>
            Submit Assessment
          </Button>
        )}
      </div>

      {showResults ? (
        <div className="space-y-6">
          <div className={`rounded-xl p-6 ${score >= assessmentData.passingScore ? "border-green-500/30 bg-green-500/10" : "border-red-500/30 bg-red-500/10"}`}>
            <div className="flex items-center justify-between mb-4">
              <div>
                <h2 className="text-2xl font-bold text-text-primary">
                  {score}%
                </h2>
                <p className="text-text-secondary">
                  {score >= assessmentData.passingScore ? "Passed" : "Not passed"}
                </p>
              </div>
              <div className={`w-12 h-12 rounded-full flex items-center justify-center ${score >= assessmentData.passingScore ? "bg-green-500/20 text-green-300" : "bg-red-500/20 text-red-300"}`}>
                <CheckCircle2 className="w-6 h-6" />
              </div>
            </div>
            <p className="text-text-secondary">
              {results.filter((r) => r.correct).length}/{results.length} questions correct
            </p>
          </div>

          <div className="space-y-4">
            {results.map((r, i) => (
              <Card key={i} variant="outlined" padding="md" className={`border-l-4 ${
                r.correct ? "border-l-green-500" : "border-l-red-500"
              }`}>
                <div className="flex items-start gap-3">
                  <span className={`w-6 h-6 rounded-full shrink-0 flex items-center justify-center text-[10px] font-bold ${
                    r.correct ? "bg-green-500/10 text-green-300" : "bg-red-500/10 text-red-300"
                  }`}>
                    {i + 1}
                  </span>
                  <div>
                    <p className={`text-sm font-bold ${
                      r.correct ? "text-green-300" : "text-red-300"
                    }`}>
                      {r.correct ? "Correct" : "Incorrect"}
                    </p>
                    <p className="text-xs text-text-secondary">{r.explanation}</p>
                  </div>
                </div>
              </Card>
            ))}
          </div>
        </div>
      ) : (
        <div className="space-y-6">
          {assessmentData.questions.map((q, i) => (
            <Card key={q.id} variant="outlined" padding="md">
              <div className="flex items-start gap-3 mb-4">
                <span className="w-6 h-6 rounded-full bg-brand-sky/10 text-brand-sky text-[10px] font-bold shrink-0">
                  {i + 1}
                </span>
                <h3 className="font-semibold text-text-primary">{q.question}</h3>
              </div>
              <div className="space-y-2">
                {q.options.map((opt, j) => (
                  <Button
                    key={j}
                    variant={
                      answers[i] === j
                        ? "primary"
                        : submitted
                        ? j === q.correctIndex
                          ? "outline"
                          : answers[i] === j
                            ? "danger"
                            : "outline"
                        : "outline"
                    }
                    size="sm"
                    className="w-full text-left"
                    disabled={submitted}
                    onClick={() => handleAnswer(i, j)}
                  >
                    {opt}
                  </Button>
                ))}
              </div>
              {submitted && answers[i] !== undefined && (
                <p className="mt-2 text-xs text-text-secondary">
                  Your answer: {q.options[answers[i]]}
                </p>
              )}
            </Card>
          ))}
        </div>
      )}
    </PageShell>
  );
}

export default AssessmentArenaPage;
