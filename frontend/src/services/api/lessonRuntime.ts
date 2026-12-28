import { requestWithRetry } from "./request.ts";

export type LessonRuntimeStartResponse = {
  session_id: string;
  lesson_id: string;
  student_id: string;
  version: string;
  current_step_index: number;
  state: string;
  completed: boolean;
};

export type LessonRuntimeInteractResponse = {
  correct: boolean | null;
  score: number;
  max_score: number;
  feedback: string;
  next_state: string;
  misconception_id: string | null;
  hint: string | null;
  current_step_index?: number | null;
  completed?: boolean | null;
};

export type LessonRuntimeViewResponse = {
  view: Record<string, unknown>;
};

export const lessonRuntimeApi = {
  /** Start a durable lesson session for the authenticated student. */
  startSession: (lessonId: string) =>
    requestWithRetry<LessonRuntimeStartResponse>("/api/v1/lesson-runtime/session", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ lesson_id: lessonId }),
    }),

  /** Submit a student interaction. Server-authoritative evaluation. */
  submitInteraction: (
    sessionId: string,
    _studentId: string,
    action: string,
    payload: Record<string, unknown>,
    stepId?: string,
  ) =>
    requestWithRetry<LessonRuntimeInteractResponse>(
      `/api/v1/lesson-runtime/${encodeURIComponent(sessionId)}/interact`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          ...payload,
          action,
          step_id: stepId,
          submission_id: payload.submission_id ?? crypto.randomUUID(),
        }),
      },
    ),

  /** Get the public view of simulation state for a step. Never leaks private data. */
  getSimulationView: (sessionId: string, _studentId: string, stepId: string) =>
    requestWithRetry<LessonRuntimeViewResponse>(
      `/api/v1/lesson-runtime/${encodeURIComponent(sessionId)}/view/${encodeURIComponent(stepId)}`,
      { cache: "no-store" },
    ),

  /** Fetch a lesson package by slug for the shared renderer. */
  getContent: (slug: string) =>
    requestWithRetry<unknown>(
      `/api/v1/lesson-runtime/content/${encodeURIComponent(slug)}`,
      { method: "GET" },
    ),

  /** Fetch an unreleased candidate in the explicit reviewer environment. */
  getCandidateContent: (slug: string) =>
    requestWithRetry<unknown>(
      `/api/v1/lesson-runtime/preview/content/${encodeURIComponent(slug)}`,
      { method: "GET", cache: "no-store" },
    ),

  /** List candidate metadata without exposing private grading contracts. */
  listCandidateContent: () =>
    requestWithRetry<{ lessons: Array<{ id: string; title: string; skill_id: string }> }>(
      "/api/v1/lesson-runtime/preview/content",
      { method: "GET", cache: "no-store" },
    ),
};
