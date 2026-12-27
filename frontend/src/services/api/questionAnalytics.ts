import { requestWithRetry as request } from "./request.ts";

export interface QuestionAnalyticsResponse {
  schema_version: "question-analytics.v1";
  window: {
    days: number;
    from?: string;
    to?: string;
    started_at?: string;
    ended_at?: string;
  };
  privacy: Record<string, unknown>;
  metrics: Record<string, Record<string, unknown>>;
}

export const questionAnalyticsApi = {
  getMine(days = 30, consent: "granted" | "denied" = "granted") {
    return request<QuestionAnalyticsResponse>(
      `/api/v1/question-analytics/me?days=${encodeURIComponent(days)}&analytics_consent=${consent}`,
      { method: "GET", cache: "no-store" },
    );
  },
  getFounder(days = 30, consent: "granted" | "denied" = "granted") {
    return request<QuestionAnalyticsResponse>(
      `/api/v1/question-analytics/founder?days=${encodeURIComponent(days)}&analytics_consent=${consent}`,
      { method: "GET", cache: "no-store" },
    );
  },
};

export default questionAnalyticsApi;
