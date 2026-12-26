import { requestWithRetry as request } from "./request.ts";
import type { LanguageInfo, ExecutionResult, TestCaseResult } from "./types.ts";
import analyticsApi from "./analytics.ts";

export const codingApi = {
  getTopics(): Promise<{
    topics: string[];
    sub_topics?: Record<string, string[]>;
  }> {
    return request("/api/v1/coding/topics");
  },

  startChallenge(
    difficulty = "medium",
    topic = "arrays",
    language = "python",
  ): Promise<{
    challenge_id: string;
    question: Record<string, unknown>;
    code?: string;
  }> {
    return request("/api/v1/coding/start", {
      method: "POST",
      body: JSON.stringify({ difficulty, topic, language }),
    });
  },

  startChallengeV2(
    difficulty = "medium",
    topic = "arrays",
    language = "python",
    company = "",
    role = "SDE",
  ): Promise<{
    challenge_id: string;
    question: Record<string, unknown>;
    code?: string;
  }> {
    return request("/api/v1/coding/start", {
      method: "POST",
      body: JSON.stringify({ difficulty, topic, language, company, role }),
    });
  },

  getHint(
    challengeId: string,
    hintLevel = 1,
  ): Promise<{ hint: string; hints?: string[] }> {
    return request("/api/v1/coding/hint", {
      method: "POST",
      body: JSON.stringify({
        challenge_id: challengeId,
        hint_level: hintLevel,
      }),
    });
  },

  getInterviewerReview(
    challengeId: string,
    code: string,
    language = "python",
  ): Promise<{ review: string; score?: number; suggestions?: string[] }> {
    return request("/api/v1/coding/interviewer-review", {
      method: "POST",
      body: JSON.stringify({ challenge_id: challengeId, code, language }),
    });
  },

  submitAnswer(
    challengeId: string,
    code: string,
    timeTaken = 0,
  ): Promise<{ passed?: boolean; score?: number; feedback?: string }> {
    return request("/api/v1/coding/submit", {
      method: "POST",
      body: JSON.stringify({
        challenge_id: challengeId,
        code,
        time_taken: timeTaken,
      }),
    });
  },

  getSolution(
    challengeId: string,
  ): Promise<{ solution: string; explanation?: string }> {
    return request(`/api/v1/coding/${challengeId}/solution`);
  },

  getHistory(): Promise<
    Array<{
      challenge_id: string;
      score: number;
      date: string;
      difficulty?: string;
    }>
  > {
    return request("/api/v1/coding/history");
  },
};

export const compilerApi = {
  recordTelemetry(payload: {
    language: "c" | "cpp" | "python" | "java";
    engine: "quick" | "full" | "server";
    duration_ms: number;
    lesson_path: string;
    success: boolean;
    quick_candidate: boolean;
    fallback_reason?: "not_ready" | "runtime_error" | "timeout";
  }): Promise<{ recorded: boolean }> {
    const body = JSON.stringify(payload);
    return request("/api/v1/compiler/telemetry", {
      method: "POST",
      body,
    }).catch(async (error) => {
      // Keep telemetry compatible with API deployments that predate the
      // dedicated compiler endpoint. The fallback is the existing
      // privacy-filtered analytics contract; it never contains source,
      // stdin, stdout or compiler diagnostics. Once the endpoint is live,
      // the fast path above remains authoritative.
      if (error && typeof error === "object" && "status" in error &&
        (error.status === 404 || error.status === 405)) {
        const accepted = await analyticsApi.track("compiler_visual_evidence", {
          schema: "bountyforge-compiler-telemetry-v1",
          event_id: `compiler-${payload.language}-${payload.engine}-${Math.round(payload.duration_ms)}-${payload.lesson_path}`.slice(0, 240),
          language: payload.language,
          engine: payload.engine,
          duration_ms: Math.round(payload.duration_ms),
          lesson_path: payload.lesson_path,
          success: payload.success,
          quick_candidate: payload.quick_candidate,
          ...(payload.fallback_reason ? { fallback_reason: payload.fallback_reason } : {}),
        });
        return { recorded: Boolean(accepted && typeof accepted === "object" && "accepted" in accepted && accepted.accepted !== false) };
      }
      throw error;
    });
  },

  executeCode({
    code,
    language,
    stdin = "",
    timeout = 5,
    signal,
  }: {
    code: string;
    language: string;
    stdin?: string;
    timeout?: number;
    signal?: AbortSignal;
  }): Promise<ExecutionResult> {
    return request("/api/v1/compiler/execute", {
      method: "POST",
      signal,
      body: JSON.stringify({ code, language, stdin, timeout }),
    });
  },

  executeTestCases({
    code,
    language,
    test_cases,
    timeout = 5,
  }: {
    code: string;
    language: string;
    test_cases: string[];
    timeout?: number;
  }): Promise<{ results: TestCaseResult[]; passed: number; total: number }> {
    return request("/api/v1/compiler/execute-test-cases", {
      method: "POST",
      body: JSON.stringify({ code, language, test_cases, timeout }),
    });
  },

  getLanguages(): Promise<LanguageInfo[]> {
    return request("/api/v1/compiler/languages");
  },

  getBoilerplate(
    language: string,
    topics: string[] = [],
  ): Promise<{ code: string; language: string }> {
    return request("/api/v1/compiler/boilerplate", {
      method: "POST",
      body: JSON.stringify({ language, topics }),
    });
  },

  traceCode({
    code,
    language,
    stdin = "",
  }: {
    code: string;
    language: string;
    stdin?: string;
  }): Promise<{ trace: string[]; output?: string; errors?: string[] }> {
    return request("/api/v1/compiler/trace", {
      method: "POST",
      body: JSON.stringify({ code, language, stdin }),
    });
  },
};
