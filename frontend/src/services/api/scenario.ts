import { requestWithRetry as request } from "./request.ts";

export type ScenarioCatalogResponse = {
  lessons: Array<{
    id: string;
    title: string;
    domain: string;
    trust_status: string;
  }>;
};

export type ScenarioStartResponse = {
  session: string;
  lesson: string;
  phase: string;
  message: string;
  revision: number;
  [key: string]: any;
};

export type ScenarioActionResponse = {
  session: string;
  phase: string;
  message: string;
  revision: number;
  [key: string]: any;
};

export const scenarioApi = {
  /** List available scenario lessons (public metadata only). */
  catalog: () =>
    request<ScenarioCatalogResponse>("/api/v1/learning-studio/scenario/catalog", {
      method: "GET",
    }),

  /** Start a new scenario session for the authenticated user. */
  start: (body: { lesson: string }) =>
    request<ScenarioStartResponse>("/api/v1/learning-studio/scenario/start", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),

  /** Process a scenario action. */
  action: (body: {
    session: string;
    action: string;
    value?: unknown;
    idempotency_key: string;
  }) =>
    request<ScenarioActionResponse>("/api/v1/learning-studio/scenario/action", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),
};
