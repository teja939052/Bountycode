import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import EvidenceTraceRenderer, { type EvidenceTrace } from "./EvidenceTraceRenderer";

const trace: EvidenceTrace = {
  id: "array-sum-reference",
  title: "Follow the accumulator",
  subject: "array",
  evidence: {
    kind: "reference",
    source: "authored foundation lab: arrays",
    note: "This is a deterministic teaching trace, not a scored submission.",
  },
  frames: [
    { line: 1, title: "Read index 0", narration: "Read the first value.", cells: [{ label: "0", value: "4", active: true }] },
    { line: 2, title: "Read index 1", narration: "Add the next value.", cells: [{ label: "0", value: "4", status: "checked" }, { label: "1", value: "7", status: "match" }], output: "11" },
  ],
  sourceCode: "const values = [4, 7];\nconst total = values[0] + values[1];",
};

describe("EvidenceTraceRenderer", () => {
  it("labels reference evidence and renders the subject-specific array view", () => {
    render(<EvidenceTraceRenderer trace={trace} />);

    expect(screen.getByTestId("evidence-kind")).toHaveTextContent("Reference execution");
    expect(screen.getByTestId("evidence-source")).toHaveTextContent("authored foundation lab: arrays");
    expect(screen.getByTestId("array-state")).toBeInTheDocument();
    expect(screen.getByTestId("source-context")).toHaveTextContent("const values = [4, 7];");
    expect(screen.getByText("Step 1 of 2")).toBeInTheDocument();
  });

  it("supports pause, step and replay through the shared controls", () => {
    render(<EvidenceTraceRenderer trace={trace} />);

    fireEvent.click(screen.getByRole("button", { name: "Play" }));
    expect(screen.getByRole("button", { name: "Pause" })).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Pause" }));
    fireEvent.click(screen.getByRole("button", { name: "Next" }));
    expect(screen.getByText("Step 2 of 2")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Replay" }));
    expect(screen.getByText("Step 1 of 2")).toBeInTheDocument();
  });

  it("resets playback when a different trace is loaded", () => {
    const { rerender } = render(<EvidenceTraceRenderer trace={trace} />);
    fireEvent.click(screen.getByRole("button", { name: "Next" }));
    expect(screen.getByText("Step 2 of 2")).toBeInTheDocument();

    const nextTrace: EvidenceTrace = {
      ...trace,
      id: "different-trace",
      title: "A new trace",
      frames: [{ title: "First new step", narration: "New program state.", cells: [] }],
    };
    rerender(<EvidenceTraceRenderer trace={nextTrace} />);

    expect(screen.getByText("Step 1 of 1")).toBeInTheDocument();
    expect(screen.getByText("First new step")).toBeInTheDocument();
  });

  it("renders reduced-motion status without relying on animation", () => {
    const matchMedia = window.matchMedia;
    window.matchMedia = vi.fn().mockImplementation((query: string) => ({
      matches: query === "(prefers-reduced-motion: reduce)",
      media: query,
      addEventListener: vi.fn(),
      removeEventListener: vi.fn(),
    })) as typeof window.matchMedia;

    render(<EvidenceTraceRenderer trace={trace} />);
    expect(screen.getByTestId("motion-status")).toHaveTextContent("Reduced motion is on");
    window.matchMedia = matchMedia;
  });

  it("uses the variable primitive for variable traces", () => {
    render(<EvidenceTraceRenderer trace={{ ...trace, subject: "variables" }} />);
    expect(screen.getByTestId("variable-state")).toBeInTheDocument();
    expect(screen.getAllByTestId("variable-box")).toHaveLength(1);
  });

  it("uses semantic info tokens for observed browser evidence", () => {
    render(<EvidenceTraceRenderer trace={{
      ...trace,
      evidence: { kind: "observed", source: "browser observation", note: "Not grading evidence." },
    }} />);

    const badge = screen.getByTestId("evidence-kind");
    expect(badge).toHaveClass("border-info/30", "bg-info/10", "text-info-text");
    expect(badge.className).not.toMatch(/purple|violet/i);
  });
});
