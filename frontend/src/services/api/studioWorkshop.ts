import { requestWithRetry as request } from "./request.ts";

export type WorkshopCatalogResponse = {
  lessons: Array<{
    id: string;
    title: string;
    domain: string;
    trust_status: string;
    publication_status: string;
    canonical_skill_id?: string;
  }>;
};

export type WorkshopStartResponse = {
  session: string;
  lesson: string;
  phase: string;
  message: string;
  revision: number;
  [key: string]: any;
};

export type WorkshopActionResponse = {
  session: string;
  phase: string;
  message: string;
  revision: number;
  [key: string]: any;
};

export const studioWorkshopApi = {
  /** List available workshop lessons (public metadata only). */
  catalog: () =>
    request<WorkshopCatalogResponse>("/api/v1/learning-studio/workshop/catalog", {
      method: "GET",
    }),

  /** Start a new workshop session for the authenticated user. */
  start: (body: { lesson: string }) =>
    request<WorkshopStartResponse>("/api/v1/learning-studio/workshop/start", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),

  /** Process a workshop action. */
  action: (body: {
    session: string;
    action: string;
    value?: unknown;
    idempotency_key: string;
  }) =>
    request<WorkshopActionResponse>("/api/v1/learning-studio/workshop/action", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),
};
