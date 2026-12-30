import { requestWithRetry as request } from "./request";

export type ReviewMappings = {
  canonical_skill_id?: string | null;
  canonical_domain?: string | null;
  concept_id?: string | null;
  pattern?: string | null;
  lesson_slug?: string | null;
  assessment_family?: string | null;
  assessment_reference?: string | null;
  lesson_registry_match?: boolean;
  assessment_reference_valid?: boolean;
  company_ids?: string[];
  issues?: string[];
  status?: string;
};

export type ReviewRecord = {
  candidate_id: string;
  question_id?: string | null;
  bank_version?: string | null;
  payload_sha256: string;
  statement: string;
  options: Array<string | number | boolean | null>;
  hints: string[];
  explanation: string;
  mappings: ReviewMappings;
  visual_summary: Record<string, unknown>;
  test_case_counts: { visible: number; hidden: number; total: number };
  review_state: {
    trust_status?: string;
    serving_status?: string;
    publication_status?: string;
  };
  policy?: Record<string, boolean>;
};

export type ReviewListResponse = {
  service_version: string;
  bank_version?: string | null;
  records: ReviewRecord[];
  pagination: {
    total: number;
    offset: number;
    limit: number;
    returned: number;
    has_more: boolean;
  };
  filters?: { domain?: string | null; status?: string | null };
  policy?: Record<string, boolean>;
};

export type ReviewDecisionResponse = {
  decision: {
    candidate_id: string;
    decision: "approve" | "reject";
    reviewer_id: string;
    payload_sha256: string;
    notes?: string | null;
    reviewed_at?: string;
  };
  duplicate: boolean;
  appended: boolean;
  promotion_performed: false;
  trust_state_mutated: false;
};

const base = "/api/v1/admin/question-review";

export const questionReviewApi = {
  list(params: { limit?: number; offset?: number; domain?: string; status?: string } = {}) {
    const query = new URLSearchParams();
    Object.entries(params).forEach(([key, value]) => {
      if (value !== undefined && value !== "") query.set(key, String(value));
    });
    return request<ReviewListResponse>(`${base}${query.size ? `?${query.toString()}` : ""}`);
  },

  get(candidateId: string) {
    return request<ReviewRecord>(`${base}/${encodeURIComponent(candidateId)}`);
  },

  decide(candidateId: string, payload: { payload_sha256: string; decision: "approve" | "reject"; notes?: string }) {
    return request<ReviewDecisionResponse>(`${base}/${encodeURIComponent(candidateId)}/decision`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
};
