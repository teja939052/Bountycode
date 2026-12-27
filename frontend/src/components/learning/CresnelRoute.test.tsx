import { fireEvent, render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import CresnelRoute from "./CresnelRoute";

describe("CresnelRoute", () => {
  beforeEach(() => {
    vi.mocked(window.matchMedia).mockImplementation((query: string) => ({
      matches: query === "(prefers-reduced-motion: reduce)" ? false : false,
      media: query,
      onchange: null,
      addListener: vi.fn(),
      removeListener: vi.fn(),
      addEventListener: vi.fn(),
      removeEventListener: vi.fn(),
      dispatchEvent: vi.fn(),
    }) as MediaQueryList);
  });

  it("renders the seven-beat route with an accessible current beat", () => {
    render(
      <CresnelRoute
        titles={["Feel", "Discover", "Predict", "Build", "Break", "Transfer", "Return"]}
        current={2}
        routeLabel="Seven-beat learning route"
        routeKind="seven-beat"
      />,
    );

    const route = screen.getByRole("region", { name: "Seven-beat learning route" });
    expect(route).toHaveAttribute("data-route-kind", "seven-beat");
    expect(screen.getByText("Step 3 of 7")).toBeInTheDocument();
    expect(screen.getByText("Predict")).toHaveAttribute("aria-current", "step");
    expect(screen.getByText("Discover")).toBeInTheDocument();
    expect(screen.getByText("Build")).toBeInTheDocument();
  });

  it("turns off route animation when reduced motion is preferred", () => {
    vi.mocked(window.matchMedia).mockImplementation((query: string) => ({
      matches: query === "(prefers-reduced-motion: reduce)",
      media: query,
      onchange: null,
      addListener: vi.fn(),
      removeListener: vi.fn(),
      addEventListener: vi.fn(),
      removeEventListener: vi.fn(),
      dispatchEvent: vi.fn(),
    }) as MediaQueryList);

    render(
      <CresnelRoute
        titles={["Feel", "Discover", "Predict", "Build", "Break", "Transfer", "Return"]}
        current={0}
        routeLabel="Seven-beat learning route"
        routeKind="seven-beat"
      />,
    );

    const route = screen.getByRole("region", { name: "Seven-beat learning route" });
    expect(route).toHaveAttribute("data-reduced-motion", "true");
    expect(route.querySelector(".cresnel-route-track")).toHaveAttribute("data-animate", "false");
  });
});
