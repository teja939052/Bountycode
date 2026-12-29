import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

const mocks = vi.hoisted(() => ({
  api: {
    lessons: { get: vi.fn() },
    lessonRuntime: {
      startSession: vi.fn(),
      submitInteraction: vi.fn(),
      getSimulationView: vi.fn(),
    },
  },
  widgetProps: { current: null as Record<string, unknown> | null },
  learningContext: vi.fn(),
  studyToday: vi.fn(),
}));

vi.mock("../services/api", () => ({ default: mocks.api }));
vi.mock("../services/api/lessons", () => ({ lessonsApi: { learningContext: mocks.learningContext } }));
vi.mock("../services/api/request", () => ({ requestWithRetry: mocks.studyToday }));
vi.mock("../components/design-system/Button", () => ({
  Button: ({ children, ...props }: { children?: React.ReactNode } & Record<string, unknown>) => (
    <button {...props}>{children}</button>
  ),
}));
vi.mock("../components/design-system/Card", () => ({
  Card: ({ children, ...props }: { children?: React.ReactNode } & Record<string, unknown>) => (
    <div {...props}>{children}</div>
  ),
}));
vi.mock("../components/widgets/widgetRegistry", () => ({
  WIDGET_REGISTRY: {
    code_sandbox: { component: () => <button type="button">Submit code</button> },
    execution_lab: {
      component: (props: Record<string, unknown>) => {
        mocks.widgetProps.current = props;
        const action = props.onAction as (action: string) => void;
        const finish = props.onComplete as (() => void) | undefined;
        const view = props.simulationView as { output?: unknown[] } | null;
        return finish ? <><output>{view?.output?.join(", ")}</output><button onClick={finish}>Finish trace</button></>
          : <button onClick={() => action("step_forward")}>Next line</button>;
      },
    },
  },
}));
vi.mock("../components/widgets/DecisionCard", () => ({
  default: ({ onAction }: { onAction: (action: string, payload: Record<string, unknown>) => void }) => (
    <button type="button" onClick={() => onAction("answer", { answer: "correct" })}>
      Submit guided answer
    </button>
  ),
}));
vi.mock("../components/learning/GuideCreature", () => ({ default: () => null }));

import LessonLab from "./LessonLab";

const lesson = {
  id: "percentages-01",
  slug: "percentages-01",
  title: "Percentages",
  concept: "Percent change",
  mental_model: "A percentage is a part of a whole.",
  canonical_skill: "aptitude.percentages",
  estimated_minutes: 10,
  diamonds: 25,
  steps: [{ id: "predict-1", step_type: "predict", title: "Predict the change", options: [{ id: "correct", text: "The value increases" }], correct_index: 0 }],
};

function renderLesson() {
  return render(
    <MemoryRouter initialEntries={["/lab/percentages-01"]}>
      <Routes><Route path="/lab/:slug" element={<LessonLab />} /></Routes>
    </MemoryRouter>,
  );
}

describe("LessonLab learning contract", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mocks.widgetProps.current = null;
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: true, json: async () => lesson }));
    mocks.api.lessonRuntime.startSession.mockResolvedValue({
      session_id: "session-1",
      student_id: "student-1",
      current_step_index: 0,
      state: "presenting",
      completed: false,
    });
    mocks.api.lessonRuntime.submitInteraction.mockResolvedValue({ correct: true, score: 10, max_score: 10, feedback: "Correct", next_state: "completed", misconception_id: null });
    mocks.learningContext.mockResolvedValue({ skill_id: "aptitude.percentages", status: "available", assessment_available: 1, open_repair_count: 0, mastery: null });
    mocks.studyToday.mockResolvedValue({ missions: [], revision: 1, next_action_id: null });
  });

  it("keeps the last trace output visible before opening the saved next step", async () => {
    const user = userEvent.setup();
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: true, json: async () => ({
      ...lesson,
      steps: [{ id: "trace", step_type: "visual_lab", title: "Trace a copy",
        widget_id: "execution_lab", simulation_engine_id: "programming_state_v1" }, ...lesson.steps],
    }) }));
    mocks.api.lessonRuntime.getSimulationView.mockResolvedValueOnce({ view: { status: "running" } })
      .mockResolvedValueOnce({ view: { status: "halted", output: [18, 10] } });
    mocks.api.lessonRuntime.submitInteraction.mockResolvedValueOnce({
      correct: null, current_step_index: 1, completed: false, next_state: "presenting",
    });

    renderLesson();
    await user.click(await screen.findByRole("button", { name: "Next line" }));
    expect(await screen.findByRole("status")).toHaveTextContent("18, 10");
    expect(screen.getByRole("heading", { name: "Trace a copy" })).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Finish trace" }));
    expect(await screen.findByRole("heading", { name: "Predict the change" })).toBeInTheDocument();
    expect(mocks.api.lessonRuntime.submitInteraction).toHaveBeenCalledTimes(1);
  });

  it("shows independent evidence after a formative lesson completes", async () => {
    const user = userEvent.setup();
    renderLesson();
    await user.click(await screen.findByRole("button", { name: "Submit guided answer" }));
    expect(await screen.findByText(/Independent evidence is still needed/)).toBeInTheDocument();
    expect(screen.queryByText(/You've mastered/)).not.toBeInTheDocument();
    expect(await screen.findByRole("link", { name: /Start or resume independent check/ })).toHaveAttribute("href", "/prepare/assessment/aptitude.percentages");
    expect(mocks.learningContext).toHaveBeenCalledWith("percentages-01");
  });

  it("does not offer an unbound scored Java check as a working assessment", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: true, json: async () => ({
      ...lesson,
      id: "java.boilerplate.01",
      steps: [{ id: "construct", step_type: "assessment", title: "Build Java code",
        widget_id: "code_sandbox", scored: true,
        assessment_ref: "java.boilerplate.01.construct.assess",
        simulation_parameters: { language: "java", starter_code: "public class Main {}" } }],
    }) }));
    renderLesson();
    expect(await screen.findByRole("status")).toHaveTextContent("awaiting a reviewed assessment");
    expect(screen.queryByRole("button", { name: "Submit code" })).not.toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Return to Today" })).toHaveAttribute("href", "/today");
  });

  it("starts by module ID and resumes the server-owned step", async () => {
    const resumedLesson = {
      ...lesson,
      steps: [
        lesson.steps[0],
        {
          id: "build-1",
          step_type: "build",
          title: "Build the change",
          widget_id: "execution_lab",
          simulation_engine_id: "programming_state_v1",
          simulation_parameters: { program: [{ op: "halt" }] },
        },
      ],
    };
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: true, json: async () => resumedLesson }));
    mocks.api.lessonRuntime.startSession.mockResolvedValue({
      session_id: "session-1",
      student_id: "student-1",
      current_step_index: 1,
      state: "presenting",
      completed: false,
    });
    mocks.api.lessonRuntime.getSimulationView.mockResolvedValue({
      view: { status: "paused", current_line: 3, variables: { total: 42 } },
    });

    renderLesson();

    expect(await screen.findByRole("heading", { name: "Build the change" })).toBeInTheDocument();
    expect(mocks.api.lessonRuntime.startSession).toHaveBeenCalledWith("percentages-01");
    await waitFor(() => {
      expect(mocks.api.lessonRuntime.getSimulationView).toHaveBeenCalledWith(
        "session-1",
        "student-1",
        "percentages-01_step_1",
      );
      expect(mocks.widgetProps.current).toMatchObject({
        simulationView: { status: "paused", current_line: 3, variables: { total: 42 } },
        sessionId: "session-1",
        sessionStudentId: "student-1",
      });
    });
  });

  it("shows a preserved-progress version conflict to the learner", async () => {
    mocks.api.lessonRuntime.startSession.mockRejectedValue(
      new Error("Existing lesson progress needs content migration; no progress was discarded"),
    );
    renderLesson();
    expect(await screen.findByRole("alert")).toHaveTextContent("no progress was discarded");
    expect(screen.getByRole("heading", { name: "Predict the change" })).toBeInTheDocument();
  });

  it("advances an explanatory notebook step through the canonical runtime", async () => {
    const user = userEvent.setup();
    const notebookLesson = {
      ...lesson,
      steps: [
        {
          id: "why-1",
          step_type: "explain",
          title: "Why this matters",
          content: "A percentage compares a part with a whole.",
          widget_id: "execution_lab",
          simulation_engine_id: "programming_state_v1",
          simulation_parameters: { program: [{ op: "halt" }] },
        },
        { id: "predict-1", step_type: "predict", title: "Predict the change", options: [{ id: "correct", text: "The value increases" }], correct_index: 0 },
      ],
    };
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: true, json: async () => notebookLesson }));
    mocks.api.lessonRuntime.submitInteraction.mockResolvedValue({
      correct: null,
      score: 0,
      max_score: 0,
      feedback: "Teaching step completed.",
      next_state: "presenting",
      current_step_index: 1,
      completed: false,
      misconception_id: null,
    });

    renderLesson();

    expect(await screen.findByRole("heading", { name: "Why this matters" })).toBeInTheDocument();
    expect(mocks.widgetProps.current).toMatchObject({
      parameters: { program: [{ op: "halt" }] },
      sessionId: "session-1",
      sessionStudentId: "student-1",
    });
    await user.click(screen.getByRole("button", { name: "Continue to next lesson step" }));

    expect(mocks.api.lessonRuntime.submitInteraction).toHaveBeenCalledWith(
      "session-1",
      "student-1",
      "continue",
      expect.objectContaining({ submission_id: expect.stringContaining("lab_") }),
      "percentages-01_step_0",
    );
    expect(await screen.findByRole("heading", { name: "Predict the change" })).toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: "Why this matters" })).not.toBeInTheDocument();
  });
});
