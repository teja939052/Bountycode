import { requestWithRetry } from "./request.ts";

export const metricsApi = {
  track(feature, event, value) {
    return requestWithRetry("/api/v1/analytics/track", {
      method: "POST",
      body: JSON.stringify({
        event: event || feature || "feature_used",
        properties: { feature, value },
        timestamp: new Date().toISOString(),
      }),
    }).catch(() => null);
  },

  retention() {
    return requestWithRetry("/api/v1/metrics/retention");
  },

  features() {
    return requestWithRetry("/api/v1/metrics/features");
  },
};
