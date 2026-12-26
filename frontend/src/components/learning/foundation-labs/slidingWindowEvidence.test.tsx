import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import FoundationLabSlot from "./FoundationLabSlot";
import { slidingWindowMaxSumTrace } from "./slidingWindowEvidence";

describe("fixed sliding-window visual slice", () => {
  it("keeps an authored reference trace deterministic and mathematically correct", () => {
    expect(slidingWindowMaxSumTrace.evidence.kind).toBe("reference");
    expect(slidingWindowMaxSumTrace.evidence.source).toContain("dsa.sliding_window.max_sum.01");
    expect(slidingWindowMaxSumTrace.frames).toHaveLength(5);
    expect(slidingWindowMaxSumTrace.frames.at(-1)?.output).toContain("maximum sum = 9");
    expect(slidingWindowMaxSumTrace.frames.at(-1)?.cells.filter((cell) => cell.status === "match")).toHaveLength(3);
    expect(slidingWindowMaxSumTrace.frames).toEqual(slidingWindowMaxSumTrace.frames);
  });

  it("uses the shared evidence renderer in the reachable lesson slot", () => {
    render(<FoundationLabSlot lessonSlug="dsa.sliding_window.max_sum.01" preferredLanguage="python" />);

    expect(screen.getByTestId("evidence-kind")).toHaveTextContent("Reference execution");
    expect(screen.getByTestId("array-state")).toBeInTheDocument();
    expect(screen.getByText("Step 1 of 5")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Next" }));
    expect(screen.getByText("Step 2 of 5")).toBeInTheDocument();
    expect(screen.getByText(/window \[0\.\.2\] · sum = 8/)).toBeInTheDocument();
  });
});
