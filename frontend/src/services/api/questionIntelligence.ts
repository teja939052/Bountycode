import { requestWithRetry as request } from "./request.ts";
import type { QuestionDetail, SolutionHint } from "./types.ts";
import type {
  QuestionVisualizationRequest,
  QuestionVisualizationResponse,
} from "./questionVisualization.ts";

export type QuestionWorkspaceQuestion = QuestionDetail & {
  trust_status?: string;
  publication_status?: string;
  content_version?: string;
  type?: string;
  pattern?: string;
  concept?: string;
  prerequisites?: string[];
  estimated_minutes?: number;
};

export interface QuestionWorkspaceSubmission {
  attempt_id?: string;
  passed?: boolean;
  score?: number;
  feedback?: string;
  all_passed?: boolean;
  status?: string;
  [key: string]: unknown;
}

export interface QuestionWorkspaceResponse {
  question: QuestionWorkspaceQuestion;
  visualization?: Record<string, unknown>;
  workspace?: Record<string, unknown>;
}

export interface QuestionIntelligenceResult {
  user_id: string;
  attempt_id: string;
  status: "repair_pending" | "insufficient_evidence" | "not_incorrect" | "not_found";
  diagnosis?: Record<string, unknown>;
  repair?: Record<string, unknown>;
  retest?: Record<string, unknown>;
  mastery?: Record<string, unknown>;
  srs?: Record<string, unknown>;
  [key: string]: unknown;
}

export const questionIntelligenceApi = {
  getWorkspace(questionId: string): Promise<QuestionWorkspaceResponse> {
    return request<QuestionWorkspaceResponse>(
      `/api/v1/questions/${encodeURIComponent(questionId)}/workspace`,
    );
  },

  getQuestion(questionId: string): Promise<QuestionWorkspaceQuestion> {
    return request<QuestionWorkspaceQuestion>(
      `/api/v1/questions/${encodeURIComponent(questionId)}`,
    );
  },

  getHint(questionId: string, hintLevel: number): Promise<SolutionHint> {
    return request<SolutionHint>(
      `/api/v1/questions/${encodeURIComponent(questionId)}/workspace/hint`,
      {
        method: "POST",
        body: JSON.stringify({ hint_level: Math.max(1, Math.min(3, hintLevel)) }),
      },
    );
  },

  submitAnswer(
    questionId: string,
    answer: string,
    timeTaken: number | null = null,
  ): Promise<QuestionWorkspaceSubmission> {
    return request<QuestionWorkspaceSubmission>(
      `/api/v1/questions/${encodeURIComponent(questionId)}/workspace/answer`,
      {
        method: "POST",
        body: JSON.stringify({ answer, time_taken: timeTaken }),
      },
    );
  },

  generateVisualization(
    payload: QuestionVisualizationRequest,
  ): Promise<QuestionVisualizationResponse> {
    return request<QuestionVisualizationResponse>(
      "/api/v1/question-visualization/generate",
      {
        method: "POST",
        body: JSON.stringify(payload),
      },
    );
  },

  analyzeIncorrectAttempt(attemptId: string): Promise<QuestionIntelligenceResult> {
    return request<QuestionIntelligenceResult>(
      `/api/v1/question-intelligence/attempts/${encodeURIComponent(attemptId)}`,
      { method: "POST" },
    );
  },
};
