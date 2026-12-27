import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import InterviewLab from "./InterviewLab";

describe("InterviewLab formative contract", () => {
  it("records a reasoning response without inventing a correctness verdict", () => {
    const onAction = vi.fn();
    const onComplete = vi.fn();

    render(<InterviewLab onAction={onAction} onComplete={onComplete} />);
    fireEvent.click(screen.getByRole("button", { name: /Clarify the requirement/ }));
    fireEvent.click(screen.getByRole("button", { name: "Record reasoning" }));

    expect(onAction).toHaveBeenNthCalledWith(1, "select_reasoning_step", {
      index: 0,
      option: "Clarify the requirement",
    });
    expect(onAction).toHaveBeenNthCalledWith(2, "submit_reasoning", {
      index: 0,
      option: "Clarify the requirement",
    });
    expect(screen.getByRole("status")).toHaveTextContent("Practice response recorded");
    expect(screen.getByText(/does not issue a correctness or employer-readiness verdict/i)).toBeTruthy();
    expect(onComplete).not.toHaveBeenCalled();
  });
});
