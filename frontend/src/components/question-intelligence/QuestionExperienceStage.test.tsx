// @vitest-environment jsdom
import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import QuestionExperienceStage from "./QuestionExperienceStage";
import type { QuestionVisualizationResponse } from "../../services/api/questionVisualization";

function visualization(canonical_topic: string, algorithm: string, step: Record<string, unknown>): QuestionVisualizationResponse {
  return {
    version: "test-v1",
    kind: "question_visualization",
    status: "ok",
    canonical_topic,
    engine: "deterministic-test-engine",
    algorithm,
    provenance: {
      engine: "deterministic-test-engine",
      engine_version: "test-v1",
      source: "test-fixture",
      trace_kind: "deterministic_algorithm",
      execution_verified: true,
      runtime_state_inferred: false,
    },
    inputs: {},
    manipulation: { applied: false, parameters: {} },
    initial: {},
    steps: [step],
    playback: {
      mode: "manual",
      loop: false,
      start_step: 0,
      speed: 1,
      speed_bounds: { min: 0.5, max: 2 },
      step_count: 1,
      controls: ["previous", "next"],
    },
  };
}

describe("QuestionExperienceStage", () => {
  it("renders the shared array/pointer experience from server state", () => {
    render(<QuestionExperienceStage visualization={visualization("dsa.two_pointers", "two_pointers", { event: "move", values: [2, 4, 7], left: 0, right: 2 })} step={{ event: "move", values: [2, 4, 7], left: 0, right: 2 }} stepIndex={0} />);

    expect(screen.getByLabelText("Array and pointer visualization")).toBeInTheDocument();
    expect(screen.getByText("left")).toBeInTheDocument();
    expect(screen.getByText("right")).toBeInTheDocument();
    expect(screen.getByText(/Runtime-verified evidence/)).toBeInTheDocument();
    expect(screen.getByText(/Recorded by the server/)).toBeInTheDocument();
  });

  it.each([
    ["sql.joins.row_match", "row_match", { event: "compare", headers: ["id", "name"], rows: [[1, "Asha"]], match: true }, "SQL table and join visualization", "Asha"],
    ["os.scheduling", "round_robin", { event: "run", process: "P1", start: 0, end: 2, queue: ["P2"] }, "Operating system scheduling visualization", "P1"],
    ["cn.networking", "packet_flow", { event: "forward", path: ["Client", "Router", "Server"], protocol: "TCP" }, "Networking packet flow visualization", "Router"],
    ["dsa.graphs.bfs", "bfs", { event: "visit", node: "B", visited: ["A", "B"], queue: ["C"] }, "Tree and graph traversal visualization", "Current node: B"],
    ["aptitude.percent", "percentage", { event: "multiply", formula: "base × rate", rows: [["base", 80], ["rate", 25]] }, "Formula and math visualization", "base × rate"],
    ["verbal.star", "evidence_map", { event: "support", situation: "Missed a deadline", action: "Changed the review cadence", result: "Delivery recovered" }, "Reasoning and verbal evidence map", "Changed the review cadence"],
  ] as const)("renders the %s concept-specific view", (topic, algorithm, step, label, expected) => {
    const view = visualization(topic, algorithm, step);
    const { unmount } = render(<QuestionExperienceStage visualization={view} step={step} stepIndex={1} />);

    expect(screen.getByLabelText(label)).toBeInTheDocument();
    expect(screen.getByLabelText(label)).toHaveTextContent(expected);
    expect(screen.getByText(/Runtime-verified evidence/)).toBeInTheDocument();
    unmount();
  });

  it("does not expose answer-shaped fields in the shared evidence view", () => {
    const step = { event: "calculate", rows: [["answer", 42], ["visible_state", 7]], expected: "42" };
    render(<QuestionExperienceStage visualization={visualization("aptitude.percent", "percentage", step)} step={step} stepIndex={0} />);

    expect(screen.queryByText("42")).not.toBeInTheDocument();
    expect(screen.getByText("7")).toBeInTheDocument();
  });

  it("renders an animated domain storyboard for conceptual questions without inventing state", () => {
    const view = visualization("sql.relational_operation", "Relational operation map", {
      kind: "combine",
      focus: "join cardinality",
      message: "Match keys and preserve the stated row semantics.",
      state: "conceptual_model",
    });
    view.provenance.trace_kind = "conceptual_model" as typeof view.provenance.trace_kind;
    view.provenance.execution_verified = false;
    view.steps = [
      { kind: "relations", focus: "relation schema", message: "Identify the relations." },
      { kind: "combine", focus: "join cardinality", message: "Match the keys." },
      { kind: "aggregate", focus: "group and project", message: "Project only after the row set is correct." },
    ];
    view.playback.step_count = view.steps.length;

    render(<QuestionExperienceStage visualization={view} step={view.steps[1]} stepIndex={1} />);

    expect(screen.getByLabelText("Sql concept animation")).toBeInTheDocument();
    expect(screen.getByText("Concept storyboard")).toBeInTheDocument();
    expect(screen.getAllByText("join cardinality").length).toBeGreaterThan(0);
    expect(screen.getByText("Current lens")).toBeInTheDocument();
  });

  it("keeps conceptual evidence visibly separate from runtime evidence", () => {
    const view = visualization("dsa.two_pointers", "two_pointers", { event: "move", values: [1, 3], left: 0, right: 1 });
    view.provenance.execution_verified = false;
    view.provenance.trace_kind = "conceptual_model" as typeof view.provenance.trace_kind;

    render(<QuestionExperienceStage visualization={view} step={view.steps[0]} stepIndex={0} />);

    expect(screen.getByText("Conceptual")).toBeInTheDocument();
    expect(screen.getByText(/Conceptual teaching model/)).toBeInTheDocument();
    expect(screen.getByText(/not execution of your code/)).toBeInTheDocument();
  });

  it("renders the conceptual checkpoint without turning it into an answer check", () => {
    const view = visualization("sql.relational_operation", "Relational operation map", { kind: "select", message: "Keep the row set visible." });
    view.provenance.execution_verified = false;
    view.provenance.trace_kind = "conceptual_model" as typeof view.provenance.trace_kind;
    view.interaction = {
      family: "sql.relational",
      checkpoint_prompts: [
        { step: 1, prompt: "Which rows survive the stated predicate?" },
      ],
      evidence_boundary: "conceptual_only",
    };

    render(<QuestionExperienceStage visualization={view} step={view.steps[0]} stepIndex={0} />);

    expect(screen.getByText("Predict before advancing")).toBeInTheDocument();
    expect(screen.getByText("Which rows survive the stated predicate?")).toBeInTheDocument();
    expect(screen.getByText(/not answer validation, not sent to the server, and does not change mastery/)).toBeInTheDocument();
  });

  it("saves and clears a private prediction without validating or persisting mastery", () => {
    const view = visualization("sql.relational_operation", "Relational operation map", { kind: "select", message: "Keep the row set visible." });
    view.provenance.execution_verified = false;
    view.provenance.trace_kind = "conceptual_model" as typeof view.provenance.trace_kind;
    view.interaction = {
      family: "sql.relational",
      checkpoint_prompts: [
        { step: 1, prompt: "Which rows survive the stated predicate?", choices: ["Only matching rows", "Every row"] },
      ],
      evidence_boundary: "conceptual_only",
    };

    render(<QuestionExperienceStage visualization={view} step={view.steps[0]} stepIndex={0} />);

    const input = screen.getByRole("textbox", { name: "Or write your own prediction" });
    fireEvent.click(screen.getByRole("radio", { name: "Only matching rows" }));
    expect(input).toHaveValue("Only matching rows");
    fireEvent.change(input, { target: { value: "Only rows that satisfy the predicate." } });
    fireEvent.click(screen.getByRole("button", { name: "Save prediction" }));

    expect(screen.getByRole("status")).toHaveTextContent("Saved privately");
    expect(screen.getByText(/not answer validation, not sent to the server, and does not change mastery/)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Clear" }));
    expect(input).toHaveValue("");
    expect(screen.queryByRole("status")).not.toBeInTheDocument();
  });

  it("resets the local prediction when the conceptual step changes", () => {
    const view = visualization("dsa.two_pointers", "two_pointers", { kind: "compare", message: "Compare the active pointers." });
    view.provenance.execution_verified = false;
    view.provenance.trace_kind = "conceptual_model" as typeof view.provenance.trace_kind;
    view.steps = [
      { kind: "compare", focus: "Compare the active pointers." },
      { kind: "move", focus: "Move the pointer that preserves the invariant." },
    ];
    view.playback.step_count = view.steps.length;
    view.interaction = {
      family: "dsa.pointer",
      checkpoint_prompts: [
        { step: 1, prompt: "What should you compare first?" },
        { step: 2, prompt: "Which pointer can move safely?" },
      ],
      evidence_boundary: "conceptual_only",
    };

    const { rerender } = render(<QuestionExperienceStage visualization={view} step={view.steps[0]} stepIndex={0} />);
    const input = screen.getByRole("textbox", { name: "Write your prediction" });
    fireEvent.change(input, { target: { value: "Compare both ends." } });

    rerender(<QuestionExperienceStage visualization={view} step={view.steps[1]} stepIndex={1} />);

    expect(screen.getByText("Which pointer can move safely?")).toBeInTheDocument();
    expect(screen.getByRole("textbox", { name: "Write your prediction" })).toHaveValue("");
  });
});

