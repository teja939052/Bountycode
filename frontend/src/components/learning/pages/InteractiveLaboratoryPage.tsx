"use client";

import { useState, useEffect } from "react";
import { Card, Button } from "@/components/design-system";
import { PageShell } from "@/components/design-system/PageShell";
import api from "@/services/api";
import { StudioBridge } from "@/components/learning/studio/StudioBridge";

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

const FAMILY_BY_ENGINE: Record<string, string> = {
  programming_state_v1: "stack",
  array_algorithm_v1: "insertion",
  mathematical_v1: "percentage",
  bfs_v1: "bfs",
  round_robin_v1: "queue",
  join_v1: "insertion",
  percentage_v1: "percentage",
};

export function InteractiveLaboratoryPage({
  language,
  lessonId,
  stepData,
  onStepComplete,
}: InteractiveLaboratoryPageProps) {
  const [studioReady, setStudioReady] = useState(false);
  const [studioError, setStudioError] = useState<string | null>(null);

  // Map the lesson's simulation_engine_id to a studio family.
  const family = stepData.simulationEngineId
    ? FAMILY_BY_ENGINE[stepData.simulationEngineId] ?? "stack"
    : "stack";

  // Transport maps studio logical commands to the authenticated canonical
  // lesson-runtime / learning-studio API routes.
  const transport = async (path: string, body: Record<string, unknown>) => {
    const headers: Record<string, string> = { "Content-Type": "application/json" };
    if (path === "/api/start") {
      const res = await api.learningStudio.start(body as { family: string });
      return res;
    }
    if (path === "/api/action") {
      const res = await api.learningStudio.action(body as {
        session: string;
        action: string;
        value?: unknown;
        idempotency_key?: string;
      });
      return res;
    }
    throw new Error(`Unknown studio transport path: ${path}`);
  };

  return (
    <PageShell theme="focus" className="max-w-4xl mx-auto py-8">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-text-primary mb-2">
          {stepData.title}
        </h1>
        <p className="text-text-secondary">{language} — Interactive Laboratory</p>
      </div>

      {studioError && (
        <Card variant="outlined" padding="lg" className="border-red-500/30 bg-red-500/5">
          <p className="text-sm text-red-400">{studioError}</p>
        </Card>
      )}

      {!studioError && (
        <Card variant="outlined" padding="lg" className="min-h-[600px]">
          <StudioBridge
            transport={transport}
            initialFamily={family}
            onReady={() => setStudioReady(true)}
            onError={(msg: string) => setStudioError(msg)}
          />
        </Card>
      )}
    </PageShell>
  );
}

export default InteractiveLaboratoryPage;
