// @vitest-environment jsdom
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes, useNavigate } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import QuestionWorkspace from "./QuestionWorkspace";
import { questionIntelligenceApi } from "../services/api/questionIntelligence";
import { requestWithRetry } from "../services/api/request";

const api = vi.hoisted(() => ({
  getWorkspace: vi.fn(),
  generateVisualization: vi.fn(),
  getAttemptEvidence: vi.fn(),
  analyzeIncorrectAttempt: vi.fn(),
  getHint: vi.fn(),
  submitAnswer: vi.fn(),
}));

const persist = vi.hoisted(() => vi.fn());

vi.mock("../services/api/questionIntelligence", () => ({ questionIntelligenceApi: api }));
vi.mock("../services/api/request", () => ({ requestWithRetry: persist }));
vi.mock("../hooks/usePageMeta", () => ({ usePageMeta: vi.fn() }));
vi.mock("../hooks/useReducedMotion", () => ({ default: () => true }));
vi.mock("framer-motion", () => ({
  motion: {
    main: ({ children, ...props }: any) => <main {...props}>{children}</main>,
  },
}));
vi.mock("../components/question-intelligence/QuestionWorkspacePanels", () => ({
  default: (props: any) => (
    <section data-testid="workspace-panels">
      <h2>{props.question.title}</h2>
      <button type="button" onClick={props.requestHint}>Request hint</button>
      <button type="button" onClick={() => props.onEditorResult({
        submission_id: "submission-1",
        solved: true,
        learning: { event_id: "event-id-is-not-an-attempt" },
      })}>Submit successful code</button>
      <button type="button" onClick={() => props.onEditorResult({
        submission_id: "submission-failed",
        solved: false,
        learning: { event_id: "event-id-is-not-an-attempt" },
      })}>Submit failed code</button>
      <span data-testid="attempt-id">{props.attemptId || "no-attempt"}</span>
      <span data-testid="analysis-status">{props.analysis?.status || "no-analysis"}</span>
      {props.visualizationLoading && <span>visual loading</span>}
      {props.visualization && <span>visual ready</span>}
    </section>
  ),
}));

const question = (id: string, title = `Question ${id}`) => ({
  id,
  title,
  question_title: title,
  question: "Return the correct result.",
  type: "coding",
  difficulty: "medium",
  topic: "arrays",
  examples: [{ input: "[1, 2]", output: "3" }],
  constraints: ["Use the released input contract."],
  content_version: "release-v1",
});

const workspace = (id: string) => ({
  question: question(id),
  visualization: {
    available: true,
    request: {
      topic: "dsa.two_pointers",
      pattern: "dsa.two_pointers",
      input_data: { array: [1, 2], target: 3 },
    },
  },
});

const visual = {
  version: "question-visualization-v1",
  kind: "question_visualization" as const,
  status: "ok" as const,
  canonical_topic: "dsa.two_pointers",
  engine: "deterministic",
  algorithm: "Two pointers",
  provenance: {
    engine: "deterministic",
    engine_version: "1",
    source: "released-question",
    trace_kind: "deterministic_algorithm" as const,
    execution_verified: true,
    runtime_state_inferred: false,
  },
  inputs: { array: [1, 2], target: 3 },
  manipulation: { applied: false, parameters: {} },
  initial: {},
  steps: [{ action: "Compare" }],
  playback: {
    mode: "manual" as const,
    loop: false,
    start_step: 0,
    speed: 1,
    speed_bounds: { min: 0.5, max: 2 },
    step_count: 1,
    controls: ["next"],
  },
};

function renderWorkspace(path = "/question-workspace/q-1") {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <Routes>
        <Route path="/question-workspace/:questionId" element={<QuestionWorkspace />} />
      </Routes>
    </MemoryRouter>,
  );
}

beforeEach(() => {
  vi.clearAllMocks();
  api.getWorkspace.mockResolvedValue(workspace("q-1"));
  api.generateVisualization.mockResolvedValue(visual);
  api.getHint.mockResolvedValue({ hint: "Name the invariant." });
  persist.mockResolvedValue({ attempt: { attempt_id: "attempt-1", passed: false } });
});

describe("QuestionWorkspace end-to-end orchestration", () => {
  it("loads released content and visual evidence, and exposes a retryable load failure", async () => {
    api.getWorkspace.mockRejectedValueOnce(new Error("Temporary release service outage"));
    renderWorkspace();

    expect(await screen.findByRole("heading", { name: "Question workspace unavailable" })).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Retry" }));

    expect(await screen.findByTestId("workspace-panels")).toHaveTextContent("Question q-1");
    expect(api.getWorkspace).toHaveBeenCalledTimes(2);
    expect(api.generateVisualization).toHaveBeenCalledWith(expect.objectContaining({
      pattern: "dsa.two_pointers",
    }));
    expect(await screen.findByText("visual ready")).toBeInTheDocument();
  });

  it("persists a coding submission before diagnosis and skips diagnosis for an accepted result", async () => {
    persist.mockResolvedValue({ attempt: { attempt_id: "attempt-success", passed: true } });
    renderWorkspace();
    await screen.findByTestId("workspace-panels");

    fireEvent.click(screen.getByRole("button", { name: "Submit successful code" }));

    await waitFor(() => expect(screen.getByTestId("analysis-status")).toHaveTextContent("not_incorrect"));
    expect(persist).toHaveBeenCalledWith("/api/v1/question-learning/attempts", expect.objectContaining({
      method: "POST",
      body: JSON.stringify({ submission_id: "submission-1" }),
    }));
    expect(api.analyzeIncorrectAttempt).not.toHaveBeenCalled();
    expect(screen.getByTestId("attempt-id")).toHaveTextContent("attempt-success");
    expect(screen.getByTestId("attempt-id")).not.toHaveTextContent("event-id-is-not-an-attempt");
  });

  it("sends only a persisted failed attempt to diagnosis and ignores the event ID", async () => {
    persist.mockResolvedValue({ attempt: { attempt_id: "attempt-failed", passed: false } });
    api.analyzeIncorrectAttempt.mockResolvedValue({
      user_id: "student-1",
      attempt_id: "attempt-failed",
      status: "repair_pending",
      diagnosis: { subject: "dsa.two_pointers" },
      repair: { mission_id: "mission-1" },
      retest: { status: "ready" },
      visualization: { status: "unsupported", reason: "No bound trace for this attempt." },
    });
    renderWorkspace();
    await screen.findByTestId("workspace-panels");

    fireEvent.click(screen.getByRole("button", { name: "Submit failed code" }));

    await waitFor(() => expect(api.analyzeIncorrectAttempt).toHaveBeenCalledWith("attempt-failed"));
    expect(api.analyzeIncorrectAttempt).not.toHaveBeenCalledWith("event-id-is-not-an-attempt");
    expect(screen.getByTestId("attempt-id")).toHaveTextContent("attempt-failed");
  });

  it("does not let a late question response replace the newly selected question", async () => {
    let resolveFirst!: (value: ReturnType<typeof workspace>) => void;
    api.getWorkspace.mockImplementation((id: string) => id === "q-1"
      ? new Promise((resolve) => { resolveFirst = resolve; })
      : Promise.resolve(workspace("q-2")));

    function Navigator() {
      const navigate = useNavigate();
      return <><button type="button" onClick={() => navigate("/question-workspace/q-2")}>Open q-2</button><QuestionWorkspace /></>;
    }

    render(
      <MemoryRouter initialEntries={["/question-workspace/q-1"]}>
        <Routes><Route path="/question-workspace/:questionId" element={<Navigator />} /></Routes>
      </MemoryRouter>,
    );

    fireEvent.click(screen.getByRole("button", { name: "Open q-2" }));
    expect(await screen.findByTestId("workspace-panels")).toHaveTextContent("Question q-2");
    resolveFirst(workspace("q-1"));
    await waitFor(() => expect(screen.queryByRole("heading", { name: "Question q-1", level: 1 })).not.toBeInTheDocument());
  });
});
