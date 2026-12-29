// @vitest-environment jsdom
import { fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import QuestionWorkspacePanels, { type QuestionWorkspacePanelsProps } from "./QuestionWorkspacePanels";
import type { QuestionVisualizationResponse } from "../../services/api/questionVisualization";

vi.mock("../leetcode/LeetCodeEditorPanel", () => ({
  default: () => <div data-testid="leetcode-editor">Existing compiler/editor</div>,
}));

vi.mock("./QuestionExperienceStage", () => ({
  default: ({ step }: { step: Record<string, unknown> }) => <div aria-label="shared question visual">{String(step.event || "server step")}</div>,
  getVisualizationEvidenceMode: (view: QuestionVisualizationResponse) => view.provenance.execution_verified ? "runtime" : "static",
}));

const visualization: QuestionVisualizationResponse = {
  version: "question-visualization-v1",
  kind: "question_visualization",
  status: "ok",
  canonical_topic: "dsa.two_pointers",
  engine: "deterministic",
  algorithm: "Two pointers",
  provenance: {
    engine: "deterministic",
    engine_version: "1",
    source: "server-fixture",
    trace_kind: "deterministic_algorithm",
    execution_verified: false,
    runtime_state_inferred: false,
  },
  inputs: {},
  manipulation: { applied: false, parameters: {} },
  initial: {},
  steps: [
    { event: "move", values: [2, 4, 7], left: 0, right: 2 },
    { event: "compare", values: [2, 4, 7], left: 1, right: 2 },
  ],
  playback: { mode: "manual", loop: false, start_step: 0, speed: 1, speed_bounds: { min: 0.5, max: 2 }, step_count: 1, controls: ["next"] },
};

const runtimeVisualization: QuestionVisualizationResponse = {
  ...visualization,
  inputs: { array: [2, 4, 7], target: 9 },
  provenance: { ...visualization.provenance, execution_verified: true },
};

function makeProps(overrides: Partial<QuestionWorkspacePanelsProps> = {}): QuestionWorkspacePanelsProps {
  return {
    question: { id: "q-1", question: "Find the pair", question_title: "Two pointers", type: "coding", difficulty: "easy", topic: "arrays", examples: [{ input: "[2, 4]", output: "6" }] },
    questionId: "q-1",
    isCodingQuestion: true,
    statement: "Find the pair that reaches the target.",
    constraints: ["Use the visible input contract."],
    examples: [{ input: "[2, 4]", output: "6" }],
    answer: "",
    setAnswer: vi.fn(),
    submission: null,
    submitting: false,
    onSubmitAnswer: vi.fn(),
    onEditorResult: vi.fn(),
    hints: ["Start by naming the invariant."],
    hintLoading: false,
    hintError: "",
    requestHint: vi.fn(),
    visualization,
    visualizationLoading: false,
    visualizationError: "",
    visualStep: 0,
    setVisualStep: vi.fn(),
    isPlaying: false,
    setIsPlaying: vi.fn(),
    playbackSpeed: 1,
    setPlaybackSpeed: vi.fn(),
    onManipulateVisualization: vi.fn(),
    visualizationManipulationLoading: false,
    traceQuestionId: "q-1",
    traceVersion: "release-v1",
    analysis: null,
    analysisLoading: false,
    analysisError: "",
    attemptId: "",
    retestHref: null,
    submissionError: "",
    ...overrides,
  };
}

function renderPanels(props: QuestionWorkspacePanelsProps) {
  return render(<MemoryRouter><QuestionWorkspacePanels {...props} /></MemoryRouter>);
}

describe("QuestionWorkspacePanels", () => {
  it("keeps Solve/Run as the entry point and switches to the shared visual experience", async () => {
    const props = makeProps();
    renderPanels(props);

    expect(screen.getByRole("tab", { name: /Solve \/ Run/i })).toHaveAttribute("aria-selected", "true");
    expect(screen.getByText("Read the problem before touching the editor")).toBeInTheDocument();
    expect(screen.getByTestId("leetcode-editor")).toBeInTheDocument();

    await screen.getByRole("tab", { name: "Visualize" }).click();
    expect(screen.getByText("See the concept, then predict the next move")).toBeInTheDocument();
    expect(screen.getByText("Static deterministic trace.")).toBeInTheDocument();
    expect(screen.getByText("Keep the prompt in view while you trace")).toBeInTheDocument();
    expect(screen.getByText("Find the pair that reaches the target.")).toBeInTheDocument();
    expect(screen.getByLabelText("shared question visual")).toHaveTextContent("move");
    expect(screen.getByRole("button", { name: "Replay visual trace" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Go to visual step 1/ })).toBeInTheDocument();
    expect(screen.getByRole("progressbar", { name: "Visual trace progress" })).toHaveAttribute("aria-valuenow", "1");
    expect(screen.getByLabelText("Speed")).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText("Speed"), { target: { value: "2" } });
    expect(props.setPlaybackSpeed).toHaveBeenCalledWith(2);
  });

  it("connects an observed failure to repair, independent retest, and outcome states", async () => {
    renderPanels(makeProps({
      analysis: {
        user_id: "student-1",
        attempt_id: "attempt-1",
        status: "repair_pending",
        diagnosis: { subject: "dsa.two_pointers", reason: "The pointer invariant was not maintained.", misconceptions: [{ name: "Pointer invariant drift" }], codes: ["dsa.two_pointers"] },
        repair: { mission_id: "mission-1", plan: { steps: [{ step: 1, title: "Trace the invariant", description: "Re-run the pointer decision." }] } },
        retest: { status: "ready", independent: true },
        mastery: { status: "pending" },
        srs: { status: "scheduled", next_review_at: "2026-01-02" },
        readiness: { status: "developing" },
      },
      attemptId: "attempt-1",
      retestHref: "/repair/dsa.two_pointers?mission=mission-1",
    }));

    await screen.getByRole("tab", { name: "Debug" }).click();
    expect(screen.getByText("Pointer invariant drift")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Start independent retest/i })).toHaveAttribute("href", "/repair/dsa.two_pointers?mission=mission-1");
    expect(screen.getByText("scheduled")).toBeInTheDocument();
    expect(screen.getByText("developing")).toBeInTheDocument();
  });

  it("replays only visible runtime inputs through the server-owned engine", async () => {
    const onManipulateVisualization = vi.fn();
    renderPanels(makeProps({ visualization: runtimeVisualization, onManipulateVisualization }));

    await screen.getByRole("tab", { name: "Visualize" }).click();
    expect(screen.getByLabelText("Visible input manipulation")).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText("Visible array values"), { target: { value: "1, 3, 5" } });
    fireEvent.click(screen.getByRole("button", { name: "Replay input" }));
    expect(onManipulateVisualization).toHaveBeenCalledWith({ array: [1, 3, 5], target: 9 });
  });

  it("keeps diagnostics source-linked and never renders answer-shaped fields", async () => {
    renderPanels(makeProps({
      submission: {
        passed: false,
        score: 0,
        error: "Syntax error",
        expected: "secret answer",
        diagnostic: { line: 12, column: 4, message: "Unexpected token" },
      },
    }));

    await screen.getByRole("tab", { name: "AST" }).click();
    expect(screen.getByText(/Static source inspection is waiting/i)).toBeInTheDocument();
    await screen.getByRole("tab", { name: "Debug" }).click();
    expect(screen.getByText("Source-linked diagnostic")).toBeInTheDocument();
    expect(screen.getByText("12")).toBeInTheDocument();
    expect(screen.queryByText("secret answer")).not.toBeInTheDocument();

    await screen.getByRole("tab", { name: "Submit" }).click();
    expect(screen.getByText("Server marked this attempt incorrect")).toBeInTheDocument();
    expect(screen.getByText(/private tests and answer keys stay server-side/i)).toBeInTheDocument();
  });
});
