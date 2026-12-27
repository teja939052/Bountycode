import { render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import IndependentAssessmentPage from "./IndependentAssessmentPage";
import { requestWithRetry } from "../services/api/request";

vi.mock("../services/api/request", () => ({ requestWithRetry: vi.fn() }));
vi.mock("../components/learning/NextMission", () => ({
  default: () => <div data-testid="next-mission">Next journey mission</div>,
}));
vi.mock("../components/learning/QuestionRenderer", () => ({
  QuestionRenderer: () => <div data-testid="question-renderer">Question</div>,
}));

const result = {
  correct: true,
  feedback: "Good repair retest.",
  mastery_level: "level_2",
  attempt_id: "attempt-1",
  xp_awarded: 10,
};

describe("IndependentAssessmentPage repair continuation", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("acknowledges a resolved repair and returns the learner to the journey", async () => {
    vi.mocked(requestWithRetry).mockResolvedValue({
      session_id: "session-1",
      completed: true,
      repair_mission_id: "mission-1",
      repair_resolution_verified: true,
      result,
    });

    render(
      <MemoryRouter initialEntries={["/prepare/assessment/dsa.arrays?session=session-1"]}>
        <Routes><Route path="/prepare/assessment/:skillId" element={<IndependentAssessmentPage />} /></Routes>
      </MemoryRouter>,
    );

    expect(await screen.findByText("Repair mission resolved by this independent retest.")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Continue your journey" })).toHaveAttribute("href", "/prepare?area=journey");
    expect(screen.getByTestId("next-mission")).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "Return to repair review" })).not.toBeInTheDocument();
  });

  it("keeps an unresolved repair follow-up linked to repair review", async () => {
    vi.mocked(requestWithRetry).mockResolvedValue({
      session_id: "session-2",
      completed: true,
      repair_mission_id: "mission-2",
      repair_resolution_verified: false,
      result: { ...result, correct: false, feedback: "Try the repair again." },
    });

    render(
      <MemoryRouter initialEntries={["/prepare/assessment/dsa.arrays?session=session-2"]}>
        <Routes><Route path="/prepare/assessment/:skillId" element={<IndependentAssessmentPage />} /></Routes>
      </MemoryRouter>,
    );

    expect(await screen.findByText(/does not verify resolution/)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Return to repair review" })).toHaveAttribute("href", "/repair/dsa.arrays");
    expect(screen.queryByRole("link", { name: "Continue your journey" })).not.toBeInTheDocument();
    expect(screen.queryByTestId("next-mission")).not.toBeInTheDocument();
  });
});
