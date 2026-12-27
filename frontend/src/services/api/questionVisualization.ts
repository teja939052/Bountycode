import { requestWithRetry } from "./request";

export type VisualizationPattern =
  | "dsa.sliding_window"
  | "dsa.two_pointers"
  | "dsa.binary_search"
  | "dsa.bubble_sort";

export interface QuestionVisualizationRequest {
  topic?: string;
  pattern?: VisualizationPattern | string;
  input_data?: Record<string, unknown>;
  manipulation?: {
    array?: number[];
    target?: number;
    k?: number;
  };
  speed?: number;
  playback?: {
    mode?: "manual" | "autoplay";
    start_step?: number;
    loop?: boolean;
  };
}

export interface QuestionVisualizationResponse {
  version: string;
  kind: "question_visualization";
  status: "ok";
  canonical_topic: string;
  engine: string;
  algorithm: string;
  provenance: {
    engine: string;
    engine_version: string;
    source: string;
    trace_kind: "deterministic_algorithm";
    execution_verified: boolean;
    runtime_state_inferred: boolean;
  };
  inputs: Record<string, unknown>;
  manipulation: { applied: boolean; parameters: Record<string, unknown> };
  initial: Record<string, unknown>;
  steps: Array<Record<string, unknown>>;
  playback: {
    mode: "manual" | "autoplay";
    loop: boolean;
    start_step: number;
    speed: number;
    speed_bounds: { min: number; max: number };
    step_count: number;
    controls: string[];
  };
}

export function generateQuestionVisualization(
  payload: QuestionVisualizationRequest,
): Promise<QuestionVisualizationResponse> {
  return requestWithRetry<QuestionVisualizationResponse>(
    "/api/v1/question-visualization/generate",
    {
      method: "POST",
      body: JSON.stringify(payload),
      cache: "no-store",
    },
  );
}
