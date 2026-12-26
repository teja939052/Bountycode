import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import HashTableLab from "./HashTableLab";

// Test the pedagogical state and actual collision routing, not SVG motion in jsdom.
vi.mock("./HashRouteAnimation", () => ({
  default: ({ route }: { route: { bucket: number; comparisons: string[]; result: string } }) =>
    <div data-testid="route">{route.bucket}: {route.comparisons.join(", ")}; {route.result}</div>,
}));

describe("HashTableLab golden lesson", () => {
  it("finds the requested key even when another key collides", () => {
    render(<HashTableLab parameters={{ entries: { a: "first", k: "second" } }} />);
    fireEvent.change(screen.getByLabelText("Lookup key"), { target: { value: "k" } });
    fireEvent.click(screen.getByRole("button", { name: "Get" }));
    expect(screen.getByTestId("route").textContent).toContain("7: a, k");
    expect(screen.getByTestId("route").textContent).toContain("second");
  });
  it("updates only the matching key and resets route", () => {
    render(<HashTableLab parameters={{ entries: { a: "first", k: "second" } }} />);
    fireEvent.change(screen.getByLabelText("Entry key"), { target: { value: "a" } });
    fireEvent.change(screen.getByLabelText("Entry value"), { target: { value: "new" } });
    fireEvent.click(screen.getByRole("button", { name: "Put" }));
    expect(screen.getByTestId("route").textContent).toContain("already exists");
    fireEvent.click(screen.getByRole("button", { name: "Reset" }));
    expect(screen.queryByTestId("route")).toBeNull();
  });
  it("reveals internal mechanics only when deep dive is selected", () => {
    render(<HashTableLab />);
    expect(screen.queryByText(/Conceptual memory view/)).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: "Deep dive" }));
    expect(screen.getByText(/Conceptual memory view/)).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Quick revision" }));
    expect(screen.queryByText(/Conceptual memory view/)).toBeNull();
    expect(screen.getByText(/Recall: key/)).toBeTruthy();
  });
});
