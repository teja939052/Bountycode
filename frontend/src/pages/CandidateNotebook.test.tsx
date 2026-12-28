import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";

const mocks = vi.hoisted(() => ({
  getCandidateContent: vi.fn(),
  runBrowserCode: vi.fn(),
  startSession: vi.fn(),
}));

vi.mock("../services/api", () => ({ default: { lessonRuntime: {
  getCandidateContent: mocks.getCandidateContent,
  startSession: mocks.startSession,
} } }));
vi.mock("@/services/browserCompiler", () => ({
  browserCompilerEnabled: () => true,
  runBrowserCode: mocks.runBrowserCode,
}));

import CandidateNotebook from "./CandidateNotebook";

describe("CandidateNotebook code construction preview", () => {
  it("runs authored starter code as practice without opening a grading session", async () => {
    mocks.startSession.mockReset();
    mocks.runBrowserCode.mockResolvedValue({ stdout: "18\n10\n", stderr: "", compile_error: "", success: true });
    mocks.getCandidateContent.mockResolvedValue({
      id: "coding.variables.intro.01", title: "Variables and Assignment", steps: [{
        id: "assess", title: "Save a copy", widget_id: "code_sandbox",
        instructional_intent: "construct", scored: true,
        simulation_parameters: { language: "python", starter_code: "score = 10\n# Save the copy\n" },
      }],
    });
    const user = userEvent.setup();
    render(<MemoryRouter initialEntries={["/preview/coding.variables.intro.01"]}>
      <Routes><Route path="/preview/:slug" element={<CandidateNotebook />} /></Routes>
    </MemoryRouter>);

    expect(await screen.findByText(/Local preview · ungraded/)).toBeInTheDocument();
    expect(screen.getByRole("textbox")).toHaveValue("score = 10\n# Save the copy\n");
    expect(screen.queryByRole("button", { name: "Submit" })).not.toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /Run/ }));
    expect(await screen.findByRole("status")).toHaveTextContent("18");
    expect(mocks.runBrowserCode).toHaveBeenCalledWith("python", "score = 10\n# Save the copy\n");
    expect(mocks.startSession).not.toHaveBeenCalled();
  });

  it("opens the Feel beat and records an authored choice as formative only", async () => {
    mocks.startSession.mockReset();
    mocks.getCandidateContent.mockResolvedValue({
      id: "coding.variables.intro.01", title: "Variables and Assignment", steps: [
        { id: "feel", title: "A saved score", widget_id: "decision_card", instructional_intent: "feel", scored: false,
          simulation_parameters: { question: "What should we investigate?", options: [
            { id: "copy", text: "Whether saved keeps the old value" },
            { id: "order", text: "Whether order changes the result" },
          ] } },
        { id: "discover", title: "Step through", widget_id: "execution_stepper", instructional_intent: "discover",
          simulation_parameters: { program: [{ op: "assign", variable: "score", value: 10 }] } },
      ],
    });
    const user = userEvent.setup();
    render(<MemoryRouter initialEntries={["/preview/coding.variables.intro.01"]}>
      <Routes><Route path="/preview/:slug" element={<CandidateNotebook />} /></Routes>
    </MemoryRouter>);
    const stages = await screen.findByRole("navigation", { name: "Notebook stages" });
    await user.click(within(stages).getByRole("button", { name: /Discover/ }));
    expect(screen.getByRole("heading", { name: "Step through" })).toBeInTheDocument();
    await user.click(within(stages).getByRole("button", { name: /Feel/ }));
    expect(screen.getByRole("heading", { name: "A saved score" })).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Whether saved keeps the old value" }));
    expect(screen.getByText(/Choice recorded/)).toBeInTheDocument();
    expect(screen.queryByText(/Correct!/)).not.toBeInTheDocument();
    expect(mocks.startSession).not.toHaveBeenCalled();
  });
});
