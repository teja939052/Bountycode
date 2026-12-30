import { act, cleanup, fireEvent, render, screen, within, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import PublicCompiler from "./PublicCompiler";
import {setAuthToken} from "../services/api/request";
import {compilerApi} from "../services/api/coding";
import { canBackgroundCompile, prepareBrowserRuntime, runBrowserCode, runBrowserVisualTrace, type PracticeResult } from "../services/browserCompiler";

vi.mock("@monaco-editor/react", () => ({ default: () => null }));
vi.mock("../services/browserCompiler", () => ({
  browserCompilerEnabled: () => true,
  canBackgroundCompile: vi.fn(() => false),
  isStandaloneProgram: () => true,
  prepareBrowserRuntime: vi.fn(),
  precompileBrowserCode: vi.fn(),
  runBrowserCode: vi.fn(),
  runBrowserVisualTrace: vi.fn(),
}));

const runMock = vi.mocked(runBrowserCode);
const visualTraceMock = vi.mocked(runBrowserVisualTrace);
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
  beforeEach(() => { runMock.mockReset(); vi.mocked(canBackgroundCompile).mockReturnValue(false); vi.mocked(prepareBrowserRuntime).mockReset().mockResolvedValue(undefined); });
  beforeEach(() => visualTraceMock.mockReset());
  afterEach(()=>{cleanup(); setAuthToken(null); localStorage.clear(); vi.restoreAllMocks(); vi.clearAllMocks(); vi.unstubAllEnvs();});

  it.each([
    ["python", "def f(x):\n    return x*x\nprint(f(3))"],
    ["c", "#include <stdio.h>\nint main(){for(int i=0;i<3;i++)printf(\"%d\",i);}"],
    ["cpp", "#include <bits/stdc++.h>\nint main(){std::cout<<9;}"],
    ["java", "public class Main{public static void main(String[] args){if(args.length==0)System.out.println(9);}}"],
  ])("prepares the full runtime for a saved %s draft without executing it", async (lang, source) => {
    vi.stubEnv("VITE_BOUNTYFORGE_QUICK","true");
    vi.stubEnv("VITE_BROWSER_JAVA_SPLIT_WORKERS","true");
    vi.stubEnv("VITE_BROWSER_JAVA_PREWARM","true");
    localStorage.setItem("bountycode:public-compiler:"+lang,source);
    vi.mocked(canBackgroundCompile).mockReturnValue(true);
    vi.mocked(prepareBrowserRuntime).mockResolvedValueOnce(undefined);
    await act(async()=>{render(<MemoryRouter initialEntries={["/compiler/"+lang+"/"]}><PublicCompiler /></MemoryRouter>);});
    await waitFor(() => expect(prepareBrowserRuntime).toHaveBeenCalledTimes(1), {timeout:2000});
    const calls=vi.mocked(prepareBrowserRuntime).mock.calls;
    expect(calls[0][0]).toBe(lang);
    expect(calls[0][3]).toBe(true);
    expect(runMock).not.toHaveBeenCalled();
  });

  it("shows the live visualizer on arrival without executing the draft", () => {
    workspace();
    expect(screen.getByRole("region", {name: "BountyForge visual lens"})).toBeInTheDocument();
    expect(runMock).not.toHaveBeenCalled();
    expect(visualTraceMock).not.toHaveBeenCalled();
  });

  it("aborts a captured trace when its source is edited", async () => {
    let resolve!: (value: any) => void;
    visualTraceMock.mockImplementationOnce(() => new Promise(r => { resolve = r; }));
    workspace();
    fireEvent.click(screen.getByRole("button", {name: "Capture actual runtime trace"}));
    const signal = visualTraceMock.mock.calls[0][3];
    fireEvent.click(screen.getByRole("button", {name: "Light editor"}));
    fireEvent.change(screen.getByRole("textbox", {name: "Source code"}), {target: {value: "print(42)"}});
    expect(signal?.aborted).toBe(true);
    await act(async () => resolve({version:"bountyforge-runtime-v1", evidence:"runtime-trace", complete:true, truncated:false, events:[], executionMs:1, language:"python"}));
    expect(screen.queryByText("runtime-1")).not.toBeInTheDocument();
  });

  it("always runs the real compiler even with the historical Quick flag",async()=>{
    vi.stubEnv("VITE_BOUNTYFORGE_QUICK","true");
    runMock.mockResolvedValueOnce({...result("9"),engine:"full"});
    workspace();
    expect(screen.queryByRole("checkbox",{name:"Always use full compiler"})).not.toBeInTheDocument();
    expect(prepareBrowserRuntime).toHaveBeenCalledWith("python",expect.any(AbortSignal),expect.any(Function),true);
    await act(async()=>fireEvent.click(screen.getByRole("button",{name:"Run code"})));
    expect(runMock).toHaveBeenCalledTimes(1);
    expect(runMock.mock.calls[0][8]).toBeUndefined();
    expect(screen.getByText("9")).toBeInTheDocument();
  });

  it("starts preparation immediately on a constrained device", async () => {
    vi.mocked(canBackgroundCompile).mockReturnValue(false);
    await act(async()=>{workspace();});
    expect(prepareBrowserRuntime).toHaveBeenCalledWith("python",expect.any(AbortSignal),expect.any(Function),true);
    expect(runMock).not.toHaveBeenCalled();
  });

  it("opens the visual lens without starting or blocking execution", async () => {
    vi.stubEnv("VITE_BOUNTYFORGE_QUICK", "true");
    workspace();
    fireEvent.click(screen.getByRole("button", { name: "Open BountyForge visual lens" }));
    expect(runMock).not.toHaveBeenCalled();
    expect(screen.getByText("Building a visual replay off the execution path…")).toBeInTheDocument();
    await act(async () => new Promise((resolve) => setTimeout(resolve, 5)));
    expect(screen.getByText("Static code lens")).toBeInTheDocument();
    expect(runMock).not.toHaveBeenCalled();
  });

  it("plays actual runtime evidence independently from the static replay", async () => {
    vi.stubEnv("VITE_BOUNTYFORGE_QUICK", "true");
    visualTraceMock.mockResolvedValue({
      version: "bountyforge-runtime-v1",
      evidence: "runtime-trace",
      complete: true,
      truncated: false,
      executionMs: 1,
      language: "python",
      events: [
        { id: "runtime-0", kind: "operation", label: "constant instruction", evidence: "runtime-trace", payload: { op_index: 0 } },
        { id: "runtime-1", kind: "output", label: "Write value", evidence: "runtime-trace", payload: { value: 2 } },
      ],
    });
    workspace();
    fireEvent.click(screen.getByRole("button", { name: "Open BountyForge visual lens" }));
    await act(async () => new Promise((resolve) => setTimeout(resolve, 5)));
    fireEvent.click(screen.getByRole("button", { name: "Capture actual runtime trace" }));
    const runtimeTheatre = await screen.findByRole("region", { name: "BountyForge runtime theatre" });
    expect(within(runtimeTheatre).getByText("Step 1 / 2")).toBeInTheDocument();
    expect(within(runtimeTheatre).getByText("constant instruction")).toBeInTheDocument();
    fireEvent.click(within(runtimeTheatre).getByRole("button", { name: "Next runtime event" }));
    expect(await within(runtimeTheatre).findByText("Step 2 / 2")).toBeInTheDocument();
    expect(within(runtimeTheatre).getByText("Write value")).toBeInTheDocument();
  });

  it("requests one empty Python runtime immediately and cancels on exit", async () => {
    const page = workspace();
    expect(prepareBrowserRuntime).toHaveBeenCalledTimes(1);
    expect(prepareBrowserRuntime).toHaveBeenCalledWith("python", expect.any(AbortSignal), expect.any(Function), true);
    expect(runMock).not.toHaveBeenCalled();
    page.unmount();
    expect(vi.mocked(prepareBrowserRuntime).mock.calls[0][1]?.aborted).toBe(true);
  });

  it("never executes or compiles a Java draft after an idle edit", async () => {
    vi.stubEnv("VITE_BROWSER_JAVA_SPLIT_WORKERS","true");
    vi.stubEnv("VITE_BROWSER_JAVA_PREWARM","true");
    vi.stubEnv("VITE_BOUNTYFORGE_QUICK","true");
    vi.mocked(canBackgroundCompile).mockReturnValue(true);
    localStorage.setItem("bountycode:public-compiler:java","public class Main { public static void main(String[] args) { while(false) {} } }");
    render(<MemoryRouter initialEntries={["/compiler/java/"]}><PublicCompiler /></MemoryRouter>);
    await act(async()=>new Promise(resolve=>setTimeout(resolve,2100)));
    expect(prepareBrowserRuntime).toHaveBeenCalledTimes(1);
    expect(runMock).not.toHaveBeenCalled();
  });

  it("an immediate Run can join the already-started preparation", async () => {
    vi.mocked(prepareBrowserRuntime).mockReturnValueOnce(new Promise(()=>{}));
    runMock.mockResolvedValueOnce(result("42"));
    workspace();
    expect(prepareBrowserRuntime).toHaveBeenCalledTimes(1);
    const preparing = vi.mocked(prepareBrowserRuntime).mock.calls[0][1];
    await act(async()=>fireEvent.click(screen.getByRole("button",{name:"Run code"})));
    expect(preparing?.aborted).toBe(false);
    expect(prepareBrowserRuntime).toHaveBeenCalledTimes(1);
    expect(runMock).toHaveBeenCalledTimes(1);
    expect(screen.getByText("42")).toBeInTheDocument();
  });

  it("does not warm runtime on examples pages", async () => {
    vi.mocked(canBackgroundCompile).mockReturnValue(true);
    render(<MemoryRouter initialEntries={["/compiler/c/examples/"]}><PublicCompiler /></MemoryRouter>);
    await act(async()=>{});
    expect(prepareBrowserRuntime).not.toHaveBeenCalled();
  });

  it("uses local execution first for capable signed-in learners", async () => {
    setAuthToken("test-session");
    vi.mocked(canBackgroundCompile).mockReturnValue(true);
    const server=vi.spyOn(compilerApi,"executeCode");
    runMock.mockResolvedValueOnce(result("42"));
    workspace();
    await act(async()=>fireEvent.click(screen.getByRole("button",{name:"Run code"})));
    expect(runMock).toHaveBeenCalledTimes(1);
    expect(server).not.toHaveBeenCalled();
    expect(screen.getByText("42")).toBeInTheDocument();
  });

  it("uses the real compiler first even for constrained signed-in learners", async () => {
    setAuthToken("test-session");
    vi.mocked(canBackgroundCompile).mockReturnValue(false);
    const server=vi.spyOn(compilerApi,"executeCode");
    runMock.mockResolvedValueOnce(result("42"));
    workspace();
    await act(async()=>fireEvent.click(screen.getByRole("button",{name:"Run code"})));
    expect(runMock).toHaveBeenCalledTimes(1);
    expect(server).not.toHaveBeenCalled();
    expect(screen.getByText("42")).toBeInTheDocument();
  });

  it("falls back to the authenticated server only on browser infrastructure failure", async () => {
    setAuthToken("test-session");
    vi.mocked(canBackgroundCompile).mockReturnValue(true);
    const server=vi.spyOn(compilerApi,"executeCode").mockResolvedValueOnce({success:true,stdout:"42"} as any);
    runMock.mockRejectedValueOnce(new Error("Browser runtime unavailable. Your code is saved; try again."));
    workspace();
    await act(async()=>fireEvent.click(screen.getByRole("button",{name:"Run code"})));
    expect(server).toHaveBeenCalledTimes(1);
    expect(screen.getByText("42")).toBeInTheDocument();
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
      profile?.({ language: "python", phases: { executionMs: 12, classCacheHit: 1, classCacheBytes: 607 } });
    });
    expect(screen.getByText(/runtime initialization reused/)).toBeInTheDocument();
    expect(screen.getByText(/executionMs 12ms, classCacheHit 1, classCacheBytes 607 bytes/)).toBeInTheDocument();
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
