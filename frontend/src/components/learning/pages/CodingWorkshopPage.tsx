"use client";

import { useState, useCallback } from "react";
import { Card, Button } from "@/components/design-system";
import { PageShell } from "@/components/design-system/PageShell";
import { Play, RotateCcw, CheckCircle2, XCircle, Terminal } from "lucide-react";
import api from "@/services/api";

/**
 * CodingWorkshopPage — Page type 5: Coding workshop
 * Student experience: Construct programs with gradually reduced assistance.
 * Integrates with the compiler API for server-authoritative evaluation.
 */
interface CodingWorkshopPageProps {
  language: string;
  lessonId: string;
  exerciseData: {
    title: string;
    description: string;
    starterCode: string;
    functionName?: string;
    signature?: string;
    testCases: Array<{ input: unknown[]; expected: unknown }>;
    hints: Array<{ level: number; text: string }>;
    passingScore: number;
    maxAttempts: number;
  };
  onComplete: (passed: boolean) => void;
}

export function CodingWorkshopPage({
  language,
  lessonId,
  exerciseData,
  onComplete,
}: CodingWorkshopPageProps) {
  const [code, setCode] = useState(exerciseData.starterCode);
  const [output, setOutput] = useState<string>("");
  const [errors, setErrors] = useState<string[]>([]);
  const [testResults, setTestResults] = useState<Array<{ input: unknown[]; expected: unknown; actual: unknown; passed: boolean }>>([]);
  const [attempts, setAttempts] = useState(0);
  const [hintLevel, setHintLevel] = useState(0);
  const [submitting, setSubmitting] = useState(false);

  const handleRun = async () => {
    setSubmitting(true);
    try {
      const result = await api.compiler.executeCode({
        language,
        code,
        stdin: "",
      });
      const data: any = result;
      setOutput(data.output || "");
      setErrors(data.error ? [data.error] : []);
      // Run does not clear or set test results — those come from Submit
    } catch (err: any) {
      setErrors([err?.detail || "Execution failed"]);
    } finally {
      setSubmitting(false);
    }
  };

  const handleSubmit = async () => {
    setAttempts((a) => a + 1);
    setSubmitting(true);
    try {
      // Run each test case through the compiler and compare output to expected
      const newResults: Array<{ input: unknown[]; expected: unknown; actual: unknown; passed: boolean }> = [];
      for (const tc of exerciseData.testCases) {
        const stdinInput = Array.isArray(tc.input) ? tc.input.join("\n") : String(tc.input ?? "");
        const runResult = await api.compiler.executeCode({
          language,
          code,
          stdin: stdinInput,
        });
        const runData: any = runResult;
        const actual = (runData.output || "").trim();
        const expected = String(tc.expected ?? "").trim();
        newResults.push({
          input: tc.input,
          expected: tc.expected,
          actual,
          passed: actual === expected,
        });
      }
      setTestResults(newResults);

      // Server-authoritative submission via lesson runtime
      const allPassed = newResults.every((t) => t.passed);
      try {
        await api.lessonRuntime.submitInteraction(
          "workshop-submit",
          "", // student_id from auth
          "submit_code",
          { code, testResults: newResults, language, lessonId },
        );
      } catch {
        // Lesson runtime submission is informational; compiler results are authoritative
      }

      if (allPassed || attempts >= exerciseData.maxAttempts) {
        onComplete(allPassed);
      }
    } catch (err: any) {
      setErrors([err?.detail || "Submission failed"]);
    } finally {
      setSubmitting(false);
    }
  };

  const handleHint = () => {
    if (hintLevel < exerciseData.hints.length) {
      setHintLevel((h) => h + 1);
    }
  };

  const allPassed = testResults.length > 0 && testResults.every((t) => t.passed);

  const getResultColor = (passed: boolean) =>
    passed ? "bg-green-500/10 text-green-300" : "bg-red-500/10 text-red-300";

  return (
    <PageShell theme="focus" className="max-w-5xl mx-auto py-8">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-text-primary mb-2">
          {exerciseData.title}
        </h1>
        <p className="text-text-secondary">{language} — Coding Workshop</p>
      </div>

      <div className="grid gap-6 lg:grid-cols-12">
        {/* Left: Editor */}
        <div className="lg:col-span-7">
          <Card variant="outlined" padding="lg" className="h-full">
            <div className="flex items-center justify-between mb-4">
              <h3 className="font-semibold text-text-primary">Code</h3>
              <div className="flex gap-2">
                <Button variant="outline" size="sm" onClick={handleRun} disabled={submitting}>
                  {submitting ? <Terminal className="w-4 h-4 animate-spin" /> : <Play className="w-4 h-4" />}
                  Run
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setCode(exerciseData.starterCode)}
                >
                  <RotateCcw className="w-4 h-4" /> Reset
                </Button>
              </div>
            </div>
            <div className="rounded-lg bg-[#101820] border border-white/10 p-3 font-mono text-xs">
              <textarea
                value={code}
                onChange={(e) => setCode(e.target.value)}
                className="w-full h-64 bg-transparent text-slate-100 outline-none resize-none font-mono text-xs"
                spellCheck="false"
              />
            </div>
            {exerciseData.functionName && (
              <p className="mt-2 text-[10px] text-text-muted">
                Implement: {exerciseData.functionName}{exerciseData.signature ?? ""}
              </p>
            )}
          </Card>

          {/* Errors */}
          {errors.length > 0 && (
            <Card variant="outlined" padding="md" className="border-red-500/20 mt-4">
              <h4 className="font-semibold text-red-300 mb-2">Errors</h4>
              <ul className="text-xs text-red-200 list-disc list-inside space-y-1">
                {errors.map((e, i) => (
                  <li key={i}>{e}</li>
                ))}
              </ul>
            </Card>
          )}
        </div>

        {/* Right: Test results, hints, output */}
        <div className="lg:col-span-5">
          {/* Output */}
          <Card variant="default" padding="md" className="mb-4">
            <h4 className="font-semibold text-text-primary mb-2">Output</h4>
            <div className="rounded-lg bg-[#0f172a] p-3 font-mono text-xs text-green-400 overflow-x-auto">
              {output || "No output yet"}
            </div>
          </Card>

          {/* Test results */}
          <Card variant="outlined" padding="md" className="mb-4">
            <h4 className="font-semibold text-text-primary mb-3">Test Cases</h4>
            <div className="space-y-2">
              {testResults.map((t, i) => {
                const resultColor = getResultColor(t.passed);
                return (
                  <div key={i} className="flex items-center gap-2">
                    <span
                      className={`w-5 h-5 rounded-full shrink-0 flex items-center justify-center text-[10px] font-bold ${resultColor}`}
                    >
                      {t.passed ? "\u2713" : "\u2717"}
                    </span>
                    <span className="text-xs">{`Test ${i + 1}`}</span>
                  </div>
                );
              })}
            </div>
            <div className="mt-3">
              <span className="text-xs text-text-secondary">
                {testResults.filter((t) => t.passed).length}/{testResults.length} passed
              </span>
            </div>
          </Card>

          {/* Hints */}
          <Card variant="outlined" padding="md" className="mb-4">
            <div className="flex items-center justify-between mb-3">
              <h4 className="font-semibold text-text-primary">Hints</h4>
              <Button variant="outline" size="sm" onClick={handleHint} disabled={hintLevel >= exerciseData.hints.length}>
                Hint
              </Button>
            </div>
            <div className="space-y-2">
              {exerciseData.hints.slice(0, hintLevel).map((h, i) => (
                <div key={i} className="flex items-start gap-2">
                  <span className="w-5 h-5 rounded-full bg-brand-sky/10 text-brand-sky text-[10px] font-bold shrink-0">
                    {i + 1}
                  </span>
                  <p className="text-sm text-text-secondary">{h.text}</p>
                </div>
              ))}
              {hintLevel === 0 && (
                <p className="text-[10px] text-text-muted">No hints revealed yet.</p>
              )}
            </div>
          </Card>

          {/* Submit */}
          <Button
            variant="primary"
            size="sm"
            onClick={handleSubmit}
            disabled={!allPassed || attempts >= exerciseData.maxAttempts}
            className="w-full"
          >
            {allPassed ? "Solution Correct — Complete" : `Submit (${attempts}/${exerciseData.maxAttempts})`}
          </Button>
        </div>
      </div>
    </PageShell>
  );
}

export default CodingWorkshopPage;
