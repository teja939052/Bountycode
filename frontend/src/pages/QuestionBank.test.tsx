import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import QuestionBank from "./QuestionBank";

const { useBrowseQuestionsMock, useQuestionFiltersMock } = vi.hoisted(() => ({
  useBrowseQuestionsMock: vi.fn(),
  useQuestionFiltersMock: vi.fn(),
}));

vi.mock("../hooks/useQuestions", () => ({
  useBrowseQuestions: useBrowseQuestionsMock,
  useQuestionFilters: useQuestionFiltersMock,
}));

const filters = {
  companies: ["Google", "TCS"],
  roles: [],
  topics: ["arrays", "graphs"],
  sub_topics: [],
  types: ["coding", "aptitude"],
  difficulties: ["easy", "hard"],
  patterns: ["two_pointers"],
  sources: [],
  skills: ["dsa.arrays.two_sum"],
  languages: ["python"],
};

const question = {
  id: "q-1",
  title: "Two Sum",
  question: "Find the pair that adds to the target.",
  difficulty: "easy",
  topic: "arrays",
  sub_topic: "hashing",
  pattern: "two_pointers",
  type: "coding",
  skill_id: "dsa.arrays.two_sum",
  companies: ["Google"],
  trust_status: "TRUSTED",
  serving_status: "PUBLISHED",
  visual_available: true,
  solved: true,
  estimated_minutes: 20,
};

function renderPage() {
  return render(<MemoryRouter><QuestionBank /></MemoryRouter>);
}

beforeEach(() => {
  vi.clearAllMocks();
  useQuestionFiltersMock.mockReturnValue({ data: filters, isLoading: false, error: null, refetch: vi.fn() });
  useBrowseQuestionsMock.mockReturnValue({
    data: { questions: [question], total: 51, pages: 2 },
    isLoading: false,
    error: null,
    refetch: vi.fn(),
  });
});

describe("QuestionBank", () => {
  it("renders server metadata, visual availability, progress, and the shared solve link", () => {
    renderPage();

    expect(screen.getByRole("heading", { name: "Pick a problem. Build the skill." })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Two Sum" })).toBeInTheDocument();
    expect(screen.getByText("Visual ready")).toBeInTheDocument();
    expect(screen.getByText("Trusted")).toBeInTheDocument();
    expect(screen.getByText("Published")).toBeInTheDocument();
    expect(screen.getByText("Solved")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Solve Two Sum" })).toHaveAttribute("href", "/solve/q-1");
  });

  it("sends real filter and search state back through the browse hook", async () => {
    const user = userEvent.setup();
    renderPage();

    await user.selectOptions(screen.getByRole("combobox", { name: "Domain" }), "graphs");
    const afterFilter = useBrowseQuestionsMock.mock.calls[useBrowseQuestionsMock.mock.calls.length - 1];
    expect(afterFilter[0]).toMatchObject({ topic: "graphs" });
    expect(afterFilter[1]).toBe(1);

    await user.type(screen.getByRole("textbox", { name: "Search questions" }), "heap");
    await user.click(screen.getByRole("button", { name: "Search" }));
    const afterSearch = useBrowseQuestionsMock.mock.calls[useBrowseQuestionsMock.mock.calls.length - 1];
    expect(afterSearch[0]).toMatchObject({ topic: "graphs", search: "heap" });
  });

  it("sends skill and supported sort controls to the server catalog query", async () => {
    const user = userEvent.setup();
    renderPage();

    await user.selectOptions(screen.getByRole("combobox", { name: "Skill" }), "dsa.arrays.two_sum");
    await user.selectOptions(screen.getByRole("combobox", { name: "Sort catalog" }), "difficulty_desc");

    const lastCall = useBrowseQuestionsMock.mock.calls[useBrowseQuestionsMock.mock.calls.length - 1];
    expect(lastCall[0]).toMatchObject({
      skill_id: "dsa.arrays.two_sum",
      sort: "difficulty_desc",
    });
    expect(lastCall[1]).toBe(1);
  });

  it("shows explicit trust and visual availability states without treating missing evidence as ready", () => {
    useBrowseQuestionsMock.mockReturnValue({
      data: {
        questions: [{ ...question, trust_status: "AUTOMATED_CHECKED", serving_status: "QUARANTINED", visual_available: false }],
        total: 1,
        pages: 1,
      },
      isLoading: false,
      error: null,
      refetch: vi.fn(),
    });
    renderPage();

    expect(screen.getByText("Automated Checked")).toBeInTheDocument();
    expect(screen.getByText("Quarantined")).toBeInTheDocument();
    expect(screen.getByText("Visual unavailable")).toBeInTheDocument();
    expect(screen.queryByText("Visual ready")).not.toBeInTheDocument();
  });

  it("renders pagination from the server response", async () => {
    const user = userEvent.setup();
    renderPage();

    expect(screen.getByText("51 questions · page 1 of 2")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Next page" }));
    const lastCall = useBrowseQuestionsMock.mock.calls[useBrowseQuestionsMock.mock.calls.length - 1];
    expect(lastCall[1]).toBe(2);
  });

  it("shows an honest error state instead of an empty successful catalog", () => {
    useBrowseQuestionsMock.mockReturnValue({ data: undefined, isLoading: false, error: new Error("catalog down"), refetch: vi.fn() });
    renderPage();

    expect(screen.getByRole("alert")).toHaveTextContent("Question bank unavailable");
    expect(screen.getByText(/Nothing was filled in locally/)).toBeInTheDocument();
  });
});
