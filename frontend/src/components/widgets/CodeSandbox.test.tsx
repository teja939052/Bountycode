import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import CodeSandbox from "./CodeSandbox";

vi.mock("@/services/api", () => ({
  default: { lessonRuntime: { startSession: vi.fn(), submitInteraction: vi.fn() } },
}));
vi.mock("@/services/browserCompiler", () => ({
  browserCompilerEnabled: vi.fn(() => true),
  runBrowserCode: vi.fn(async () => ({ stdout: "2", stderr: "", compile_error: "", success: true })),
}));

describe("CodeSandbox formative mode", () => {
  it("runs locally, hides Submit, and reports only an ungraded attempt", async () => {
    const user = userEvent.setup();
    const onAction = vi.fn();
    render(
      <CodeSandbox
        starterCode="class Main {}"
        language="java"
        testCases={[]}
        scored={false}
        onAction={onAction}
      />,
    );

    expect(screen.getByText(/Local preview · ungraded/)).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Submit" })).not.toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /Run/ }));

    expect(await screen.findByText(/Local practice \(ungraded\)/)).toBeInTheDocument();
    expect(onAction).toHaveBeenCalledWith("run_local", { language: "java", success: true });
  });
});
