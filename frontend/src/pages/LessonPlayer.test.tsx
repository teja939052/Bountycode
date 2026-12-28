import { act, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

const mocks = vi.hoisted(() => {
  const api = {
    lessons: {
      get: vi.fn(),
      progressFor: vi.fn(),
      checkpoint: vi.fn(),
      completeStep: vi.fn(),
      formativeCheck: vi.fn(),
    },
    lessonRuntime: {
      startSession: vi.fn(),
      submitInteraction: vi.fn(),
      getSimulationView: vi.fn(),
    },
  };

  return {
    api,
    requestWithRetry: vi.fn(),
    publicContent: {
      get: vi.fn(),
      prefetch: vi.fn(),
    },
    queryClient: { invalidateQueries: vi.fn() },
    execute: vi.fn(),
  };
});

vi.mock("../services/api", () => ({ default: mocks.api }));
vi.mock("../services/api/request", () => ({ requestWithRetry: mocks.requestWithRetry }));
vi.mock("../utils/publicContent.mjs", () => ({ publicContent: mocks.publicContent }));
vi.mock("../utils/cresnelContext.mjs", () => ({ contextFacts: () => [] }));
vi.mock("../utils/learningTimeline.mjs", () => ({ revealHints: () => [] }));
vi.mock("@tanstack/react-query", () => ({
  useQuery: () => ({ data: { language: "python" } }),
  useQueryClient: () => mocks.queryClient,
}));
vi.mock("../hooks/useBrowserRuntime", () => ({
  useBrowserRuntime: () => ({ execute: mocks.execute }),
}));

vi.mock("../components/learning/GuideCreature", () => ({ default: () => null }));
vi.mock("../components/learning/CresnelRoute", () => ({
  default: ({ titles, current, routeLabel, routeKind }: { titles: string[]; current: number; routeLabel: string; routeKind: string }) => (
    <section aria-label={routeLabel} data-route-kind={routeKind} data-current={current}>
      {titles.map((title) => <span key={title}>{title}</span>)}
    </section>
  ),
}));
vi.mock("../components/learning/CresnelDoubts", () => ({ default: () => null }));
vi.mock("../components/learning/LessonMilestone", () => ({ default: () => null }));
vi.mock("../components/learning/ConceptExperiment", () => ({ default: () => null }));
vi.mock("../components/learning/TeachingCaseLab", () => ({ default: () => null }));
vi.mock("../components/learning/LanguageTeachingLab", () => ({
  default: () => null,
  resolveTeachingLanguage: (language?: string) => language || "python",
}));
vi.mock("../components/learning/LessonLearningHandoff", () => ({ default: () => null }));
vi.mock("../components/learning/LessonExplanation", () => ({ default: () => null }));
vi.mock("../components/learning/CaptainConcept", () => ({ default: () => null }));
vi.mock("../components/design-system/Card", () => ({ Card: () => null }));
vi.mock("../components/design-system/Button", () => ({
  Button: ({ children, ...props }: { children?: React.ReactNode } & Record<string, unknown>) => <button {...props}>{children}</button>,
}));
vi.mock("../components/learning", () => ({
  AbstractionBuilder: () => null,
  DecompositionBuilder: () => null,
  PatternMatcher: () => null,
  TruthTableBuilder: () => null,
  MemoryDiagram: () => null,
  AlgorithmDesigner: () => null,
}));
vi.mock("../components/learning/DynamicLessonPage", () => ({ DynamicLessonPage: () => null }));

import LessonPlayer from "./LessonPlayer";

const lesson = (steps: Record<string, unknown>[]) => ({
  id: "lesson-player-test",
  slug: "lesson-player-test",
  title: "Lesson player behavior",
  domain: "programming",
  difficulty: "beginner",
  duration_min: 10,
  xp_reward: 10,
  mastery_threshold: 70,
  steps,
  practice_questions: [],
  assessment: {
    questions: [{
      step_id: "assessment-1",
      step_number: 1,
      step_type: "assessment",
      title: "Knowledge check",
      prompt: "Which answer is correct?",
      options: ["Correct", "Incorrect"],
      correct_index: 0,
    }],
    mastery_threshold: 70,
    duration_sec: 60,
  },
  srs_cards: [],
});

function renderLesson() {
  return render(
    <MemoryRouter initialEntries={["/lesson/lesson-player-test"]}>
      <Routes>
        <Route path="/lesson/:slug" element={<LessonPlayer />} />
      </Routes>
    </MemoryRouter>,
  );
}

function configureLesson(payload: ReturnType<typeof lesson>, currentStep = 0) {
  mocks.api.lessons.get.mockResolvedValue(payload);
  mocks.api.lessons.progressFor.mockResolvedValue({ current_step: currentStep, completed: false });
  mocks.api.lessons.checkpoint.mockResolvedValue({ checkpoint_saved: true });
  mocks.api.lessonRuntime.startSession.mockRejectedValue(new Error("runtime unavailable in test"));
  mocks.publicContent.get.mockResolvedValue(null);
  mocks.requestWithRetry.mockResolvedValue({ language: "python" });
}

describe("LessonPlayer behavioral guards", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mocks.api.lessons.completeStep.mockReset();
    mocks.api.lessons.formativeCheck.mockReset();
    mocks.api.lessonRuntime.submitInteraction.mockReset();
    mocks.api.lessonRuntime.getSimulationView.mockReset();
    mocks.execute.mockReset();
  });

  it("advances past an unknown visual widget without treating it as mastery evidence", async () => {
    configureLesson(lesson([
      {
        step_id: "visual-unknown",
        step_number: 1,
        step_type: "visual_lab",
        title: "Unavailable visual",
        content: "Use the written model while the visual is unavailable.",
        widget_id: "widget_added_in_a_future_release",
        visual: "A written model of the concept.",
      },
      {
        step_id: "after-visual",
        step_number: 2,
        step_type: "explain",
        title: "Continue learning",
        content: "The next lesson step.",
      },
    ]));

    renderLesson();

    expect(await screen.findByText("This interactive visual is not available in this release.")).toBeInTheDocument();
    const continueButton = screen.getByRole("button", { name: /Continue/ });
    expect(continueButton).toBeEnabled();

    await userEvent.click(continueButton);

    expect(await screen.findByRole("heading", { name: "Continue learning" })).toBeInTheDocument();
    expect(mocks.api.lessons.checkpoint).toHaveBeenCalledWith({
      lesson_id: "lesson-player-test",
      step_id: "visual-unknown",
    });
    expect(mocks.api.lessons.completeStep).not.toHaveBeenCalled();
    expect(screen.queryByText("Visual interaction complete. Continue to the next step.")).not.toBeInTheDocument();
  });

  it("ignores a delayed response from the previous step after the learner goes back", async () => {
    let resolveGrade!: (value: unknown) => void;
    const delayedGrade = new Promise((resolve) => {
      resolveGrade = resolve;
    });
    configureLesson(lesson([
      {
        step_id: "explain-first",
        step_number: 1,
        step_type: "explain",
        title: "First concept",
        content: "Start here.",
      },
      {
        step_id: "interactive-second",
        step_number: 2,
        step_type: "interactive",
        title: "Second concept",
        question: "Choose an answer.",
        options: ["First choice", "Second choice"],
      },
    ]), 2);
    mocks.api.lessons.completeStep.mockReturnValue(delayedGrade);

    renderLesson();

    expect(await screen.findByRole("heading", { name: "Second concept" })).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: /A\.?\s*First choice/ }));
    await userEvent.click(screen.getByRole("button", { name: "Back" }));

    expect(await screen.findByRole("heading", { name: "First concept" })).toBeInTheDocument();

    await act(async () => {
      resolveGrade({ correct: true, explanation: "Stale success" });
      await Promise.resolve();
    });

    await waitFor(() => {
      expect(screen.queryByText("Correct — nice work")).not.toBeInTheDocument();
    });
    expect(mocks.api.lessons.checkpoint).not.toHaveBeenCalled();
  });

  it("uses the seven-beat route only when all authored beats are present", async () => {
    configureLesson(lesson([
      ...["feel", "discover", "predict", "build", "break", "transfer", "return"].map((cresnel_phase, index) => ({
        step_id: `beat-${index}`,
        step_number: index + 1,
        step_type: "explain",
        cresnel_phase,
        title: `Authored ${cresnel_phase}`,
        content: `Content for ${cresnel_phase}`,
      })),
    ]));

    renderLesson();

    expect(await screen.findByRole("heading", { name: "Authored feel" })).toBeInTheDocument();
    const route = screen.getByRole("region", { name: "Seven-beat learning route" });
    expect(route).toHaveAttribute("data-route-kind", "seven-beat");
    expect(route).toHaveAttribute("data-current", "0");
    expect(within(route).getByText("Feel")).toBeInTheDocument();
    expect(within(route).getByText("Return")).toBeInTheDocument();
  });
});
