import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import MistakeNotebook from "./MistakeNotebook";
import AdminDashboard from "./AdminDashboard";
import useAuthStore from "../store/authStore";
import { questionAnalyticsApi } from "../services/api/questionAnalytics";
import { questionIntelligenceApi } from "../services/api/questionIntelligence";
import { generateQuestionVisualization } from "../services/api/questionVisualization";
import { founderMissionControlApi } from "../services/api/founderMissionControl";
import { requestWithRetry } from "../services/api/request";
import {
  enqueueOfflineQuestionEvent,
  flushOfflineQuestionEvents,
  getOfflineQuestionEventState,
} from "../utils/offlineQuestionEvents";

vi.mock("../store/authStore", () => ({ default: vi.fn() }));
vi.mock("../services/api/questionAnalytics", () => ({
  questionAnalyticsApi: { getMine: vi.fn(), getFounder: vi.fn() },
}));
vi.mock("../services/api/questionIntelligence", () => ({
  questionIntelligenceApi: { analyzeIncorrectAttempt: vi.fn() },
}));
vi.mock("../services/api/questionVisualization", () => ({
  generateQuestionVisualization: vi.fn(),
}));
vi.mock("../services/api/founderMissionControl", () => ({
  founderMissionControlApi: { getSnapshot: vi.fn(), getDirectory: vi.fn() },
}));
vi.mock("../services/api/request", () => ({ requestWithRetry: vi.fn() }));
vi.mock("../utils/offlineQuestionEvents", () => ({
  enqueueOfflineQuestionEvent: vi.fn(),
  flushOfflineQuestionEvents: vi.fn(),
  getOfflineQuestionEventState: vi.fn(),
}));

const analytics = (overrides: Record<string, unknown> = {}) => ({
  schema_version: "question-analytics.v1",
  window: { days: 30, started_at: "2026-01-01T00:00:00Z", ended_at: "2026-01-31T00:00:00Z" },
  privacy: { analytics_consent_granted: true, question_content_included: false },
  metrics: {
    attempts: { status: "ready", count: 4, distinct_questions: 2 },
    accuracy: { status: "ready", attempts: 4, passed: 2, rate: 0.5 },
    repeated_misconceptions: { status: "ready", misconceptions: [{ code: "dsa.two_pointers", occurrences: 2, questions: 1 }] },
    difficult_questions: { status: "ready", questions: [{ question_id: "q-1", attempts: 2, accuracy: 0.25 }] },
    repair_effectiveness: { status: "insufficient_data", rate: null, reason: "No linked repair pairs yet." },
    retention: { status: "insufficient_data", rate: null, reason: "No later-date attempts yet." },
    offline_sync: { status: "insufficient_data", observed_events: 0, reason: "No sync observations yet." },
    ...overrides,
  },
});

const intelligence = {
  user_id: "student-1",
  attempt_id: "attempt-1",
  status: "repair_pending" as const,
  diagnosis: {
    status: "observed",
    subject: "dsa.two_pointers",
    codes: ["dsa.two_pointers"],
    reason: "The persisted failure shows a pointer movement gap.",
    misconceptions: [{ name: "Pointer movement is not updated after a match" }],
  },
  repair: {
    status: "open",
    mission_id: "mission-1",
    plan: { steps: [{ step: 1, title: "Trace the pointers", description: "Work through a guided trace." }] },
  },
  retest: { required: true, status: "ready", independent: true, fresh_question: true, hints_allowed: false },
  visualization: {
    status: "available",
    question_id: "trusted-two-sum-1",
    content_version: "release-2026-01",
    binding: {
      question_id: "trusted-two-sum-1",
      content_version: "release-2026-01",
      input_source: "released_question.examples[0]",
    },
    request: {
      topic: "dsa.two_pointers",
      pattern: "dsa.two_pointers",
      input_data: { array: [3, 2, 4], target: 6 },
      speed: 1,
      playback: { mode: "manual", start_step: 0, loop: false },
    },
    context: {
      question_id: "trusted-two-sum-1",
      content_version: "release-2026-01",
      diagnosis_codes: ["dsa.two_pointers"],
      observed_failure: { passed_count: 0, total: 1, error_type: "wrong_answer" },
    },
    reason: "Bound to the released question input and observed failure context.",
  },
};

function renderNotebook(path = "/mistake-notebook") {
  return render(<MemoryRouter initialEntries={[path]}><MistakeNotebook /></MemoryRouter>);
}

beforeEach(() => {
  vi.clearAllMocks();
  localStorage.setItem("cookie_consent", "accepted");
  vi.mocked(useAuthStore).mockReturnValue({ user: { id: "student-1" }, loading: false } as never);
  vi.mocked(getOfflineQuestionEventState).mockResolvedValue({ total: 0, pending: 0, retrying: 0, quarantined: 0, nextRetryAt: null, capacity: 200, capacityRemaining: 200 });
  vi.mocked(enqueueOfflineQuestionEvent).mockResolvedValue({} as never);
  vi.mocked(flushOfflineQuestionEvents).mockResolvedValue({ acknowledged: 1, retried: 0, quarantined: 0, skipped: 0, remaining: 0 });
  vi.mocked(requestWithRetry).mockResolvedValue({ accepted: true } as never);
  vi.mocked(questionIntelligenceApi.analyzeIncorrectAttempt).mockResolvedValue(intelligence);
  vi.mocked(generateQuestionVisualization).mockResolvedValue({
    version: "question-visualization-v1",
    kind: "question_visualization",
    status: "ok",
    canonical_topic: "dsa.two_pointers",
    engine: "deterministic",
    algorithm: "Two Pointers",
    provenance: { engine: "deterministic", engine_version: "1", source: "test", trace_kind: "deterministic_algorithm", execution_verified: true, runtime_state_inferred: false },
    inputs: {},
    manipulation: { applied: false, parameters: {} },
    initial: {},
    steps: [{ action: "Initialize", variables: { left: 0, right: 3 } }],
    playback: { mode: "manual", loop: false, start_step: 0, speed: 1, speed_bounds: { min: 0.5, max: 2 }, step_count: 1, controls: ["next", "previous"] },
  });
});

describe("question intelligence student surfaces", () => {
  it("renders loading while the real student analytics request is pending", () => {
    vi.mocked(questionAnalyticsApi.getMine).mockReturnValue(new Promise(() => {}) as never);
    renderNotebook();
    expect(screen.getByText("Loading mistake evidence…")).toBeInTheDocument();
    expect(questionAnalyticsApi.getMine).toHaveBeenCalledWith(30, "granted");
  });

  it("renders an explicit insufficient-evidence state instead of a fabricated weakness", async () => {
    vi.mocked(questionAnalyticsApi.getMine).mockResolvedValue(analytics({
      attempts: { status: "insufficient_data", count: 1, reason: "Accuracy requires at least 3 persisted attempts." },
      accuracy: { status: "insufficient_data", rate: null, reason: "Accuracy requires at least 3 persisted attempts." },
      repeated_misconceptions: { status: "insufficient_data", misconceptions: [] },
      difficult_questions: { status: "insufficient_data", questions: [] },
    }) as never);
    renderNotebook();
    expect(await screen.findByText("Insufficient evidence")).toBeInTheDocument();
    expect(screen.queryByText("Server observed")).not.toBeInTheDocument();
  });

  it("wires a failed attempt through diagnosis, repair, visualization, and the independent retest CTA", async () => {
    vi.mocked(questionAnalyticsApi.getMine).mockResolvedValue(analytics() as never);
    renderNotebook("/mistake-notebook?attempt_id=attempt-1");

    expect(await screen.findByText("Pointer movement is not updated after a match")).toBeInTheDocument();
    expect(screen.getByText("Repair plan")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Start independent retest/i })).toHaveAttribute("href", "/repair/dsa.two_pointers?mission=mission-1");
    expect(await screen.findByText("Deterministic visual trace")).toBeInTheDocument();
    expect(questionIntelligenceApi.analyzeIncorrectAttempt).toHaveBeenCalledWith("attempt-1");
    expect(generateQuestionVisualization).toHaveBeenCalledWith(intelligence.visualization.request);
    expect(screen.getByText(/Bound to released question trusted-two-sum-1/)).toBeInTheDocument();
    expect(enqueueOfflineQuestionEvent).toHaveBeenCalled();
    expect(flushOfflineQuestionEvents).toHaveBeenCalled();
  });

  it("does not fabricate a visual trace when the server marks the released question unsupported", async () => {
    vi.mocked(questionAnalyticsApi.getMine).mockResolvedValue(analytics() as never);
    vi.mocked(questionIntelligenceApi.analyzeIncorrectAttempt).mockResolvedValue({
      ...intelligence,
      visualization: {
        status: "unsupported",
        question_id: "trusted-dbms-1",
        request: null,
        reason: "The released question has no explicit deterministic visualization pattern.",
        context: { question_id: "trusted-dbms-1", observed_failure: { error_type: "wrong_answer" } },
      },
    } as never);
    renderNotebook("/mistake-notebook?attempt_id=attempt-1");

    expect(await screen.findByText(/Visual trace unavailable for this diagnosis/)).toHaveTextContent(
      "The released question has no explicit deterministic visualization pattern.",
    );
    expect(generateQuestionVisualization).not.toHaveBeenCalled();
  });

  it("sends the queued event idempotency key to the analytics endpoint", async () => {
    vi.mocked(questionAnalyticsApi.getMine).mockResolvedValue(analytics() as never);
    vi.mocked(flushOfflineQuestionEvents).mockImplementation(async (_owner, send) => {
      await send(
        {
          event_type: "mistake_notebook_viewed",
          kind: "question",
          occurred_at: "2026-01-01T00:00:00.000Z",
          payload: { surface: "mistake_notebook" },
          idempotency_key: "offline-event-42",
          analytics_consent: "granted",
        },
        {} as never,
      );
      return { acknowledged: 1, retried: 0, quarantined: 0, skipped: 0, remaining: 0 };
    });
    renderNotebook();

    await waitFor(() => expect(requestWithRetry).toHaveBeenCalled());
    const [, options] = vi.mocked(requestWithRetry).mock.calls[0];
    expect(JSON.parse(String(options?.body))).toMatchObject({ idempotency_key: "offline-event-42" });
  });

  it("renders the API error state without hiding the notebook route", async () => {
    vi.mocked(questionAnalyticsApi.getMine).mockRejectedValue(new Error("Question analytics unavailable"));
    renderNotebook();
    expect(await screen.findByRole("alert")).toHaveTextContent("Question analytics unavailable");
    expect(screen.getByRole("heading", { name: "Mistake Notebook" })).toBeInTheDocument();
  });
});

describe("founder question analytics surface", () => {
  beforeEach(() => {
    vi.mocked(founderMissionControlApi.getSnapshot).mockResolvedValue({
      overview: { metrics: { registered_users: 8, today_signups: 1, period_signups: 2, verified_accounts: 7, page_views: 20, today_views: 2, active_registered: 5, recent_registered: 2, recent_views: 3, anonymous_views: 1, learning_attempts: 12, active_learners: 5, first_view: null }, daily: [], pages: [], countries: [], devices: [], sources: [], hourly: [], plans: [], activities: [] },
      runtime: {},
      revenue: {},
      errors: {},
      fetchedAt: "2026-01-31T00:00:00Z",
    } as never);
    vi.mocked(founderMissionControlApi.getDirectory).mockResolvedValue({ total: 0, page: 1, limit: 20, users: [] } as never);
  });

  it("renders real privacy-safe founder metrics and explicit unavailable values", async () => {
    vi.mocked(questionAnalyticsApi.getFounder).mockResolvedValue(analytics({
      attempts: { status: "ready", count: 12 },
      accuracy: { status: "ready", rate: 0.75 },
      repair_effectiveness: { status: "insufficient_data", rate: null, reason: "No repair pairs in the window." },
      retention: { status: "ready", rate: 0.5 },
      offline_sync: { status: "insufficient_data", observed_events: 0, reason: "No consented sync observations." },
    }) as never);
    vi.mocked(useAuthStore).mockReturnValue({ user: { id: "admin-1", is_admin: true, role: "admin" }, loading: false } as never);
    render(<MemoryRouter><AdminDashboard /></MemoryRouter>);
    expect(await screen.findByText("Question intelligence")).toBeInTheDocument();
    expect(screen.getByText("75.0%")).toBeInTheDocument();
    expect(screen.getAllByText("Unavailable").length).toBeGreaterThan(0);
    expect(questionAnalyticsApi.getFounder).toHaveBeenCalledWith(30, "granted");
  });

  it("does not call founder analytics without explicit consent and states why", async () => {
    localStorage.removeItem("cookie_consent");
    vi.mocked(useAuthStore).mockReturnValue({ user: { id: "admin-1", is_admin: true, role: "admin" }, loading: false } as never);
    render(<MemoryRouter><AdminDashboard /></MemoryRouter>);
    expect(await screen.findByText(/Explicit analytics consent is required/)).toBeInTheDocument();
    expect(questionAnalyticsApi.getFounder).not.toHaveBeenCalled();
  });
});
