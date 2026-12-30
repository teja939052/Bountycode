import { render, screen, within, fireEvent } from "@testing-library/react";
import { MemoryRouter, Route, Routes, useLocation } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import AuthLayout, { workspaceAreaForPath } from "./AuthLayout";
import { WorkspaceShell } from "./learning/experience/WorkspaceShell";

function LocationDisplay() {
  const location = useLocation();
  return <output data-testid="path">{location.pathname}{location.search}</output>;
}

function renderLayout(path: string) {
  return render(<MemoryRouter initialEntries={[path]}>
    <Routes>
      <Route element={<AuthLayout />}>
        <Route path="*" element={<LocationDisplay />} />
      </Route>
    </Routes>
  </MemoryRouter>);
}

afterEach(() => vi.restoreAllMocks());

describe("canonical workspace navigation", () => {
  it.each([
    ["/prepare/assessment/coding.arrays", "assessments"],
    ["/mock-oa", "assessments"],
    ["/interview/session-1", "interview"],
    ["/interview-booking", "interview"],
    ["/repair/coding.arrays", "revision"],
    ["/mistake-notebook", "revision"],
    ["/question-bank/progress", "progress"],
    ["/solve/array-1", "practice"],
    ["/learn/code-workspace", "practice"],
    ["/lessons/arrays", "journey"],
    ["/company-prep", "companies"],
  ])("identifies %s as %s", (path, area) => {
    expect(workspaceAreaForPath(path)).toBe(area);
  });

  it("opens the existing review workspace in desktop and mobile navigation", () => {
    renderLayout("/mistake-notebook");
    for (const name of ["Main workspace", "Mobile workspace"]) {
      const link = within(screen.getByRole("navigation", { name })).getByRole("link", { name: "Revision" });
      expect(link).toHaveAttribute("href", "/mistake-notebook");
      expect(link).toHaveAttribute("aria-current", "page");
    }
  });

  it("opens the real interview route from placement navigation", () => {
    renderLayout("/company-prep");
    const secondary = within(screen.getByRole("navigation", { name: "Placement tools" }));
    fireEvent.click(secondary.getByRole("link", { name: "Interviews" }));
    expect(screen.getByTestId("path")).toHaveTextContent("/interview");
    expect(within(screen.getByRole("navigation", { name: "Placement tools" })).getByRole("link", { name: "Interviews" })).toHaveAttribute("aria-current", "page");
  });

  it("redirects the old adaptive interview link to the registered interview route", async () => {
    renderLayout("/prepare?area=interview");
    expect(await screen.findByTestId("path")).toHaveTextContent("/interview");
  });

  it("preserves the leave guard for a learner restoring a repair", () => {
    const confirm = vi.spyOn(window, "confirm").mockReturnValue(false);
    renderLayout("/repair/coding.arrays");
    const back = screen.getByRole("link", { name: "Return to revision" });
    fireEvent.click(back);
    expect(confirm).toHaveBeenCalledOnce();
    expect(screen.getByTestId("path")).toHaveTextContent("/repair/coding.arrays");
    confirm.mockReturnValue(true);
    fireEvent.click(back);
    expect(screen.getByTestId("path")).toHaveTextContent("/mistake-notebook");
  });

  it("keeps the placement label and selection distinct for assessments", () => {
    render(<MemoryRouter><WorkspaceShell area="assessments" onNavigate={vi.fn()}><div>Assessment list</div></WorkspaceShell></MemoryRouter>);
    const secondary = within(screen.getByRole("navigation", { name: "Placement tools" }));
    expect(secondary.getByRole("button", { name: "Assessments" })).toHaveAttribute("aria-current", "page");
    expect(secondary.getByRole("button", { name: "Company tracks" })).not.toHaveAttribute("aria-current");
  });
});
