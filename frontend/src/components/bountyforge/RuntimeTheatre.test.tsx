import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import RuntimeTheatre from "./RuntimeTheatre";
import type { CompilerRuntimeTrace } from "../../services/compilerVisualization";

const trace: CompilerRuntimeTrace = {
  version: "bountyforge-runtime-v1",
  evidence: "runtime-trace",
  complete: true,
  truncated: false,
  executionMs: 1.4,
  events: [
    { id: "runtime-0", kind: "allocation", line: 1, label: "Create array", evidence: "runtime-trace", payload: { length: 3 } },
    { id: "runtime-1", kind: "variable-write", line: 1, label: "Write total", evidence: "runtime-trace", payload: { name: "total", value: 7 } },
    { id: "runtime-2", kind: "output", line: 2, label: "Write value", evidence: "runtime-trace", payload: { value: 7 } },
  ],
};

describe("BountyForge Runtime Theatre", () => {
  it("renders semantic memory, variable and output scenes from runtime events", () => {
    render(<RuntimeTheatre trace={trace} />);

    expect(screen.getByText("Actual runtime evidence · Memory Theatre")).toBeInTheDocument();
    expect(screen.getByText("No variable writes have occurred in this scene.")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Next runtime event" }));
    expect(screen.getByText("total")).toBeInTheDocument();
    expect(screen.getByText("7")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Next runtime event" }));
    expect(screen.getByText("7", { selector: "pre" })).toBeInTheDocument();
  });
});
