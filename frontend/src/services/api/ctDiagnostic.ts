import { requestWithRetry as request } from "./request.ts";

export interface CTDiagnosticQuestion {
  id: string;
  type: string;
  format: string;
  difficulty: string;
  question: string;
  options?: string[];
  objective_id?: string;
}

export interface CTDiagnosticAnswer {
  answer: string;
  correct: boolean;
  time_spent_seconds: number;
}

export interface CTDiagnosticSession {
  session_id: string;
  assessment_session_id: string;
  user_id: string;
  skill_id: string;
  objective_id?: string;
  status: string;
  current_question_index: number;
  questions: CTDiagnosticQuestion[];
  answers: Record<string, CTDiagnosticAnswer>;
  answered_count: number;
  total_questions: number;
  misconceptions: any[];
  next_action: any;
}

export interface CTDiagnosticResult {
  session_id: string;
  skill_id: string;
  objective_id?: string;
  status: string;
  total_questions: number;
  correct_count: number;
  accuracy: number;
  mastery_estimate: any;
  student_profile: any;
  misconceptions: any[];
  misconception_count: number;
  next_action: any;
  prerequisite_plan: any;
  completed_at: string;
}

export const ctDiagnosticApi = {
  /** Create a new CT diagnostic session for a skill. */
  createSession(payload: {
    skill_id: string;
    objective_id?: string;
  }) {
    return request<CTDiagnosticSession>("/api/v1/ct-diagnostic/sessions", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  /** Get the current state of a diagnostic session. */
  getSession(sessionId: string) {
    return request<CTDiagnosticSession>(
      `/api/v1/ct-diagnostic/sessions/${encodeURIComponent(sessionId)}`
    );
  },

  /** Get the next unanswered diagnostic question. */
  getNextQuestion(sessionId: string) {
    return request<CTDiagnosticQuestion | { status: string }>(
      `/api/v1/ct-diagnostic/sessions/${encodeURIComponent(sessionId)}/next`
    );
  },

  /** Submit an answer to a diagnostic question (server-graded). */
  submitAnswer(sessionId: string, payload: {
    question_id: string;
    answer: unknown;
    time_spent_seconds?: number;
    hints_used?: number;
  }) {
    return request(`/api/v1/ct-diagnostic/sessions/${encodeURIComponent(sessionId)}/answer`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  /** Complete a diagnostic session and produce results. */
  completeSession(sessionId: string) {
    return request<CTDiagnosticResult>(
      `/api/v1/ct-diagnostic/sessions/${encodeURIComponent(sessionId)}/complete`,
      { method: "POST", body: JSON.stringify({}) }
    );
  },

  /** Retrieve completed diagnostic results. */
  getResults(sessionId: string) {
    return request<CTDiagnosticResult>(
      `/api/v1/ct-diagnostic/sessions/${encodeURIComponent(sessionId)}/results`
    );
  },

  /** Create a repair plan for a diagnosed misconception. */
  createRepair(sessionId: string, payload: {
    misconception_code: string;
  }) {
    return request(
      `/api/v1/ct-diagnostic/sessions/${encodeURIComponent(sessionId)}/repair`,
      { method: "POST", body: JSON.stringify(payload) }
    );
  },

  /** Verify misconception resolution via independent retest.
   * Requires server-issued retest_attempt_id (not client claims). */
  verifyResolution(sessionId: string, payload: {
    misconception_code: string;
    retest_attempt_id: string;
  }) {
    return request(
      `/api/v1/ct-diagnostic/sessions/${encodeURIComponent(sessionId)}/verify-resolution`,
      { method: "POST", body: JSON.stringify(payload) }
    );
  },
};
