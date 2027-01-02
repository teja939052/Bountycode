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

const frame=(caption:string)=>({layout:"array" as const,cells:[{label:"state",value:caption}],caption});
const visuals={
 neutral:frame("Neutral problem"),
 hints:[frame("Authorized hint one"),frame("Unrevealed hint two")],
 hint_sequences:[[frame("Authorized hint one")],[frame("Unrevealed hint two")]],
 solution_sequence:[frame("Protected solution")],
};
const mountPractice=()=> render(<MemoryRouter initialEntries={["/prepare/practice/question"]}>
 <Routes><Route path="/prepare/practice/:questionId" element={<ReleasedPracticePage/>}/></Routes>
</MemoryRouter>);
it("renders only the confirmed hint slots and hides all solution frames until a graded formative answer",async()=>{
 vi.mocked(releasedPracticeApi.start).mockResolvedValue({...practice,visuals,hints_remaining:2});
 vi.mocked(releasedPracticeApi.hint).mockResolvedValue({...practice,visuals,hints:["One reviewed hint."],hints_remaining:1});
 vi.mocked(releasedPracticeApi.answer).mockResolvedValue({...practice,visuals,result:{status:"accepted",correct:false,can_retry:false}});
 mountPractice();
 expect(await screen.findByRole("region",{name:"Understand the problem"})).toBeTruthy();
 expect(screen.queryByRole("button",{name:"Hint 1"})).toBeNull();
 expect(screen.queryByText("Protected solution")).toBeNull();
 fireEvent.click(screen.getByRole("button",{name:"Reveal next hint"}));
 fireEvent.click(await screen.findByRole("button",{name:"Hint 1"}));
 expect(screen.getByText("Authorized hint one",{selector:"p.vr-caption"})).toBeTruthy();
 expect(screen.queryByRole("button",{name:"Hint 2"})).toBeNull();
 expect(screen.queryByText("Unrevealed hint two")).toBeNull();
 expect(screen.queryByText("Protected solution")).toBeNull();
 fireEvent.click(screen.getByRole("radio",{name:"First row"}));
 fireEvent.click(screen.getByRole("button",{name:"Submit answer"}));
 expect(await screen.findByRole("region",{name:"Solution walkthrough"})).toBeTruthy();
 expect(screen.getByText("Protected solution",{selector:"p.vr-caption"})).toBeTruthy();
});
it("rejects a stale or rejected server result instead of opening post-answer illustrations",async()=>{
 vi.mocked(releasedPracticeApi.start).mockResolvedValue({...practice,visuals});
 vi.mocked(releasedPracticeApi.answer)
  .mockResolvedValueOnce({...practice,session_id:"other-session",question:{...practice.question,encounter_id:"other-session"},visuals,result:{status:"accepted",correct:true,can_retry:false}})
  .mockResolvedValueOnce({...practice,visuals,result:{status:"rejected",correct:null,can_retry:true}})
  .mockResolvedValueOnce({...practice,visuals,result:{status:"accepted",correct:true,can_retry:false}});
 mountPractice();
 fireEvent.click(await screen.findByRole("radio",{name:"First row"}));
 for(let i=0;i<2;i++){
  fireEvent.click(screen.getByRole("button",{name:"Submit answer"}));
  expect(await screen.findByRole("alert")).toHaveTextContent("Submission not confirmed");
  expect(screen.queryByRole("region",{name:"Solution walkthrough"})).toBeNull();
 }
 fireEvent.click(screen.getByRole("button",{name:"Submit answer"}));
 expect(await screen.findByRole("region",{name:"Solution walkthrough"})).toBeTruthy();
 const calls=vi.mocked(releasedPracticeApi.answer).mock.calls;
 expect(calls[0]).toEqual(calls[1]);expect(calls[1]).toEqual(calls[2]);
});
