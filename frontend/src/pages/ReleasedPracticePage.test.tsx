import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, expect, it, vi } from "vitest";
import { releasedPracticeApi, type PracticeView } from "../services/api/releasedPractice";
import ReleasedPracticePage from "./ReleasedPracticePage";

vi.mock("../services/api/releasedPractice", () => ({
  releasedPracticeApi: { start: vi.fn(), hint: vi.fn(), answer: vi.fn() },
}));

afterEach(() => {
  cleanup();
  vi.resetAllMocks();
});

const practice: PracticeView = {
  session_id: "session",
  question: {
    id: "question", version: "1", encounter_id: "session", format: "single",
    prompt: "Choose a row.", options: [{ id: "a", text: "First row" }, { id: "b", text: "Second row" }],
  },
  hints: [], hints_remaining: 1, result: null, mode: "formative", verified_completion: false,
};

it("waits for hint exposure, reuses the hint operation and preserves editable answers", async () => {
  vi.mocked(releasedPracticeApi.start).mockResolvedValue(practice);
  let rejectHint!: (error: Error) => void;
  vi.mocked(releasedPracticeApi.hint)
    .mockImplementationOnce(() => new Promise((_, reject) => { rejectHint = reject; }))
    .mockResolvedValueOnce({ ...practice, hints: ["Check each row."], hints_remaining: 0 });
  vi.mocked(releasedPracticeApi.answer).mockResolvedValue({
    ...practice, result: { status: "accepted", correct: true, can_retry: false },
  });
  render(<MemoryRouter initialEntries={["/prepare/practice/question"]}>
    <Routes><Route path="/prepare/practice/:questionId" element={<ReleasedPracticePage />} /></Routes>
  </MemoryRouter>);

  const first = await screen.findByRole("radio", { name: "First row" });
  const second = screen.getByRole("radio", { name: "Second row" });
  const submit = screen.getByRole("button", { name: "Submit answer" });
  fireEvent.click(first);
  fireEvent.click(screen.getByRole("button", { name: "Reveal next hint" }));
  expect(submit).toBeDisabled();
  expect(screen.getByRole("status")).toHaveTextContent("Confirming hint exposure");
  fireEvent.click(second);
  expect(second).toBeChecked();
  expect(releasedPracticeApi.answer).not.toHaveBeenCalled();

  await act(async () => { rejectHint(new Error("Unconfirmed")); });
  expect(screen.getByRole("alert")).toHaveTextContent("Hint not confirmed");
  expect(submit).toBeDisabled();
  expect(second).toBeEnabled();
  fireEvent.click(screen.getByRole("button", { name: "Retry hint" }));
  expect(await screen.findByRole("list", { name: "Authored hints revealed" })).toHaveTextContent("Check each row.");
  expect(screen.getByText("1 of 1 hints revealed")).toBeVisible();
  expect(vi.mocked(releasedPracticeApi.hint).mock.calls[1]).toEqual(
    vi.mocked(releasedPracticeApi.hint).mock.calls[0],
  );
  expect(second).toBeChecked();
  expect(submit).toBeEnabled();
  fireEvent.click(submit);
  await waitFor(() => expect(releasedPracticeApi.answer).toHaveBeenCalledExactlyOnceWith(
    "session", "1", expect.any(String), "b",
  ));
});
