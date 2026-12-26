import { requestWithRetry } from "./request";

export type FounderOverview = {
  as_of?: string;
  metrics?: {
    registered_users?: number;
    active_registered?: number;
    active_learners?: number;
  };
  launch_metrics?: {
    retention?: {
      d7_rate?: number | null;
      d7?: number;
      signup_cohort?: number;
      definition?: string;
    };
    independent_mastery?: { mastery_pairs?: number; attempts?: number; passes?: number };
    repair_effectiveness?: { resolved_rate?: number | null; retests?: number; resolved_retests?: number };
    content_approval?: {
      by_trust_and_serving_status?: Array<{
        trust_status?: string;
        serving_status?: string;
        count?: number;
      }>;
    };
    payments?: { by_status?: Array<{ status?: string; count?: number }> };
    latency?: { available?: boolean; value?: number | null; reason?: string };
  };
  [key: string]: unknown;
};

export type RuntimeHealth = {
  status?: string;
  timestamp?: string;
  cache?: { status?: string; stats?: Record<string, unknown> };
  circuit_breakers?: {
    compiler?: { state?: string; is_open?: boolean };
  };
  metrics?: {
    scope?: string;
    persistent?: boolean;
    services?: Record<string, { requests?: number; failures?: number; cache_hits?: number }>;
  };
  [key: string]: unknown;
};

export type RevenueBreakdown = {
  period_days?: number;
  breakdown?: Array<{
    plan?: string;
    subscriptions?: number;
    total_revenue?: number | null;
    revenue_verified?: boolean;
  }>;
  [key: string]: unknown;
};

export type FounderMissionControlSnapshot = {
  overview: FounderOverview | null;
  runtime: RuntimeHealth | null;
  revenue: RevenueBreakdown | null;
  errors: Partial<Record<"overview" | "runtime" | "revenue", string>>;
  fetchedAt: string;
};

export type FounderDirectory = {
  total: number;
  page: number;
  limit: number;
  users: Array<{
    id: string;
    name: string;
    email: string;
    email_verified: boolean;
    plan: string;
    login_method: string;
    created_at: string | null;
    last_active: string | null;
  }>;
};

function errorMessage(error: unknown): string {
  return error instanceof Error && error.message ? error.message : "Source unavailable";
}

/**
 * Read the existing owner metrics as one partial-failure-safe snapshot.
 * A health or revenue failure must not hide the adoption/learning data, and
 * vice versa. No fallback values are invented here.
 */
async function getSnapshot(days = 30, signal?: AbortSignal): Promise<FounderMissionControlSnapshot> {
  const results = await Promise.allSettled([
    requestWithRetry<FounderOverview>(`/api/v1/analytics/admin/overview?days=${days}`, { signal }, 0),
    requestWithRetry<RuntimeHealth>("/health", { signal }, 0),
    requestWithRetry<RevenueBreakdown>(`/api/v1/admin/revenue/breakdown?days=${days}`, { signal }, 0),
  ]);

  const [overview, runtime, revenue] = results;
  const errors: FounderMissionControlSnapshot["errors"] = {};
  if (overview.status === "rejected") errors.overview = errorMessage(overview.reason);
  if (runtime.status === "rejected") errors.runtime = errorMessage(runtime.reason);
  if (revenue.status === "rejected") errors.revenue = errorMessage(revenue.reason);

  return {
    overview: overview.status === "fulfilled" ? overview.value : null,
    runtime: runtime.status === "fulfilled" ? runtime.value : null,
    revenue: revenue.status === "fulfilled" ? revenue.value : null,
    errors,
    fetchedAt: new Date().toISOString(),
  };
}

async function getDirectory(page: number, signal?: AbortSignal): Promise<FounderDirectory> {
  return requestWithRetry<FounderDirectory>(
    `/api/v1/analytics/admin/directory?page=${page}&limit=25`,
    { signal },
    0,
  );
}

export const founderMissionControlApi = { getSnapshot, getDirectory };
