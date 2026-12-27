import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import NetworkLab from "./NetworkLab";

describe("NetworkLab formative contract", () => {
  it("records a reference path without claiming a live response or correctness", () => {
    const onAction = vi.fn();
    const onComplete = vi.fn();

    render(
      <NetworkLab
        parameters={{ hops: ["Client", "Proxy", "Origin"] }}
        onAction={onAction}
        onComplete={onComplete}
      />,
    );

    fireEvent.click(screen.getByRole("button", { name: "Next hop" }));
    fireEvent.click(screen.getByRole("button", { name: "Next hop" }));

    expect(screen.getByText(/reference path complete/i)).toBeTruthy();
    expect(screen.queryByText(/response reached the server/i)).toBeNull();
    expect(onAction).toHaveBeenLastCalledWith("advance_packet", {
      hop: 2,
      protocol: "HTTP",
      route: ["Client", "Proxy", "Origin"],
    });
    expect(onComplete).not.toHaveBeenCalled();
  });
});
