"use client";

import { CodingWorkspace } from "@/components/practice-universal";
import api from "@/services/api";

type WorkshopTestCase = { input: unknown; expected: unknown };

interface CodingWorkshopPageProps {
  language: string;
  lessonId: string;
  exerciseData: {
    title: string;
    description: string;
    starterCode: string;
    functionName?: string;
    signature?: string;
    browserFunction?: unknown;
    stepId?: string;
    stepIndex?: number;
    questionId?: string;
    canonicalSkillId?: string;
    constraints?: string[];
    examples?: Array<{ input: string; output: string }>;
    testCases: WorkshopTestCase[];
    hints: Array<{ level: number; text: string }>;
    passingScore: number;
    maxAttempts: number;
  };
  onComplete: (passed: boolean) => void;
}

function serializeInput(input: unknown): string {
  if (Array.isArray(input)) {
    return input.map((value) => typeof value === "object" ? JSON.stringify(value) : String(value ?? "")).join("\n");
  }
  return typeof input === "object" ? JSON.stringify(input) : String(input ?? "");
}

function serializeExpected(output: unknown): string {
  return typeof output === "object" ? JSON.stringify(output) : String(output ?? "");
}

/**
 * Lesson coding workshop adapter.
 *
 * The visual shell is lesson-specific, but editing, drafts, local practice,
 * cancellation, diagnostics and language handling come from BountyForge.
 * Official lesson grading stays on the lesson server endpoint and never uses
 * browser-visible test results as authority.
 */
export function CodingWorkshopPage({ language, lessonId, exerciseData, onComplete }: CodingWorkshopPageProps) {
  const testCases = exerciseData.testCases.map((test) => ({
    input: serializeInput(test.input),
    expected: serializeExpected(test.expected),
  }));

  const submitVerified = async ({ code, language: submittedLanguage }: { code: string; language: string }) => {
    const result = await api.lesson.submitBuild(lessonId, {
      code,
      function_name: exerciseData.functionName || "main",
      language: submittedLanguage,
      step_index: exerciseData.stepIndex,
    });
    return {
      score: Number(result.score ?? result.hidden_pass_rate ?? 0),
      passed: Boolean(result.passed ?? result.all_passed ?? false),
      results: result.results ?? result.hidden_results ?? [],
    };
  };

  return (
    <div className="mx-auto min-h-[640px] max-w-6xl py-6">
      <CodingWorkspace
        configuration={{
          questionId: exerciseData.questionId,
          canonicalSkillId: exerciseData.canonicalSkillId,
          starterCode: exerciseData.starterCode,
          language,
          testCases,
          problemTitle: exerciseData.title,
          problemStatement: exerciseData.description,
          constraints: exerciseData.constraints ?? [],
          examples: exerciseData.examples ?? [],
          functionName: exerciseData.functionName,
          browserFunction: exerciseData.browserFunction,
          difficulty: "lesson",
        }}
        studentState={{ attempts: 0, hintsUsed: 0, timeSpentSeconds: 0 }}
        onSubmit={() => undefined}
        onVerifiedSubmit={submitVerified}
        onHint={() => undefined}
        onComplete={(result) => onComplete(result.passed)}
      />
    </div>
  );
}

export default CodingWorkshopPage;
