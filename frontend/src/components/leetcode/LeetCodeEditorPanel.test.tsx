// @vitest-environment jsdom
import { createElement } from "react";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import LeetCodeEditorPanel from "./LeetCodeEditorPanel";
import { questionIntelligenceApi } from "../../services/api/questionIntelligence";

const compilerApi = vi.hoisted(() => ({
  executeCompilerCode: vi.fn(),
  executeCompilerTestCases: vi.fn(),
  questions: { submitCode: vi.fn() },
  captainByte: { respond: vi.fn() },
}));

vi.mock("@monaco-editor/react", () => ({
  default: ({ value, onChange }: { value: string; onChange?: (value: string) => void }) =>
    createElement("textarea", {
      "aria-label": "Code editor",
      value,
      onChange: (event: React.ChangeEvent<HTMLTextAreaElement>) => onChange?.(event.target.value),
    }),
}));

vi.mock("framer-motion", () => ({
  motion: { section: (props: Record<string, unknown>) => createElement("section", props) },
}));

vi.mock("../../services/api", () => ({ default: compilerApi }));
vi.mock("../../services/browserCompiler", () => ({
  browserCompilerEnabled: vi.fn(() => false),
  runBrowserCode: vi.fn(),
  runBrowserTests: vi.fn(),
  isStandaloneProgram: vi.fn(() => false),
}));
vi.mock("../../services/browserFunctionHarness", () => ({
  parseFunctionContract: vi.fn(() => null),
  supportsFunctionContract: vi.fn(() => false),
}));
vi.mock("../../hooks/useReducedMotion", () => ({ default: () => true }));
vi.mock("../../design-system/Mentor", () => ({
  Mentor: ({ message }: { message: string }) => createElement("div", null, message),
}));
vi.mock("../../services/api/questionIntelligence", async () => {
  const actual = await vi.importActual<typeof import("../../services/api/questionIntelligence")>("../../services/api/questionIntelligence");
  return {
    ...actual,
    questionIntelligenceApi: {
      runPractice: vi.fn(),
      traceQuestionCode: vi.fn(),
      analyzeSource: vi.fn(),
    },
  };
});

const problem = {
  id: "question-1",
  question: "Print the supplied value.",
  examples: [{ input: "42\n", output: "42\n" }],
};

beforeEach(() => {
  vi.clearAllMocks();
  vi.mocked(questionIntelligenceApi.runPractice).mockResolvedValue({
    success: true,
    source: "server-practice",
    stdout: "99\n",
    execution_verified: false,
  });
  vi.mocked(questionIntelligenceApi.traceQuestionCode).mockResolvedValue({
    question_id: problem.id,
    language: "python",
    evidence_kind: "runtime_verified",
    source: "runtime_trace",
    execution_verified: true,
    steps: [{ line: 1, action: "Print value", variables: { value: 42 } }],
  });
  vi.mocked(questionIntelligenceApi.analyzeSource).mockResolvedValue({
    success: true,
    source: "static_lexical",
    execution_verified: false,
    steps: [{ line: 1, action: "return", variables: {} }],
  });
  compilerApi.questions.submitCode.mockResolvedValue({
    passed: false,
    summary: "One server-side check failed",
    results: [{ passed: false, actual: "private-answer" }],
  });
});

afterEach(() => {
  vi.restoreAllMocks();
});

describe("LeetCodeEditorPanel question workspace", () => {
  it("runs custom stdin through the existing practice endpoint and labels it as non-grading", async () => {
    render(<LeetCodeEditorPanel problemId={problem.id} problem={problem} />);

    fireEvent.click(screen.getByRole("button", { name: "Custom input" }));
    const input = screen.getByRole("textbox", { name: "Custom input" });
    fireEvent.change(input, { target: { value: "99\n" } });
    fireEvent.click(screen.getByRole("button", { name: "Run custom input" }));

    await waitFor(() => expect(questionIntelligenceApi.runPractice).toHaveBeenCalledWith({
      code: expect.any(String),
      language: "python",
      stdin: "99\n",
      timeout: 10,
    }));
    expect(await screen.findByText("Browser practice")).toBeInTheDocument();
    expect(screen.getByText("Practice only — submit for server grading")).toBeInTheDocument();
    expect(screen.getByText(/99/)).toBeInTheDocument();
  });

  it("keeps server grading distinct and never renders a private-test actual output", async () => {
    render(<LeetCodeEditorPanel problemId={problem.id} problem={problem} />);

    fireEvent.click(screen.getByRole("button", { name: "Submit" }));

    expect(await screen.findByText("Authoritative server grading")).toBeInTheDocument();
    expect(screen.getByText("Private tests and answer keys remain server-side; this response is the grading record.")).toBeInTheDocument();
    expect(screen.queryByText("private-answer")).not.toBeInTheDocument();
    expect(compilerApi.questions.submitCode).toHaveBeenCalledWith(problem.id, {
      code: expect.any(String),
      language: "python",
    });
  });

  it("shows recorded runtime and static provenance in the trace surface", async () => {
    render(<LeetCodeEditorPanel problemId={problem.id} problem={problem} />);

    fireEvent.click(screen.getAllByRole("button", { name: "Trace & debug" })[0]);

    expect(await screen.findByText("Recorded runtime")).toBeInTheDocument();
    expect(screen.getByText("Static source landmarks")).toBeInTheDocument();
    expect(screen.getByText("Trace events")).toBeInTheDocument();
    expect(screen.getByText("value = 42")).toBeInTheDocument();
    expect(questionIntelligenceApi.traceQuestionCode).toHaveBeenCalledWith(problem.id, {
      code: expect.any(String),
      language: "python",
      stdin: "42\n",
    });
    expect(questionIntelligenceApi.analyzeSource).toHaveBeenCalledWith({
      code: expect.any(String),
      language: "python",
    });
  });
});
