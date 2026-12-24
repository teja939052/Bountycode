"use client";

import { useState } from "react";
import { CodingWorkspace } from "@/components/practice-universal";
import api from "@/services/api";
import {parseFunctionContract} from "@/services/browserFunctionHarness";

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
  const [attempts, setAttempts] = useState(0);
  const [hintsUsed, setHintsUsed] = useState(0);
  const contract=parseFunctionContract(exerciseData.browserFunction);
  const testCases = exerciseData.testCases.map((test) => ({
    input: contract&&Array.isArray(test.input)?JSON.stringify(test.input):serializeInput(test.input),
    expected: serializeExpected(test.expected),
  }));

  const submitVerified = async ({ code, language: submittedLanguage }: { code: string; language: string }) => {
    if (!Number.isInteger(exerciseData.stepIndex) && !exerciseData.stepId) {
      throw new Error("This lesson exercise is missing its canonical step identity. It cannot be graded safely.");
    }
    if (!exerciseData.functionName) {
      throw new Error("This lesson exercise is missing its server-owned function name.");
    }
    const result = await api.lesson.submitBuild(lessonId, {
      code,
      function_name: exerciseData.functionName,
      language: submittedLanguage,
      step_index: exerciseData.stepIndex,
      step_id: exerciseData.stepId,
    });
    return {
      score: Number(result.score ?? result.hidden_pass_rate ?? 0),
      passed: Boolean(result.passed ?? result.all_passed ?? false),
      results: result.results ?? [],
    };
  };

  return (
    <div className="mx-auto min-h-[640px] max-w-6xl py-6">
      <CodingWorkspace
        configuration={{
          questionId: exerciseData.questionId,
          draftId: `${lessonId}:${exerciseData.stepId ?? exerciseData.stepIndex}`,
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
          allowVisualTrace: true,
          maxAttempts: exerciseData.maxAttempts,
          hints: exerciseData.hints,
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

export default CodingWorkshopPage;
