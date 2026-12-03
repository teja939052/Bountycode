"use client";

import { useState, useCallback } from "react";
import { Card, Button } from "@/components/design-system";
import { PageShell } from "@/components/design-system/PageShell";
import { Bug, Play, RotateCcw, Lightbulb, CheckCircle2, XCircle } from "lucide-react";
import api from "@/services/api";

/**
 * DebuggingArenaPage — Page type 6: Debugging arena
 * Student experience: Find, explain and repair actual programming errors.
 */
export interface DebuggingArenaPageProps {
  language: string;
  lessonId: string;
  debugData: {
    title: string;
    buggyCode: string;
    expectedFailure: string;
    fixSteps: Array<{ title?: string; content: string; hint?: string }>;
    hints: string[];
  };
  onComplete: (fixed: boolean) => void;
}

export function DebuggingArenaPage({
  language,
  lessonId,
  debugData,
  onComplete,
}: DebuggingArenaPageProps) {
  const [fixedCode, setFixedCode] = useState(debugData.buggyCode);
  const [diagnosis, setDiagnosis] = useState<string>("");
  const [fixApplied, setFixApplied] = useState(false);
  const [hintLevel, setHintLevel] = useState(0);
  const [result, setResult] = useState<{ correct: boolean; explanation: string } | null>(null);

  const handleRunBuggy = async () => {
    try {
      const res = await api.compiler.executeCode({
        language,
        code: debugData.buggyCode,
      });
      const data: any = res;
      setDiagnosis(data.error || data.output || "Code runs but may produce wrong output");
    } catch (err: any) {
      setDiagnosis(err?.detail || "Execution failed");
    }
  };

  const handleSubmitFix = async () => {
    try {
      const res = await api.compiler.executeCode({
        language,
        code: fixedCode,
      });
      const data: any = res;
      const passed = !data.error;
      setResult({ correct: passed, explanation: passed ? "Bug fixed successfully!" : "Still has errors. Try again." });
      setFixApplied(passed);
      if (passed) onComplete(true);
    } catch (err: any) {
      setResult({ correct: false, explanation: err?.detail || "Submission failed" });
    }
  };

  const handleHint = () => {
    if (hintLevel < debugData.hints.length) {
      setHintLevel((h) => h + 1);
    }
  };

  return (
    <PageShell theme="focus" className="max-w-5xl mx-auto py-8">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-text-primary mb-2">
          {debugData.title}
        </h1>
        <p className="text-text-secondary">{language} — Debugging Arena</p>
      </div>

      <div className="grid gap-6 lg:grid-cols-12">
        {/* Left: Buggy code */}
        <div className="lg:col-span-7">
          <Card variant="outlined" padding="lg" className="border-red-500/30 h-full">
            <div className="flex items-center justify-between mb-4">
              <div className="flex items-center gap-2">
                <Bug className="w-5 h-5 text-red-300" />
                <h3 className="font-semibold text-text-primary">Buggy Code</h3>
              </div>
              <Button variant="outline" size="sm" onClick={handleRunBuggy}>
                <Play className="w-4 h-4" /> Run to See Error
              </Button>
            </div>
            <div className="rounded-lg bg-[#101820] border border-red-500/20 p-3 font-mono text-xs">
              <textarea
                value={debugData.buggyCode}
                readOnly
                className="w-full h-48 bg-transparent text-red-100 outline-none resize-none font-mono text-xs"
                spellCheck="false"
              />
            </div>
            <p className="mt-2 text-[10px] text-red-200">
              Expected failure: {debugData.expectedFailure}
            </p>
          </Card>

          {/* Student fix area */}
          <Card variant="outlined" padding="lg" className="h-full mt-4">
            <div className="flex items-center justify-between mb-4">
              <h3 className="font-semibold text-text-primary">Your Fix</h3>
              <Button variant="outline" size="sm" onClick={() => setFixedCode(debugData.buggyCode)}>
                <RotateCcw className="w-4 h-4" /> Reset
              </Button>
            </div>
            <div className="rounded-lg bg-[#101820] border border-white/10 p-3 font-mono text-xs">
              <textarea
                value={fixedCode}
                onChange={(e) => setFixedCode(e.target.value)}
                className="w-full h-48 bg-transparent text-slate-100 outline-none resize-none font-mono text-xs"
                spellCheck="false"
              />
            </div>
            <Button variant="primary" size="sm" onClick={handleSubmitFix} disabled={fixApplied}>
              Submit Fix
            </Button>
          </Card>
        </div>

        {/* Right: Diagnosis, fix steps, hints */}
        <div className="lg:col-span-5">
          {/* Diagnosis */}
          <Card variant="default" padding="md" className="mb-4">
            <div className="flex items-center gap-2 mb-3">
              <Lightbulb className="w-4 h-4 text-brand-sky" />
              <h4 className="font-semibold text-text-primary">Diagnosis</h4>
            </div>
            <div className="rounded-lg bg-[#0f172a] p-3 font-mono text-xs text-yellow-300">
              {diagnosis || "Run the buggy code to see the error"}
            </div>
          </Card>

          {/* Fix steps */}
          <Card variant="outlined" padding="md" className="mb-4">
            <h4 className="font-semibold text-text-primary mb-3">Repair Steps</h4>
            <div className="space-y-3">
              {debugData.fixSteps.map((step, i) => (
                <div key={i} className="flex gap-3">
                  <span className="w-5 h-5 rounded-full bg-brand-sky/10 text-brand-sky text-[10px] font-bold shrink-0">
                    {i + 1}
                  </span>
                  <div>
                    <p className="text-sm text-text-primary">{step.title ?? `Step ${i + 1}`}</p>
                    <p className="text-xs text-text-secondary">{step.content}</p>
                    {step.hint && (
                      <p className="mt-1 text-[10px] text-text-muted">{step.hint}</p>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </Card>

          {/* Hints */}
          <Card variant="outlined" padding="md" className="mb-4">
            <div className="flex items-center justify-between mb-3">
              <h4 className="font-semibold text-text-primary">Hints</h4>
              <Button variant="outline" size="sm" onClick={handleHint} disabled={hintLevel >= debugData.hints.length}>
                Hint
              </Button>
            </div>
            <div className="space-y-2">
              {debugData.hints.slice(0, hintLevel).map((h, i) => (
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
          </Card>

          {/* Result */}
          {result && (
            <Card variant="default" padding="md" className={`rounded-lg p-4 ${
              result.correct
                ? "border-green-500/30 bg-green-500/10 text-green-200"
                : "border-red-500/30 bg-red-500/10 text-red-200"
            }`}>
              <p className="font-bold mb-2">
                {result.correct ? "Fixed!" : "Not yet."}
              </p>
              <p className="text-sm">{result.explanation}</p>
            </Card>
          )}
        </div>
      </div>
    </PageShell>
  );
}

export default DebuggingArenaPage;
