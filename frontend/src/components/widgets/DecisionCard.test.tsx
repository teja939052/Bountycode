import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import DecisionCard from "./DecisionCard";

vi.mock("@/services/api", () => ({
  default: { lessonRuntime: { submitInteraction: vi.fn() } },
}));

describe("DecisionCard formative mode", () => {
  it("records a choice without revealing correctness or submitting a grade", async () => {
    const user = userEvent.setup();
    const onAction = vi.fn();
    render(
      <DecisionCard
        question="What happens when both references point to the same object?"
        options={["One shared object", "Two independent objects"]}
        explanation="Both references name the same heap object."
        formativeOnly
        onAction={onAction}
      />,
    );

    await user.click(screen.getByRole("button", { name: "One shared object" }));

    expect(onAction).toHaveBeenCalledWith("select_option", {
      selected_index: 0,
      selected_option_id: "0",
    });
    expect(screen.getByText(/Choice recorded/)).toBeInTheDocument();
    expect(screen.queryByText(/Correct|Incorrect|Wrong/)).not.toBeInTheDocument();
  });
});
