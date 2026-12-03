"use client";

import { useState, useEffect } from "react";
import { Card, Button } from "@/components/design-system";
import { PageShell } from "@/components/design-system/PageShell";
import api from "@/services/api";

/**
 * InteractiveLaboratoryPage — Page type 4: Interactive laboratory
 * Student experience: Manipulate program state and discover behavior.
 * Uses simulation engines via the lesson runtime API.
 */
export interface InteractiveLaboratoryPageProps {
  language: string;
  lessonId: string;
  stepData: {
    title: string;
    content: string;
    widgetId: string;
    simulationEngineId?: string | null;
    simulationParameters: Record<string, unknown>;
    allowedActions: string[];
    hints: string[];
    misconceptionFeedback: Record<string, string>;
  };
  onStepComplete: (correct: boolean) => void;
}

export function InteractiveLaboratoryPage({
  language,
  lessonId,
  stepData,
  onStepComplete,
}: InteractiveLaboratoryPageProps) {
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [stepResult, setStepResult] = useState<{
    correct: boolean | null;
    feedback: string;
    score: number;
    misconceptionId: string | null;
  } | null>(null);
  const [hintsUsed, setHintsUsed] = useState(0);
  const [publicView, setPublicView] = useState<any>(null);

  useEffect(() => {
    // Start a lesson runtime session for this interactive step
    api.lessonRuntime.startSession(lessonId).then((res) => {
      setSessionId(res.session_id);
      // Load the simulation public view for step 0
      const stepId = `${lessonId}_step_0`;
      api.lessonRuntime
        .getSimulationView(res.session_id, res.student_id, stepId)
        .then((view) => setPublicView(view.view))
        .catch(() => {});
    });
  }, [lessonId]);

  const handleSubmit = async (payload: Record<string, unknown>) => {
    if (!sessionId) return;
    try {
      const result = await api.lessonRuntime.submitInteraction(
        sessionId,
        "", // student_id - comes from auth
        "submit",
        payload,
      );
      setStepResult({
        correct: result.correct ?? false,
        feedback: result.feedback,
        score: result.score,
        misconceptionId: result.misconception_id,
      });
      if (result.correct) {
        onStepComplete(true);
      }
    } catch (err: any) {
      setStepResult({
        correct: false,
        feedback: err?.detail ?? "Submission failed",
        score: 0,
        misconceptionId: null,
      });
    }
  };

  const handleHint = () => {
    setHintsUsed((h) => Math.min(h + 1, stepData.hints.length));
  };

  return (
    <PageShell theme="focus" className="max-w-4xl mx-auto py-8">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-text-primary mb-2">
          {stepData.title}
        </h1>
        <p className="text-text-secondary">{language} — Interactive Laboratory</p>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        {/* Left: Interactive content */}
        <Card variant="outlined" padding="lg" className="col-span-1 lg:col-span-1">
          <div className="prose prose-sm text-text-primary max-w-none mb-6">
            {stepData.content}
          </div>

          {/* Simulation / Widget area */}
          <div className="rounded-xl border border-white/10 bg-surface-base p-4 min-h-[300px]">
            {publicView ? (
              <div className="text-sm text-text-secondary">
                Simulation state loaded. Manipulate the controls below.
              </div>
            ) : (
              <div className="flex items-center justify-center h-32 text-text-muted">
                Loading laboratory…
              </div>
            )}
          </div>

          {/* Action controls based on allowed actions */}
          <div className="mt-4 flex flex-wrap gap-2">
            {stepData.allowedActions.map((action) => (
              <Button
                key={action}
                variant="outline"
                size="sm"
                onClick={() => {
                  if (
                    action === "submit" ||
                    action === "submit_answer" ||
                    action === "submit_array" ||
                    action === "submit_assignment" ||
                    action === "submit_query" ||
                    action === "check_constraint"
                  ) {
                    handleSubmit({ [action]: true });
                  } else if (action === "reset") {
                    handleSubmit({ reset: true });
                  } else {
                    handleSubmit({ [action]: true });
                  }
                }}
              >
                {action.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase())}
              </Button>
            ))}
            <Button
              variant="outline"
              size="sm"
              onClick={handleHint}
              disabled={hintsUsed >= stepData.hints.length}
            >
              Hint ({hintsUsed}/{stepData.hints.length})
            </Button>
          </div>
        </Card>

        {/* Right: Feedback and hints */}
        <Card variant="default" padding="lg">
          {stepResult ? (
            <div className={`rounded-lg p-4 ${
              stepResult.correct
                ? "border-green-500/30 bg-green-500/10 text-green-200"
                : "border-red-500/30 bg-red-500/10 text-red-200"
            }`}>
              <p className="font-bold mb-2">
                {stepResult.correct ? "Correct!" : "Not yet."}
              </p>
              <p className="text-sm">{stepResult.feedback}</p>
              {stepResult.misconceptionId && (
                <p className="mt-2 text-[10px] text-text-muted">
                  Misconception: {stepResult.misconceptionId}
                </p>
              )}
            </div>
          ) : (
            <div className="text-text-muted text-sm">
              Complete the interaction to see feedback.
            </div>
          )}

          <div className="mt-6">
            <h3 className="font-semibold text-text-primary mb-3">Hints</h3>
            <div className="space-y-2">
              {stepData.hints.map((h, i) => (
                <div key={i} className={`flex items-start gap-2 ${i < hintsUsed ? "text-text-primary" : "text-text-muted"}`}>
                  <span className="w-5 h-5 rounded-full bg-brand-sky/10 text-brand-sky text-[10px] font-bold shrink-0">
                    {i + 1}
                  </span>
                  <p className="text-sm">{h}</p>
                </div>
              ))}
            </div>
          </div>
        </Card>
      </div>
    </PageShell>
  );
}

export default InteractiveLaboratoryPage;
