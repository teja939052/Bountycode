"use client";

import { useState, useCallback } from "react";
import { Card, Button } from "@/components/design-system";
import { PageShell } from "@/components/design-system/PageShell";
import { Target, Play, RefreshCw } from "lucide-react";
import api from "@/services/api";
import { CodingWorkspace } from "@/components/practice-universal";

/**
 * IndependentPracticePage — Page type 7: Independent practice
 * Student experience: Solve unseen questions without spoon-feeding.
 */
export interface IndependentPracticePageProps {
  language: string;
  lessonId: string;
  practiceData: {
    title: string;
    question: string;
    options?: string[];
    correctIndex?: number;
    expectedOutput?: string;
    starterCode?: string;
    hints: string[];
    questionId?: string;
    executionMode?: "standard_io" | "function";
    functionName?: string;
    stepId?: string;
    stepIndex?: number;
    browserFunction?: unknown;
    testCases?: Array<{ input: string; expected: string }>;
    constraints?: string[];
    examples?: Array<{ input: string; output: string }>;
    maxAttempts?: number;
  };
  onComplete: (correct: boolean) => void;
}

export function IndependentPracticePage({
  language,
  lessonId,
  practiceData,
  onComplete,
}: IndependentPracticePageProps) {
  const [answer, setAnswer] = useState("");
  const [selectedOption, setSelectedOption] = useState<number | null>(null);
  const [code, setCode] = useState(practiceData.starterCode || "");
  const [hintLevel, setHintLevel] = useState(0);
  const [result, setResult] = useState<{ correct: boolean; explanation: string } | null>(null);
  const [submitted, setSubmitted] = useState(false);
  const [attempts, setAttempts] = useState(0);
  const [hintsUsed, setHintsUsed] = useState(0);

  const isMCQ = practiceData.options && practiceData.options.length > 0;
  const isExecutable = Boolean(practiceData.executionMode || practiceData.questionId || practiceData.stepId || practiceData.browserFunction);
  const isCode = isExecutable && !isMCQ;
  const unsupportedCode = Boolean(practiceData.starterCode) && !isMCQ && !isExecutable;
  const isOutput = practiceData.expectedOutput && !isMCQ && !isCode;

  if (isCode) {
    const testCases = practiceData.testCases?.length
      ? practiceData.testCases
      : [{ input: "", expected: practiceData.expectedOutput || "" }];
    const submitVerified = async ({ code: submittedCode, language: submittedLanguage }: { code: string; language: string }) => {
      if (practiceData.questionId) {
        const result = await api.questions.submitCode(practiceData.questionId, { code: submittedCode, language: submittedLanguage });
        return { score: Number(result.score ?? 0), passed: Boolean(result.passed), results: result.test_results || [] };
      }
      if (!practiceData.stepId && !Number.isInteger(practiceData.stepIndex)) {
        throw new Error("This independent exercise has no canonical server grading identity.");
      }
      if (!practiceData.functionName) {
        throw new Error("This independent exercise has no server-owned function name.");
      }
      const result = await api.lesson.submitBuild(lessonId, {
        code: submittedCode,
        function_name: practiceData.functionName,
        language: submittedLanguage,
        step_id: practiceData.stepId,
        step_index: practiceData.stepIndex,
      });
      return { score: Number(result.score ?? result.hidden_pass_rate ?? 0), passed: Boolean(result.passed ?? result.all_passed), results: result.results || [] };
    };
    return (
      <div className="mx-auto min-h-[640px] max-w-6xl py-6">
        <CodingWorkspace
          configuration={{
            questionId: practiceData.questionId,
            draftId: `${lessonId}:${practiceData.stepId ?? practiceData.stepIndex ?? "independent"}`,
            starterCode: practiceData.starterCode || "",
            language,
            testCases,
            problemTitle: practiceData.title,
            problemStatement: practiceData.question,
            constraints: practiceData.constraints || [],
            examples: practiceData.examples || [],
            browserFunction: practiceData.browserFunction,
            functionName: practiceData.functionName,
            difficulty: "independent",
            maxAttempts: practiceData.maxAttempts,
            hints: practiceData.hints.map((text, index) => ({ level: index + 1, text })),
          }}
          studentState={{ attempts, hintsUsed, timeSpentSeconds: 0 }}
          onSubmit={() => setAttempts((current) => current + 1)}
          onVerifiedSubmit={submitVerified}
          onHint={(level) => setHintsUsed((current) => Math.max(current, level))}
          onComplete={(result) => onComplete(result.passed)}
        />
      </div>
    );
  }

  if (unsupportedCode) {
    return <p role="alert" className="mx-auto max-w-3xl p-6 text-sm text-brand-coral">This executable activity is missing its canonical execution contract and cannot be graded safely.</p>;
  }

  const handleSubmit = async () => {
    setSubmitted(true);
    let correct = false;
    let explanation = "";

    if (isMCQ && practiceData.correctIndex !== undefined) {
      correct = selectedOption === practiceData.correctIndex;
      explanation = correct ? "Correct answer." : `Incorrect. The correct answer is option ${practiceData.correctIndex + 1}.`;
    } else if (isOutput && practiceData.expectedOutput) {
      correct = answer.trim() === practiceData.expectedOutput.trim();
      explanation = correct
        ? "Correct output."
        : `Incorrect. Expected output: ${practiceData.expectedOutput}`;
    }

    setResult({ correct, explanation });
    if (correct) onComplete(true);
  };

  const handleHint = () => {
    if (hintLevel < practiceData.hints.length) {
      setHintLevel((h) => h + 1);
    }
  };

  return (
    <PageShell theme="focus" className="max-w-4xl mx-auto py-8">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-text-primary mb-2">
          {practiceData.title}
        </h1>
        <p className="text-text-secondary">{language} — Independent Practice</p>
      </div>

      <Card variant="outlined" padding="lg">
        <div className="prose prose-sm text-text-primary max-w-none mb-6">
          {practiceData.question}
        </div>

        {isMCQ && practiceData.options && (
          <div className="space-y-2 mb-6">
            {practiceData.options.map((opt, i) => (
              <Button
                key={i}
                variant={selectedOption === i ? "primary" : "outline"}
                size="sm"
                className="w-full text-left"
                disabled={submitted}
                onClick={() => setSelectedOption(i)}
              >
                {opt}
              </Button>
            ))}
          </div>
        )}

        {isCode && (
          <div className="mb-6">
            <div className="rounded-lg bg-[#101820] border border-white/10 p-3 font-mono text-xs">
              <textarea
                value={code}
                onChange={(e) => setCode(e.target.value)}
                className="w-full h-48 bg-transparent text-slate-100 outline-none resize-none font-mono text-xs"
                spellCheck="false"
              />
            </div>
          </div>
        )}

        {isOutput && (
          <div className="mb-6">
            <input
              type="text"
              value={answer}
              onChange={(e) => setAnswer(e.target.value)}
              placeholder="Enter your answer"
              disabled={submitted}
              className="w-full rounded-lg border border-white/10 bg-surface-base px-3 py-2 text-sm text-text-primary outline-none focus:border-brand-sky disabled:opacity-60"
            />
          </div>
        )}

        <div className="flex items-center justify-between mb-6">
          <Button
            variant="outline"
            size="sm"
            onClick={() => setHintLevel((h) => Math.min(h + 1, practiceData.hints.length))}
            disabled={submitted || hintLevel >= practiceData.hints.length}
          >
            Hint ({hintLevel}/{practiceData.hints.length})
          </Button>
          <Button
            variant="primary"
            size="sm"
            onClick={handleSubmit}
            disabled={submitted || (isMCQ && selectedOption === null) || (isOutput && !answer.trim()) || (isCode && !code.trim())}
          >
            {submitted ? "Submitted" : "Submit Answer"}
          </Button>
        </div>

        {result && (
          <div className={`rounded-lg p-4 ${
            result.correct
              ? "border-green-500/30 bg-green-500/10 text-green-200"
              : "border-red-500/30 bg-red-500/10 text-red-200"
          }`}>
            <p className="font-bold mb-2">
              {result.correct ? "Correct!" : "Incorrect."}
            </p>
            <p className="text-sm">{result.explanation}</p>
            {result.correct && (
              <Button variant="outline" size="sm" onClick={() => onComplete(true)}>
                Complete Practice
              </Button>
            )}
          </div>
        )}

        <div className="mt-6 space-y-2">
          <h4 className="font-semibold text-text-primary">Hints</h4>
          <div className="space-y-2">
            {practiceData.hints.slice(0, hintLevel).map((h, i) => (
              <div key={i} className="flex items-start gap-2">
                <span className="w-5 h-5 rounded-full bg-brand-sky/10 text-brand-sky text-[10px] font-bold shrink-0">
                  {i + 1}
                </span>
                <p className="text-sm text-text-secondary">{h}</p>
              </div>
            ))}
            {hintLevel === 0 && (
              <p className="text-[10px] text-text-muted">No hints revealed yet.</p>
            )}
          </div>
        </div>
      </Card>
    </PageShell>
  );
}

export default IndependentPracticePage;
