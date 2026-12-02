import { requestWithRetry as request } from "./request.ts";

export const misconceptionApi = {
  /** List all misconception models (canonical catalog). */
  list() {
    return request("/api/v1/misconception/list");
  },

  /** Detect misconceptions from diagnosis codes and activity context. */
  detect(payload: {
    user_id: string;
    skill_id: string;
    objective_id?: string;
    diagnosis_codes?: string[];
    activity_context?: Record<string, unknown>;
    subject?: string;
  }) {
    return request("/api/v1/misconception/detect", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  /** Build a repair plan for a confirmed misconception. */
  repairPlan(payload: {
    user_id: string;
    skill_id: string;
    misconception_code: string;
    student_context?: Record<string, unknown>;
  }) {
    return request("/api/v1/misconception/repair-plan", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  /** Verify misconception resolution via independent retest. */
  verifyResolution(payload: {
    user_id: string;
    skill_id: string;
    misconception_code: string;
    retest_passed: boolean;
    retest_unassisted?: boolean;
  }) {
    return request("/api/v1/misconception/verify-resolution", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  /** List all misconception evidence states. */
  states() {
    return request("/api/v1/misconception/states");
  },
};
