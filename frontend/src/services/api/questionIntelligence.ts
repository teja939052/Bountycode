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
  learning?: {
    event_id?: string;
    repair_id?: string | null;
    mastery_after?: string | null;
    deduplicated?: boolean;
  };
  passed?: boolean;
  score?: number;
  feedback?: string;
  all_passed?: boolean;
  status?: string;
  [key: string]: unknown;
}

/**
 * Shared envelope for compiler observations. The UI must not infer that a
 * response is recorded execution from the presence of `steps` alone; the
 * server's provenance fields are rendered explicitly by the workspace.
 */
export interface CompilerEvidenceResponse {
  success?: boolean;
  status?: string;
  source?: string;
  execution_verified?: boolean;
  trace_kind?: string;
  steps?: Array<Record<string, unknown>>;
  stdout?: string;
  stderr?: string;
  output?: string;
  error?: string;
  errors?: string[];
  diagnostic?: Record<string, unknown>;
  [key: string]: unknown;
}

export interface QuestionExecutionTraceResponse {
  question_id: string;
  question_version?: string | null;
  language: string;
  evidence_kind: "runtime_verified" | "static_ast" | "illustrative" | "unavailable";
  source: string;
  execution_verified: boolean;
  steps: Array<Record<string, unknown>>;
  message?: string | null;
  error_code?: string | null;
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
  runPractice(payload: {
    code: string;
    language: string;
    stdin?: string;
    timeout?: number;
  }): Promise<CompilerEvidenceResponse> {
    return request<CompilerEvidenceResponse>("/api/v1/compiler/execute", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  traceQuestionCode(
    questionId: string,
    payload: { code: string; language: string; stdin?: string },
  ): Promise<QuestionExecutionTraceResponse> {
    return request<QuestionExecutionTraceResponse>(
      `/api/v1/questions/${encodeURIComponent(questionId)}/execution-trace`,
      {
        method: "POST",
        body: JSON.stringify(payload),
      },
    );
  },

  analyzeSource(payload: {
    code: string;
    language: string;
  }): Promise<CompilerEvidenceResponse> {
    return request<CompilerEvidenceResponse>("/api/v1/compiler/source-analysis", {
      method: "POST",
      body: JSON.stringify(payload),
      cache: "no-store",
    });
  },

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
      `/api/v1/question-learning/attempts/${encodeURIComponent(attemptId)}/diagnose`,
      { method: "POST" },
    );
  },

  getAttemptEvidence(attemptId: string) {
    return request<Record<string, unknown>>(
      `/api/v1/question-learning/attempts/${encodeURIComponent(attemptId)}`,
    );
  },

  startIndependentRetest(attemptId: string) {
    return request<Record<string, unknown>>(
      `/api/v1/question-learning/attempts/${encodeURIComponent(attemptId)}/retest`,
      { method: "POST" },
    );
  },

  getNextRecommendation(skillId?: string) {
    const query = skillId ? `?skill_id=${encodeURIComponent(skillId)}` : "";
    return request<Record<string, unknown>>(`/api/v1/question-learning/next${query}`);
  },
};
