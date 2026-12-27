import { requestWithRetry as request } from "./request.ts";

export interface QuestionIntelligenceResult {
  user_id: string;
  attempt_id: string;
  status: "repair_pending" | "insufficient_evidence" | "not_incorrect";
  diagnosis?: Record<string, unknown>;
  repair?: Record<string, unknown>;
  retest?: Record<string, unknown>;
  mastery?: Record<string, unknown>;
  srs?: Record<string, unknown>;
  [key: string]: unknown;
}

export const questionIntelligenceApi = {
  analyzeIncorrectAttempt(attemptId: string): Promise<QuestionIntelligenceResult> {
    return request<QuestionIntelligenceResult>(
      `/api/v1/question-intelligence/attempts/${encodeURIComponent(attemptId)}`,
      { method: "POST" },
    );
  },
};
