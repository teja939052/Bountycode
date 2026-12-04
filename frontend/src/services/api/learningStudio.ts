import { requestWithRetry as request } from "./request.ts";

export type StudioStartResponse = {
  session: string;
  phase: string;
  scene?: any;
  task?: any;
  message: string;
  level: number;
  hints: number;
  evidence_count: number;
};

export type StudioActionResponse = {
  session: string;
  phase: string;
  scene?: any;
  task?: any;
  message: string;
  level: number;
  hints: number;
  evidence_count: number;
};

export type StudioFamily = {
  id: string;
  name: string;
  description: string;
  domain: string;
};

export const learningStudioApi = {
  /** Start a new Learning Studio session for the authenticated user. */
  start: (body: { family: string }) =>
    request<StudioStartResponse>("/api/v1/learning-studio/start", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),

  /** Process a Learning Studio action. */
  action: (body: {
    session: string;
    action: string;
    value?: unknown;
    idempotency_key?: string;
  }) =>
    request<StudioActionResponse>("/api/v1/learning-studio/action", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),

  /** List available studio families (public metadata only). */
  families: () =>
    request<{ families: StudioFamily[] }>("/api/v1/learning-studio/families", {
      method: "GET",
    }),
};
