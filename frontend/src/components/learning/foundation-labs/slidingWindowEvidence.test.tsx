import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";

import FoundationLabSlot from "./FoundationLabSlot";
import { maxFixedWindow, SLIDING_WINDOW_VALUES, slidingWindowMaxSumTrace } from "./slidingWindowEvidence";

const learningContext = vi.hoisted(() => vi.fn());
const studyToday = vi.hoisted(() => vi.fn());
vi.mock("../../../services/api/lessons", () => ({ lessonsApi: { learningContext } }));
vi.mock("../../../services/api/request", () => ({ requestWithRetry: studyToday }));

describe("fixed sliding-window visual slice", () => {
  it("keeps an authored reference trace deterministic and mathematically correct", () => {
    expect(slidingWindowMaxSumTrace.evidence.kind).toBe("reference");
    expect(slidingWindowMaxSumTrace.evidence.source).toContain("dsa.sliding_window.max_sum.01");
    expect(slidingWindowMaxSumTrace.frames).toHaveLength(5);
    expect(slidingWindowMaxSumTrace.frames.at(-1)?.output).toContain("maximum sum = 9");
    expect(slidingWindowMaxSumTrace.frames.at(-1)?.cells.filter((cell) => cell.status === "match")).toHaveLength(3);
    expect(slidingWindowMaxSumTrace.frames).toEqual(slidingWindowMaxSumTrace.frames);
  });

  it("uses the shared evidence renderer in the reachable lesson slot", async () => {
    render(<FoundationLabSlot lessonSlug="dsa.sliding_window.max_sum.01" preferredLanguage="python" />);

    expect(await screen.findByTestId("evidence-kind")).toHaveTextContent("Reference execution");
    expect(screen.getByLabelText("Sliding window execution state")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Next" })).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Next" }));
    expect(screen.getByLabelText("Sliding window execution state")).toHaveTextContent("window [1..3]");
  });

  it("lets a learner manipulate k, gives failure feedback, and hands off to independent evidence", async () => {
    learningContext.mockResolvedValue({
      skill_id: "dsa.fixed_sliding_window",
      status: "available",
      assessment_available: 1,
      open_repair_count: 0,
      mastery: null,
    });
    studyToday.mockResolvedValue({ missions: [], revision: 1, next_action_id: null });

    render(<MemoryRouter><FoundationLabSlot lessonSlug="dsa.sliding_window.max_sum.01" preferredLanguage="python" /></MemoryRouter>);
    await screen.findByLabelText("Window size");
    fireEvent.change(screen.getByLabelText("Window size"), { target: { value: "2" } });
    expect(screen.getByText("k = 2")).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText("Maximum sum prediction"), { target: { value: "9" } });
    fireEvent.click(screen.getByRole("button", { name: "Check prediction" }));
    expect(screen.getByRole("alert")).toHaveTextContent(/Not yet/);
    expect(screen.getByRole("alert")).toHaveTextContent(/outgoing value/);

    fireEvent.change(screen.getByLabelText("Maximum sum prediction"), { target: { value: "6" } });
    fireEvent.click(screen.getByRole("button", { name: "Check prediction" }));
    expect(await screen.findByRole("link", { name: /Start or resume independent check/ })).toHaveAttribute("href", "/prepare/assessment/dsa.fixed_sliding_window");
    await waitFor(() => expect(learningContext).toHaveBeenCalledWith("dsa.sliding_window.max_sum.01"));
  });

  it("keeps the manipulated model independently checkable", () => {
    expect(maxFixedWindow(SLIDING_WINDOW_VALUES, 2)).toEqual({ sum: 6, start: 1 });
    expect(maxFixedWindow(SLIDING_WINDOW_VALUES, 3)).toEqual({ sum: 9, start: 2 });
    expect(maxFixedWindow(SLIDING_WINDOW_VALUES, 4)).toEqual({ sum: 11, start: 2 });
  });
});
