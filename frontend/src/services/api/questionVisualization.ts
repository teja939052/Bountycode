import { requestWithRetry } from "./request";

export type VisualizationPattern =
  | "dsa.sliding_window"
  | "dsa.two_pointers"
  | "dsa.binary_search"
  | "dsa.bubble_sort";

export type QuestionVisualizationManipulation = {
  array?: number[];
  target?: number;
  k?: number;
  left?: number;
  right?: number;
  limit?: number;
  base?: number;
  up?: number;
  down?: number;
  first_ratio?: number;
  second_ratio?: number;
  value_per_part?: number;
  outer?: number;
  inner?: number;
  increment?: number;
  start?: string;
};

export interface QuestionVisualizationRequest {
  topic?: string;
  pattern?: VisualizationPattern | string;
  input_data?: Record<string, unknown>;
  manipulation?: QuestionVisualizationManipulation;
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
    trace_kind: "deterministic_algorithm" | "conceptual_model" | "static_explanation" | "illustrative";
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
  interaction?: {
    mode?: "runtime" | "conceptual" | "static";
    family?: string;
    safe_controls?: string[];
    manipulable?: string[];
    playback?: Record<string, unknown>;
    checkpoint_prompts?: Array<{ step: number; prompt: string; choices?: string[] }>;
    evidence_boundary?: string;
    controls?: Array<{
      key: string;
      label: string;
      type: "array" | "integer" | "text";
      min?: number;
      max?: number;
      step?: number;
    }>;
    checkpoint?: string;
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
