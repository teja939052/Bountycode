import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import PublicCompiler from "./PublicCompiler";
import { canBackgroundCompile, prepareBrowserRuntime, runBrowserCode, type PracticeResult } from "../services/browserCompiler";

vi.mock("@monaco-editor/react", () => ({ default: () => null }));
vi.mock("../services/browserCompiler", () => ({
  browserCompilerEnabled: () => true,
  canBackgroundCompile: vi.fn(() => false),
  warmQuickPractice: vi.fn(),
  isStandaloneProgram: () => true,
  prepareBrowserRuntime: vi.fn(),
  precompileBrowserCode: vi.fn(),
  runBrowserCode: vi.fn(),
}));

const runMock = vi.mocked(runBrowserCode);
const result = (stdout: string): PracticeResult => ({
  stdout, stderr: "", success: true, exit_code: 0, execution_time: 1,
  source: "browser-practice", verified: false,
});
function deferred() {
  let resolve!: (value: PracticeResult) => void;
  const promise = new Promise<PracticeResult>(r => { resolve = r; });
  return { promise, resolve };
}
function workspace() {
  return render(<MemoryRouter initialEntries={["/compiler/python"]}>
    <Routes><Route path="/compiler/:language" element={<PublicCompiler />} /></Routes>
  </MemoryRouter>);
}

describe("public compiler execution lifecycle", () => {
  beforeEach(() => runMock.mockReset());
  afterEach(()=>{cleanup(); vi.unstubAllEnvs();});

  it("runs quick mode by default when available and respects an explicit full run",async()=>{
    vi.stubEnv("VITE_BOUNTYFORGE_QUICK","true");
    runMock.mockResolvedValueOnce({...result("9"),engine:"quick"}).mockResolvedValueOnce(result("9"));
    workspace();
    await act(async()=>fireEvent.click(screen.getByRole("button",{name:"Run code"})));
    expect(runMock.mock.calls[0][8]).toBe(true);
    expect(screen.getByText("Last run · Quick mode")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("checkbox",{name:"Always use full compiler"}));
    await act(async()=>fireEvent.click(screen.getByRole("button",{name:"Run code"})));
    expect(runMock.mock.calls[1][8]).toBe(false);
    expect(screen.getByText("Last run · Full compiler")).toBeInTheDocument();
  });

  it("requests an empty Python runtime on eligible editor visits and cancels on exit", () => {
    vi.mocked(canBackgroundCompile).mockReturnValueOnce(true);
    vi.mocked(prepareBrowserRuntime).mockResolvedValueOnce(undefined);
    const page = workspace();
    expect(prepareBrowserRuntime).toHaveBeenCalledWith("python", expect.any(AbortSignal));
    expect(runMock).not.toHaveBeenCalled();
    page.unmount();
    expect(vi.mocked(prepareBrowserRuntime).mock.calls[0][1]?.aborted).toBe(true);
  });

  it("allows only one execution when shortcuts arrive before React commits state", async () => {
    const pending = deferred();
    runMock.mockReturnValue(pending.promise);
    workspace();
    act(() => {
      window.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", ctrlKey: true }));
      window.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", ctrlKey: true }));
    });
    expect(runMock).toHaveBeenCalledTimes(1);
    await act(async () => pending.resolve(result("one execution")));
    expect(screen.getByText("one execution")).toBeInTheDocument();
  });

  it("clears run telemetry and ignores a stopped run's late result and callbacks", async () => {
    const first = deferred(), second = deferred();
    runMock.mockReturnValueOnce(first.promise).mockReturnValueOnce(second.promise);
    workspace();
    fireEvent.click(screen.getByRole("button", { name: "Run code" }));
    const [, , , signal, , , metrics, profile] = runMock.mock.calls[0];
    act(() => {
      metrics?.({ language: "python", reused: true, initializationCount: 1 });
      profile?.({ language: "python", phases: { execution: 12 } });
    });
    expect(screen.getByText(/runtime initialization reused/)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Stop execution" }));
    expect(signal?.aborted).toBe(true);
    expect(screen.queryByText(/runtime initialization reused/)).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Run code" }));
    await act(async () => {
      metrics?.({ language: "python", reused: true, initializationCount: 1 });
      first.resolve(result("stale output"));
    });
    expect(screen.queryByText("stale output")).not.toBeInTheDocument();
    expect(screen.queryByText(/runtime initialization reused/)).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Running…" })).toBeDisabled();
    await act(async () => second.resolve(result("fresh output")));
    expect(screen.getByText("fresh output")).toBeInTheDocument();
  });
});
