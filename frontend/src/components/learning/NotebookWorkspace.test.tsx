import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import NotebookWorkspace from "./NotebookWorkspace";

describe("NotebookWorkspace", () => {
  it("renders authored evidence, beat context, progress and real lesson content", () => {
    render(
      <NotebookWorkspace
        title="Variables and assignment"
        beatIndex={2}
        concept="A variable stores the current value assigned to it."
        progress={43.7}
        authoredVisual
        authoredTrace
      >
        <p>Step through the value change.</p>
      </NotebookWorkspace>,
    );

    expect(screen.getByRole("region", { name: "Notebook learning workspace" })).toBeInTheDocument();
    expect(screen.getByText("Variables and assignment")).toBeInTheDocument();
    expect(screen.getByText("A variable stores the current value assigned to it.")).toBeInTheDocument();
    expect(screen.getByText("Interactive visual authored")).toBeInTheDocument();
    expect(screen.getByText("Runtime trace authored")).toBeInTheDocument();
    expect(screen.getByText("Step through the value change.")).toBeInTheDocument();
    expect(screen.getByRole("progressbar", { name: "Notebook progress" })).toHaveAttribute("aria-valuenow", "44");
    expect(screen.getByRole("button", { name: "Predict beat, current" })).toHaveAttribute("aria-current", "step");
  });

  it("exposes beat navigation and reset/replay controls", async () => {
    const user = userEvent.setup();
    const onBeatSelect = vi.fn();
    const onReset = vi.fn();
    const onReplay = vi.fn();

    render(
      <NotebookWorkspace
        title="Conditional branches"
        beatIndex={0}
        concept="Follow the branch that the condition actually selects."
        progress={10}
        onBeatSelect={onBeatSelect}
        onReset={onReset}
        onReplay={onReplay}
      >
        <p>Branch visual</p>
      </NotebookWorkspace>,
    );

    await user.click(screen.getByRole("button", { name: "Break beat" }));
    await user.click(screen.getByRole("button", { name: "Replay" }));
    await user.click(screen.getByRole("button", { name: "Reset" }));

    expect(onBeatSelect).toHaveBeenCalledWith(4);
    expect(onReplay).toHaveBeenCalledTimes(1);
    expect(onReset).toHaveBeenCalledTimes(1);
    expect(screen.getByText("Written model only")).toBeInTheDocument();
  });
});
