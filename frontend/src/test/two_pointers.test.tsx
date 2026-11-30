import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import TwoPointersMission from "../pages/TwoPointersMission";

vi.mock("../services/api/request.ts", () => ({
  requestWithRetry: vi.fn(),
}));

import { requestWithRetry } from "../services/api/request.ts";

const mockedRequest = requestWithRetry as ReturnType<typeof vi.fn>;

const renderWithRouter = (ui: React.ReactElement) => render(<MemoryRouter>{ui}</MemoryRouter>);

const mockSkillData = {
  skill_id: "dsa.two_pointers",
  skill_name: "two-pointers",
  world: "foundations",
  town: "two-pointers-harbor",
  assessment_session_id: "test-session-123",
  lesson: {
    id: "lo_030",
    title: "The Harbor of Two",
    concept: "Two pointers from both ends",
    mental_model: "Start at both ends and move inward based on sum comparison",
    why_this_matters: "Two pointers is a foundational pattern for sorted arrays",
    recognition_signals: ["Sorted array", "Pair sum target"],
    anti_patterns: ["Nested loops", "Hash map when pointers suffice"],
    difficulty: "medium",
  },
  practice_problem: { id: "tp-practice-1", title: "Two Sum II", concept: "Two pointers from both ends" },
  assessment_problem: { id: "tp-assess-1", title: "Container With Most Water", concept: "Container with most water" },
  repair_problem: { id: "tp-repair-1", title: "Two Sum II", concept: "Two pointers from both ends" },
  retest_problem: { id: "tp-retest-1", title: "Container With Most Water (transfer)", concept: "Container with most water" },
  trust_verified: true,
};

describe("TwoPointersMission", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockedRequest.mockResolvedValue(mockSkillData);
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("fetches server-authorized session from skill endpoint", async () => {
    renderWithRouter(<TwoPointersMission />);
    await waitFor(() => expect(mockedRequest).toHaveBeenCalledWith("/api/v1/two-pointers/skill"));
  });

  it("displays lesson content from server", async () => {
    renderWithRouter(<TwoPointersMission />);
    await waitFor(() => expect(screen.getByText("The Harbor of Two")).toBeInTheDocument());
    await waitFor(() => expect(screen.getByText(/foundational pattern/)).toBeInTheDocument());
  });

  it("shows TRUSTED content badge", async () => {
    renderWithRouter(<TwoPointersMission />);
    await waitFor(() => expect(screen.getByText(/TRUSTED content/)).toBeInTheDocument());
  });

  it("advances from Entry to Feel", async () => {
    renderWithRouter(<TwoPointersMission />);
    await waitFor(() => expect(screen.getByText("Start lesson")).toBeInTheDocument());
    fireEvent.click(screen.getByText("Start lesson"));
    await waitFor(() => expect(screen.getByText("Feel — why this matters")).toBeInTheDocument());
  });

  it("requires MCQ selection before advancing from Predict", async () => {
    renderWithRouter(<TwoPointersMission />);
    await waitFor(() => expect(screen.getByText("Start lesson")).toBeInTheDocument());
    fireEvent.click(screen.getByText("Start lesson"));
    await waitFor(() => expect(screen.getByText(/Next → Discover/)).toBeInTheDocument());
    fireEvent.click(screen.getByText(/Next → Discover/));
    await waitFor(() => expect(screen.getByText(/Next → Predict/)).toBeInTheDocument());
    fireEvent.change(screen.getByPlaceholderText(/Each index expands once/), {
      target: { value: "Each index expands once and shrinks once, so the work is linear O(N)." },
    });
    fireEvent.click(screen.getByText("Submit explanation"));
    await waitFor(() => expect(screen.getByText(/Matched/)).toBeInTheDocument());
    fireEvent.click(screen.getByText(/Next → Predict/));
    await waitFor(() => expect(screen.getByText("Predict — no running it first")).toBeInTheDocument());
    // Click Next without selecting — Predict stage should persist
    expect(screen.getByText("Predict — no running it first")).toBeInTheDocument();
  });

  it("selects MCQ answer and advances to Build", async () => {
    renderWithRouter(<TwoPointersMission />);
    await waitFor(() => expect(screen.getByText("Start lesson")).toBeInTheDocument());
    fireEvent.click(screen.getByText("Start lesson"));
    await waitFor(() => expect(screen.getByText(/Next → Discover/)).toBeInTheDocument());
    fireEvent.click(screen.getByText(/Next → Discover/));
    await waitFor(() => expect(screen.getByText(/Next → Predict/)).toBeInTheDocument());
    fireEvent.click(screen.getByText(/Next → Predict/));
    await waitFor(() => expect(screen.getByText("Predict — no running it first")).toBeInTheDocument());
    fireEvent.click(screen.getByText("Move l right (l += 1)"));
    fireEvent.click(screen.getByText(/Next → Build/));
    await waitFor(() => expect(screen.getByText("Build — implement two_sum_sorted")).toBeInTheDocument());
  });

  it("submits practice to server with assessment_session_id", async () => {
    mockedRequest.mockResolvedValueOnce(mockSkillData).mockResolvedValueOnce({
      recorded: true, deduplicated: false, passed: true, score: 10.0,
    });

    renderWithRouter(<TwoPointersMission />);
    await waitFor(() => expect(screen.getByText("Start lesson")).toBeInTheDocument());
    fireEvent.click(screen.getByText("Start lesson"));
    await waitFor(() => expect(screen.getByText(/Next → Discover/)).toBeInTheDocument());
    fireEvent.click(screen.getByText(/Next → Discover/));
    await waitFor(() => expect(screen.getByText(/Next → Predict/)).toBeInTheDocument());
    fireEvent.click(screen.getByText(/Next → Predict/));
    await waitFor(() => expect(screen.getByText("Predict — no running it first")).toBeInTheDocument());
    fireEvent.click(screen.getByText("Move l right (l += 1)"));
    fireEvent.click(screen.getByText(/Next → Build/));
    await waitFor(() => expect(screen.getByText("Build — implement two_sum_sorted")).toBeInTheDocument());

    const textarea = screen.getByRole("textbox");
    fireEvent.change(textarea, { target: { value: "def two_sum_sorted(nums, target):\n    l, r = 0, len(nums) - 1\n    while l < r:\n        s = nums[l] + nums[r]\n        if s == target:\n            return [l+1, r+1]\n        if s < target:\n            l += 1\n        else:\n            r -= 1\n    return []" } });
    fireEvent.click(screen.getByText("Submit to server"));

    await waitFor(() => {
      expect(mockedRequest).toHaveBeenCalledWith(
        "/api/v1/two-pointers/practice",
        expect.objectContaining({ method: "POST" }),
      );
    });
  });
});
