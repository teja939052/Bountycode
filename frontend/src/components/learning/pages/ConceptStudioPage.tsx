"use client";

import { useState, useEffect, useCallback } from "react";
import { Card, Button } from "@/components/design-system";
import { PageShell } from "@/components/design-system/PageShell";
import CodeTracer from "@/components/learning/CodeTracer";
import api from "@/services/api";

/**
 * ConceptStudioPage — Page type 3: Concept studio
 * Student experience: Learn through explanations, animations and predictions.
 * Dynamic rendering based on lesson content and language semantics.
 */
export interface ConceptStudioPageProps {
  language: string;
  lessonId: string;
  lessonData: {
    title: string;
    theory: string;
    analogy: string;
    sections: Array<{ heading: string; body: string; code?: string; language?: string }>;
    codeExample?: { code: string; language: string };
    exercises: Array<{ description: string; starterCode: string; hints: string[]; expectedOutput: string }>;
    quizzes: Array<{ question: string; options: string[]; correctIndex: number; explanation: string }>;
    commonMistakes: Array<{ mistake: string; fix: string }>;
    keyTakeaways: string[];
    nextSteps: string;
  };
  onComplete: () => void;
}

export function ConceptStudioPage({
  language,
  lessonId,
  lessonData,
  onComplete,
}: ConceptStudioPageProps) {
  const [activeSection, setActiveSection] = useState(0);
  const [showQuiz, setShowQuiz] = useState(false);
  const [quizResult, setQuizResult] = useState<{ correct: boolean; explanation: string } | null>(null);

  const handleQuizAnswer = (selectedIndex: number) => {
    const quiz = lessonData.quizzes[0];
    if (!quiz) return;
    const correct = selectedIndex === quiz.correctIndex;
    setQuizResult({ correct, explanation: quiz.explanation });
  };

  return (
    <PageShell theme="focus" className="max-w-4xl mx-auto py-8">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-text-primary mb-2">{lessonData.title}</h1>
        <p className="text-text-secondary">{language}</p>
      </div>

      {/* Concept theory and sections */}
      <div className="space-y-6">
        <Card variant="default" padding="lg">
          <div className="prose prose-sm text-text-primary max-w-none">
            {lessonData.theory}
          </div>
          {lessonData.analogy && (
            <div className="mt-4 rounded-lg border border-brand-sky/30 bg-brand-sky/5 p-4">
              <p className="text-xs font-bold text-brand-sky uppercase tracking-wider mb-1">
                Analogy
              </p>
              <p className="text-text-secondary">{lessonData.analogy}</p>
            </div>
          )}
        </Card>

        {/* Interactive sections */}
        {lessonData.sections.map((section, i) => (
          <Card key={i} variant="outlined" padding="md" className="overflow-hidden">
            <div className="flex items-center gap-2 mb-3">
              <span className="w-6 h-6 rounded-full bg-brand-sky/10 text-brand-sky text-[10px] font-bold flex items-center justify-center">
                {i + 1}
              </span>
              <h3 className="font-semibold text-text-primary">{section.heading}</h3>
            </div>
            <p className="text-text-secondary mb-4">{section.body}</p>
            {section.code && (
              <div className="rounded-lg bg-[#101820] p-3 border border-white/10">
                <pre className="font-mono text-xs text-slate-100 overflow-x-auto">
                  {section.code}
                </pre>
                {section.language && (
                  <p className="mt-1 text-[10px] text-text-muted">{section.language}</p>
                )}
              </div>
            )}
          </Card>
        ))}

        {/* Code example */}
        {lessonData.codeExample && (
          <Card variant="default" padding="md">
            <h3 className="font-semibold text-text-primary mb-2">Code Example</h3>
            <div className="rounded-lg bg-[#101820] p-3 border border-white/10">
              <pre className="font-mono text-xs text-slate-100 overflow-x-auto">
                {lessonData.codeExample.code}
              </pre>
            </div>
          </Card>
        )}

        {/* Common mistakes */}
        {lessonData.commonMistakes.length > 0 && (
          <Card variant="outlined" padding="md" className="border-red-500/20">
            <h3 className="font-semibold text-red-300 mb-3">Common Mistakes</h3>
            <div className="space-y-3">
              {lessonData.commonMistakes.map((m, i) => (
                <div key={i} className="flex gap-3">
                  <span className="w-6 h-6 rounded-full bg-red-500/10 text-red-300 text-[10px] font-bold flex items-center justify-center shrink-0">
                    ⚠
                  </span>
                  <div>
                    <p className="text-sm text-text-primary">{m.mistake}</p>
                    <p className="text-xs text-text-secondary">{m.fix}</p>
                  </div>
                </div>
              ))}
            </div>
          </Card>
        )}

        {/* Quiz */}
        {showQuiz && lessonData.quizzes.length > 0 && (
          <Card variant="default" padding="lg">
            <h3 className="font-semibold text-text-primary mb-4">Check Understanding</h3>
            {quizResult ? (
              <div className={`rounded-lg p-4 ${
                quizResult.correct
                  ? "border-green-500/30 bg-green-500/10 text-green-200"
                  : "border-red-500/30 bg-red-500/10 text-red-200"
              }`}>
                <p className="font-bold mb-2">
                  {quizResult.correct ? "Correct!" : "Not quite."}
                </p>
                <p className="text-sm">{quizResult.explanation}</p>
                <Button variant="outline" size="sm" onClick={() => setQuizResult(null)}>
                  Try again
                </Button>
              </div>
            ) : (
              <>
                <p className="text-text-secondary mb-4">{lessonData.quizzes[0].question}</p>
                <div className="space-y-2">
                  {lessonData.quizzes[0].options.map((opt, i) => (
                    <Button
                      key={i}
                      variant="outline"
                      size="sm"
                      className="w-full text-left text-sm"
                      onClick={() => handleQuizAnswer(i)}
                    >
                      {opt}
                    </Button>
                  ))}
                </div>
              </>
            )}
          </Card>
        )}

        <div className="flex items-center justify-between">
          <Button
            variant="outline"
            size="sm"
            onClick={() => setShowQuiz(!showQuiz && lessonData.quizzes.length > 0)}
            disabled={showQuiz && !!quizResult}
          >
            {showQuiz && !!quizResult ? "Reset Quiz" : "Check Understanding"}
          </Button>
          <Button variant="primary" size="sm" onClick={onComplete}>
            Mark Complete
          </Button>
        </div>
      </div>
    </PageShell>
  );
}

export default ConceptStudioPage;
