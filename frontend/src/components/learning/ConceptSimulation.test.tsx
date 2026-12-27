import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import ConceptSimulation from "./ConceptSimulation";

describe("ConceptSimulation", () => {
  it("advances real sorting frames and exposes state inspection", async () => {
    const user = userEvent.setup();
    render(<ConceptSimulation params={{ algorithm: "bubble_sort", array: [3, 1, 2] }} />);

    expect(screen.getByRole("heading", { name: "Initial state" })).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /Next/ }));
    expect(screen.getByRole("heading", { name: "Compare 0 and 1" })).toBeInTheDocument();
    expect(screen.getByText(/The bubble sort compares/)).toBeInTheDocument();
    await user.click(screen.getByText("Inspect current state"));
    expect(screen.getByText(/array/)).toBeInTheDocument();
  });

  it("records formative challenge interaction without grading it", async () => {
    const user = userEvent.setup();
    const onEvidence = vi.fn();
    render(<ConceptSimulation params={{ network_scenario: "dns_ttl_cache", records: [{ host: "api.example", ttl_seconds: 30, address: "1.2.3.4" }] }} onEvidence={onEvidence} />);

    const choice = screen.getByRole("button", { name: /record state and its timer/i });
    await user.click(choice);
    expect(choice).toHaveAttribute("aria-pressed", "true");
    expect(onEvidence).toHaveBeenCalledWith(expect.objectContaining({ type: "challenge" }));
    expect(screen.getByRole("status")).toHaveTextContent(/formative interaction/i);
  });

  it("renders concept-specific memory and dependency states", async () => {
    const user = userEvent.setup();
    const { rerender } = render(<ConceptSimulation params={{ array_size: 2, element_size: 4, base_address: 1000, initial_values: [7, 9], initial_pointers: { p: 1 } }} />);
    expect(screen.getByRole("heading", { name: "Allocate memory" })).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /Next/ }));
    expect(screen.getByRole("heading", { name: "Address 1000" })).toBeInTheDocument();

    rerender(<ConceptSimulation params={{ coins: [1, 3], target: 4 }} />);
    expect(screen.getByRole("heading", { name: "Define the base case" })).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /Next/ }));
    expect(screen.getByRole("heading", { name: "Compute amount 1" })).toBeInTheDocument();
  });
});
