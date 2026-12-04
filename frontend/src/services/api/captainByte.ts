import { requestWithRetry as request } from "./request.ts";

export const captainByteApi = {
  /** Get contextual assistance from Captain Byte.
   * Sends the student's current activity context and returns a guided response.
   * Never reveals private answers or test cases.
   */
  respond(payload: {
    activity_type?: string;
    skill_id?: string;
    topic?: string;
    language?: string;
    code?: string;
    output?: string;
    expected_output?: string;
    error_message?: string;
    test_results?: any[];
    hints_used?: number;
    attempt_number?: number;
    time_spent_seconds?: number;
    variables?: Record<string, unknown>;
    lesson_id?: string;
    question_id?: string;
    metadata?: Record<string, unknown>;
    simulation_state?: Record<string, unknown>;
    student_message?: string;
  }) {
    return request("/api/v1/captain-byte/respond", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
};
