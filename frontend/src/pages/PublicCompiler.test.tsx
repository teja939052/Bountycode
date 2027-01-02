import { act, cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import PublicCompiler from "./PublicCompiler";
import useAuthStore from "../store/authStore";
import type {AuthUser} from "../services/api/types";
import { setAuthToken } from "../services/api/request";
import { compilerApi } from "../services/api/coding";
import { canBackgroundCompile, prepareBrowserRuntime, precompileBrowserCode, runBrowserCode, type PracticeResult } from "../services/browserCompiler";

vi.mock("../components/CompilerEditor", () => ({
  CompilerEditor: ({ value, onChange }: { value: string; onChange: (value: string) => void }) =>
    <textarea aria-label="Source code" value={value} onChange={(event) => onChange(event.target.value)} />,
}));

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
function workspace(language = "python") {
  return render(<MemoryRouter initialEntries={["/compiler/" + language]}>
    <Routes><Route path="/compiler/:language" element={<PublicCompiler />} /></Routes>
  </MemoryRouter>);
}

describe("public compiler execution lifecycle", () => {
  beforeEach(() => {runMock.mockReset(); useAuthStore.setState({user:null,loading:false});});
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
    localStorage.setItem("bountycode:public-compiler:v2:guest:"+lang,JSON.stringify({code:source,stdin:""}));
    vi.mocked(canBackgroundCompile).mockReturnValue(true);
    vi.mocked(prepareBrowserRuntime).mockResolvedValueOnce(undefined);
    await act(async()=>{render(<MemoryRouter initialEntries={["/compiler/"+lang+"/"]}><PublicCompiler /></MemoryRouter>);});
    const calls=vi.mocked(prepareBrowserRuntime).mock.calls;
    expect(calls.length).toBeGreaterThanOrEqual(1);
    expect(calls.every(([language]) => language === lang)).toBe(true);
    expect(calls.some(([, , , force]) => force === true)).toBe(true);
    expect(runMock).not.toHaveBeenCalled();
  });

  it("only exposes the essential workspace and puts Run before the editor", () => {
    workspace();
    expect(screen.getByRole("navigation", {name:"Compiler languages"})).toBeInTheDocument();
    const run = screen.getByRole("button", {name:"Run code"});
    const source = screen.getByRole("textbox", {name:"Source code"});
    expect(run).toBeEnabled();
    expect(run.compareDocumentPosition(source) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(screen.getByRole("textbox", {name:"Standard input"})).toBeInTheDocument();
    expect(screen.getByRole("region", {name:"Program output"})).toBeInTheDocument();
    expect(screen.queryByRole("button", {name:/visual|trace|upload|download|fullscreen/i})).not.toBeInTheDocument();
    expect(runMock).not.toHaveBeenCalled();
  });

  it("persists the selected editor theme", () => {
    const view = workspace();
    fireEvent.change(screen.getByRole("combobox", {name: "Editor theme"}), {target: {value: "bounty-red"}});
    expect(localStorage.getItem("bountycode:editor-theme")).toBe("bounty-red");
    view.unmount();
    workspace();
    expect(screen.getByRole("combobox", {name: "Editor theme"})).toHaveValue("bounty-red");
  });

  it("keeps scratch programs separate and runs only the active tab", async () => {
    runMock.mockResolvedValue(result("scratch"));
    const view = workspace();
    fireEvent.change(screen.getByRole("textbox", {name:"Source code"}), {target:{value:"print('main')"}});
    fireEvent.click(screen.getByRole("button", {name:"New scratch tab"}));
    fireEvent.change(screen.getByRole("textbox", {name:"Source code"}), {target:{value:"print('scratch')"}});
    await act(async () => fireEvent.click(screen.getByRole("button", {name:"Run code"})));
    expect(runMock.mock.calls.at(-1)?.slice(0, 2)).toEqual(["python", "print('scratch')"]);
    fireEvent.click(screen.getByRole("button", {name:"main.py"}));
    expect(screen.getByRole("textbox", {name:"Source code"})).toHaveValue("print('main')");
    view.unmount();
    workspace();
    fireEvent.click(screen.getByRole("button", {name:"Scratch 1"}));
    expect(screen.getByRole("textbox", {name:"Source code"})).toHaveValue("print('scratch')");
  });

  it("does not replace the lightweight editor while the student is typing", async () => {
    workspace();
    const source = screen.getByRole("textbox", {name:"Source code"});
    fireEvent.focus(source);
    fireEvent.change(source, {target:{value:"print(73)"}});
    await act(async () => { await import("../components/CompilerEditor"); });
    expect(screen.getByRole("textbox", {name:"Source code"})).toBe(source);
    expect(source).toHaveValue("print(73)");
    fireEvent.blur(source);
    expect(screen.getByRole("textbox", {name:"Source code"})).toHaveValue("print(73)");
  });

  it("restores the active scratch program and its own input after reload", () => {
    const view = workspace();
    fireEvent.change(screen.getByRole("textbox", {name:"Standard input"}), {target:{value:"main input"}});
    fireEvent.click(screen.getByRole("button", {name:"New scratch tab"}));
    expect(screen.getByRole("textbox", {name:"Standard input"})).toHaveValue("");
    fireEvent.change(screen.getByRole("textbox", {name:"Source code"}), {target:{value:"print(input())"}});
    fireEvent.change(screen.getByRole("textbox", {name:"Standard input"}), {target:{value:"scratch input\nsecond line"}});
    view.unmount();
    workspace();
    expect(screen.getByRole("textbox", {name:"Source code"})).toHaveValue("print(input())");
    expect(screen.getByRole("textbox", {name:"Standard input"})).toHaveValue("scratch input\nsecond line");
    fireEvent.click(screen.getByRole("button", {name:"main.py"}));
    expect(screen.getByRole("textbox", {name:"Standard input"})).toHaveValue("main input");
  });

  it("separates account drafts, cancels on account change and ignores late output", async () => {
    const account = (id:string) => useAuthStore.setState({user:{id} as AuthUser,loading:false});
    account("student-a");
    const pending = deferred();
    runMock.mockReturnValueOnce(pending.promise);
    workspace();
    fireEvent.change(screen.getByRole("textbox", {name:"Source code"}), {target:{value:"print('private A')"}});
    fireEvent.change(screen.getByRole("textbox", {name:"Standard input"}), {target:{value:"A input"}});
    fireEvent.click(screen.getByRole("button", {name:"Run code"}));
    const signal = runMock.mock.calls[0][3];
    act(() => account("student-b"));
    expect(signal?.aborted).toBe(true);
    expect(screen.getByRole("textbox", {name:"Source code"})).not.toHaveValue("print('private A')");
    expect(screen.getByRole("textbox", {name:"Standard input"})).toHaveValue("");
    fireEvent.change(screen.getByRole("textbox", {name:"Source code"}), {target:{value:"print('private B')"}});
    await act(async()=>pending.resolve(result("private A output")));
    expect(screen.queryByText("private A output")).not.toBeInTheDocument();
    act(() => useAuthStore.setState({user:null,loading:false}));
    expect(screen.getByRole("textbox", {name:"Source code"})).not.toHaveValue("print('private B')");
    act(() => account("student-a"));
    expect(screen.getByRole("textbox", {name:"Source code"})).toHaveValue("print('private A')");
    expect(screen.getByRole("textbox", {name:"Standard input"})).toHaveValue("A input");
    act(() => account("student-b"));
    expect(screen.getByRole("textbox", {name:"Source code"})).toHaveValue("print('private B')");
  });

  it("does not import legacy unowned drafts or malformed saved programs", () => {
    localStorage.setItem("bountycode:public-compiler:python", "unknown owner's code");
    localStorage.setItem("bountycode:public-compiler:v2:guest:python", JSON.stringify({code:42,stdin:[]}));
    localStorage.setItem("bountycode:public-compiler:v2:guest:python:active", "scratch-missing");
    workspace();
    expect(screen.getByRole("textbox", {name:"Source code"})).not.toHaveValue("unknown owner's code");
    expect(screen.getByRole("textbox", {name:"Source code"})).not.toHaveValue("");
    expect(screen.getByRole("textbox", {name:"Standard input"})).toHaveValue("");
    expect(localStorage.getItem("bountycode:public-compiler:python")).toBe("unknown owner's code");
  });

  it("waits for identity before showing a saved guest program", () => {
    localStorage.setItem("bountycode:public-compiler:v2:guest:python",JSON.stringify({code:"guest draft",stdin:"guest input"}));
    useAuthStore.setState({user:null,loading:true});
    workspace();
    expect(screen.queryByRole("textbox", {name:"Source code"})).not.toBeInTheDocument();
    act(() => useAuthStore.setState({user:{id:"student"} as AuthUser,loading:false}));
    expect(screen.getByRole("textbox", {name:"Source code"})).not.toHaveValue("guest draft");
    expect(screen.getByRole("textbox", {name:"Standard input"})).toHaveValue("");
  });

  it("persists Clear input immediately when leaving the workspace", () => {
    const view = workspace("java");
    expect(screen.getByRole("textbox", {name:"Standard input"})).toHaveValue("41");
    fireEvent.click(screen.getByRole("button", {name:"Clear"}));
    view.unmount();
    workspace("java");
    expect(screen.getByRole("textbox", {name:"Standard input"})).toHaveValue("");
  });

  it("retains deliberately empty drafts and input on reset and reload", () => {
    const view = workspace("c");
    fireEvent.change(screen.getByRole("textbox", {name:"Source code"}), {target:{value:""}});
    fireEvent.change(screen.getByRole("textbox", {name:"Standard input"}), {target:{value:""}});
    view.unmount();
    const next = workspace("c");
    expect(screen.getByRole("textbox", {name:"Source code"})).toHaveValue("");
    expect(screen.getByRole("textbox", {name:"Standard input"})).toHaveValue("");
    fireEvent.click(screen.getByRole("button", {name:"Reset code"}));
    next.unmount();
    workspace("c");
    expect(screen.getByRole("textbox", {name:"Source code"})).not.toHaveValue("");
    expect(screen.getByRole("textbox", {name:"Standard input"})).toHaveValue("41");
  });

  it("keeps the language runtime warming when switching tabs", async () => {
    vi.mocked(canBackgroundCompile).mockReturnValue(true);
    let finish!: () => void;
    vi.mocked(prepareBrowserRuntime).mockReturnValue(new Promise<void>((resolve) => { finish = resolve; }));
    workspace("c");
    const signal = vi.mocked(prepareBrowserRuntime).mock.calls[0][1];
    expect(signal?.aborted).toBe(false);
    fireEvent.click(screen.getByRole("button", {name:"New scratch tab"}));
    expect(signal?.aborted).toBe(false);
    fireEvent.click(screen.getByRole("button", {name:"main.c"}));
    expect(signal?.aborted).toBe(false);
    await act(async () => finish());
  });

  it("cancels an active run when switching tabs and ignores its late result", async () => {
    const pending = deferred();
    runMock.mockReturnValueOnce(pending.promise);
    workspace();
    fireEvent.click(screen.getByRole("button", {name:"Run code"}));
    const signal = runMock.mock.calls[0][3];
    fireEvent.click(screen.getByRole("button", {name:"New scratch tab"}));
    expect(signal?.aborted).toBe(true);
    await act(async () => pending.resolve(result("late output")));
    expect(screen.queryByText("late output")).not.toBeInTheDocument();
  });

  it("runs edited source and input directly from the simple workspace", async () => {
    vi.mocked(canBackgroundCompile).mockReturnValue(false);
    runMock.mockResolvedValueOnce(result("42"));
    workspace();
    fireEvent.change(screen.getByRole("textbox", {name:"Source code"}), {target:{value:"print(int(input()) + 1)"}});
    fireEvent.change(screen.getByRole("textbox", {name:"Standard input"}), {target:{value:"41"}});
    await act(async () => fireEvent.click(screen.getByRole("button", {name:"Run code"})));
    expect(runMock.mock.calls[0].slice(0,3)).toEqual(["python","print(int(input()) + 1)","41"]);
    expect(screen.getByText("42")).toBeInTheDocument();
  });

  it("runs the full isolated compiler even when the legacy Quick flag is enabled", async () => {
    vi.stubEnv("VITE_BOUNTYFORGE_QUICK", "true");
    runMock.mockResolvedValueOnce(result("9")).mockResolvedValueOnce(result("10"));
    workspace();
    await act(async () => fireEvent.click(screen.getByRole("button", {name:"Run code"})));
    expect(runMock.mock.calls[0][8]).toBe(false);
    expect(screen.getByText("Last run · Full compiler")).toBeInTheDocument();
    expect(screen.queryByRole("checkbox", {name:"Always use full compiler"})).not.toBeInTheDocument();
    await act(async () => fireEvent.click(screen.getByRole("button", {name:"Run code"})));
    expect(runMock.mock.calls[1][8]).toBe(false);
    expect(screen.getByText("10")).toBeInTheDocument();
  });

  it("shows honest terminal states and preserves output and errors", async () => {
    vi.mocked(canBackgroundCompile).mockReturnValue(false);
    const pending = deferred();
    runMock.mockReturnValueOnce(pending.promise);
    workspace();
    const terminal = screen.getByRole("complementary", {name:"Input and output chamber"});
    expect(within(terminal).getByText("Idle")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", {name:"Run code"}));
    expect(within(terminal).getByText("Running")).toBeInTheDocument();
    await act(async () => pending.resolve({...result("partial stdout"), success:false, exit_code:1, stderr:"runtime error"}));
    expect(within(terminal).getByText("Error")).toBeInTheDocument();
    expect(within(terminal).getByText("partial stdout")).toBeInTheDocument();
    expect(within(terminal).getByText("runtime error")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", {name:"Reset code"}));
    expect(within(terminal).getByText("Idle")).toBeInTheDocument();
    expect(within(terminal).queryByText("runtime error")).not.toBeInTheDocument();
  });

  it("keeps signed-in practice local and retries after an infrastructure failure", async () => {
    setAuthToken("test-session");
    const server = vi.spyOn(compilerApi, "executeCode");
    const telemetry = vi.spyOn(compilerApi, "recordTelemetry").mockResolvedValue(undefined as never);
    runMock.mockRejectedValueOnce(new Error("Runtime unavailable")).mockResolvedValueOnce(result("42"));
    workspace();
    await act(async () => fireEvent.click(screen.getByRole("button", {name:"Run code"})));
    expect(screen.getByText("Runtime unavailable")).toBeInTheDocument();
    expect(server).not.toHaveBeenCalled();
    await act(async () => fireEvent.click(screen.getByRole("button", {name:"Run code"})));
    expect(screen.getByText("42")).toBeInTheDocument();
    expect(runMock.mock.calls[1][3]?.aborted).toBe(false);
    expect(server).not.toHaveBeenCalled();
    expect(telemetry).toHaveBeenCalled();
  });

  it("shows stderr without treating a successful exit as a failure", async () => {
    runMock.mockResolvedValueOnce({...result("42"),stderr:"diagnostic message"});
    workspace();
    await act(async () => fireEvent.click(screen.getByRole("button", {name:"Run code"})));
    const terminal = screen.getByRole("complementary", {name:"Input and output chamber"});
    expect(within(terminal).getByText("Finished")).toBeInTheDocument();
    expect(screen.getByLabelText("Standard error")).toHaveTextContent("diagnostic message");
    expect(within(terminal).queryByText("Error")).not.toBeInTheDocument();
  });

  it("shows compiler errors and stderr together and reports truncation", async () => {
    runMock.mockResolvedValueOnce({...result("partial"),success:false,exit_code:1,compile_error:"Compile failed",stderr:"source.c:2: invalid expression",output_truncated:true});
    workspace("c");
    await act(async () => fireEvent.click(screen.getByRole("button", {name:"Run code"})));
    expect(screen.getByText("Compile failed")).toBeInTheDocument();
    expect(screen.getByLabelText("Standard error")).toHaveTextContent("source.c:2: invalid expression");
    expect(screen.getByText(/Only the captured portion/)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", {name:"Reset code"}));
    expect(screen.queryByLabelText("Standard error")).not.toBeInTheDocument();
    expect(screen.queryByText(/Only the captured portion/)).not.toBeInTheDocument();
  });

  it("binds a pending run to its source and input while edits remain usable", async () => {
    const pending = deferred();
    runMock.mockReturnValueOnce(pending.promise).mockResolvedValueOnce(result("new result"));
    workspace();
    fireEvent.change(screen.getByRole("textbox", {name:"Source code"}), {target:{value:"print(input())"}});
    fireEvent.change(screen.getByRole("textbox", {name:"Standard input"}), {target:{value:"old input"}});
    fireEvent.click(screen.getByRole("button", {name:"Run code"}));
    fireEvent.change(screen.getByRole("textbox", {name:"Source code"}), {target:{value:"print('new result')"}});
    fireEvent.change(screen.getByRole("textbox", {name:"Standard input"}), {target:{value:"new input"}});
    await act(async () => pending.resolve(result("old output")));
    expect(screen.getByText(/This output belongs to the earlier version/)).toBeInTheDocument();
    expect(screen.getByLabelText("Executed source")).toHaveTextContent("print(input())");
    expect(screen.getByLabelText("Executed standard input")).toHaveTextContent("old input");
    expect(screen.getByText("old output")).toBeInTheDocument();
    await act(async () => fireEvent.click(screen.getByRole("button", {name:"Run code"})));
    expect(runMock.mock.calls[1].slice(0,3)).toEqual(["python","print('new result')","new input"]);
    expect(screen.queryByText(/This output belongs to the earlier version/)).not.toBeInTheDocument();
    expect(screen.getByText("new result")).toBeInTheDocument();
  });

  it("joins a started native draft instead of discarding the compiler frame", async () => {
    vi.useFakeTimers();
    try {
      vi.mocked(canBackgroundCompile).mockReturnValue(true);
      vi.mocked(prepareBrowserRuntime).mockResolvedValue(undefined);
      let finishCompile!: () => void;
      vi.mocked(precompileBrowserCode).mockImplementationOnce(() => new Promise<void>(resolve => { finishCompile = resolve; }));
      const pending = deferred();
      runMock.mockReturnValueOnce(pending.promise);
      await act(async () => { workspace("cpp"); });
      await act(async () => { await vi.advanceTimersByTimeAsync(1200); });
      const [language, source, signal] = vi.mocked(precompileBrowserCode).mock.calls[0];
      expect(language).toBe("cpp");
      fireEvent.click(screen.getByRole("button", {name:"Run code"}));
      expect(runMock.mock.calls[0][1]).toBe(source);
      expect(signal?.aborted).toBe(false);
      fireEvent.change(screen.getByRole("textbox", {name:"Source code"}), {target:{value:"int main(){return 0;}"}});
      expect(signal?.aborted).toBe(false);
      await act(async () => { finishCompile(); pending.resolve(result("old snapshot output")); });
      expect(screen.getByText("old snapshot output")).toBeInTheDocument();
    } finally {
      vi.useRealTimers();
    }
  });

  it("stops a native compilation adopted by a foreground Run", async () => {
    vi.useFakeTimers();
    try {
      vi.mocked(canBackgroundCompile).mockReturnValue(true);
      vi.mocked(prepareBrowserRuntime).mockResolvedValue(undefined);
      let finishCompile!: () => void;
      vi.mocked(precompileBrowserCode).mockImplementationOnce(() => new Promise<void>(resolve => { finishCompile = resolve; }));
      const pending = deferred();
      runMock.mockReturnValueOnce(pending.promise);
      await act(async () => { workspace("c"); });
      await act(async () => { await vi.advanceTimersByTimeAsync(1200); });
      const signal = vi.mocked(precompileBrowserCode).mock.calls[0][2];
      fireEvent.click(screen.getByRole("button", {name:"Run code"}));
      fireEvent.click(screen.getByRole("button", {name:"Stop execution"}));
      expect(signal?.aborted).toBe(true);
      expect(runMock.mock.calls[0][3]?.aborted).toBe(true);
      await act(async () => { finishCompile(); pending.resolve(result("late result")); });
      expect(screen.queryByText("late result")).not.toBeInTheDocument();
    } finally { vi.useRealTimers(); }
  });

  it("precompiles Java only after warmup and idle, and executes only on Run", async () => {
    vi.useFakeTimers();
    try {
      vi.stubEnv("VITE_BROWSER_JAVA_SPLIT_WORKERS","true");
      vi.stubEnv("VITE_BROWSER_JAVA_PREWARM","true");
      vi.mocked(canBackgroundCompile).mockReturnValue(true);
      vi.mocked(prepareBrowserRuntime).mockResolvedValue(undefined);
      vi.mocked(precompileBrowserCode).mockResolvedValue(undefined);
      await act(async()=>{workspace("java");});
      const code="public class Main { public static void main(String[] a){System.out.print(43);} }";
      fireEvent.change(screen.getByRole("textbox",{name:"Source code"}),{target:{value:code}});
      await act(async () => { await vi.advanceTimersByTimeAsync(1199); });
      expect(precompileBrowserCode).not.toHaveBeenCalled();
      await act(async () => { await vi.advanceTimersByTimeAsync(1); });
      expect(precompileBrowserCode).toHaveBeenCalledWith("java",code,expect.any(AbortSignal),expect.any(Function));
      expect(runMock).not.toHaveBeenCalled();
      runMock.mockResolvedValue(result("43"));
      await act(async()=>{fireEvent.click(screen.getByRole("button",{name:"Run code"}));});
      expect(runMock.mock.calls[0].slice(0,2)).toEqual(["java",code]);
      expect(screen.getByText("43")).toBeInTheDocument();
    } finally {
      vi.useRealTimers();
    }
  });

  it("does not prewarm the full runtime on a constrained Quick device", () => {
    vi.stubEnv("VITE_BOUNTYFORGE_QUICK","true");
    vi.mocked(canBackgroundCompile).mockReturnValue(false);
    workspace();
    expect(prepareBrowserRuntime).not.toHaveBeenCalled();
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

describe("authenticated execution studio",()=>{
  beforeEach(()=>{runMock.mockReset();useAuthStore.setState({user:{id:"trace-student"} as AuthUser,loading:false});});
  afterEach(()=>{cleanup();useAuthStore.setState({user:null,loading:false});localStorage.clear();vi.clearAllMocks();});
  const traced: PracticeResult={...result("2"),trace:{version:"bountyforge-runtime-v1",evidence:"runtime-trace",complete:true,truncated:false,executionMs:2,events:[
    {id:"write",kind:"variable-write",line:1,label:"Observed write",evidence:"runtime-trace",payload:{name:"x",value:2}},
    {id:"output",kind:"output",line:2,label:"Observed output",evidence:"runtime-trace",payload:{value:"2"}},
  ]}};
  it("uses the same Full run with explicit trace intent and synchronizes actual source",async()=>{
    runMock.mockResolvedValue(traced);
    workspace();
    fireEvent.change(screen.getByRole("textbox",{name:"Source code"}),{target:{value:"x = 2\nprint(x)"}});
    await act(async()=>fireEvent.click(screen.getByRole("button",{name:"Run with trace"})));
    expect(runMock.mock.calls[0][8]).toBe(false);
    expect(runMock.mock.calls[0][9]).toBe(true);
    expect(await screen.findByText("1: x = 2")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button",{name:"Next runtime event"}));
    expect(screen.getByText("2: print(x)")).toBeInTheDocument();
    fireEvent.change(screen.getByRole("textbox",{name:"Standard input"}),{target:{value:"new"}});
    expect(screen.queryByRole("region",{name:"Execution Studio"})).not.toBeInTheDocument();
  });
  it("shows output and explicitly unavailable evidence instead of a fabricated trace",async()=>{
    runMock.mockResolvedValue(result("actual"));
    workspace();
    await act(async()=>fireEvent.click(screen.getByRole("button",{name:"Run with trace"})));
    expect(screen.getByText(/Observed trace is unavailable for this run/)).toBeInTheDocument();
    expect(screen.getByText("actual")).toBeInTheDocument();
    expect(screen.queryByRole("region",{name:"BountyForge runtime theatre"})).not.toBeInTheDocument();
  });
  it("does not attach a late trace after a draft edit, even if exact bytes are restored",async()=>{
    const pending=deferred();runMock.mockReturnValue(pending.promise);
    workspace();
    const source=screen.getByRole("textbox",{name:"Source code"});
    const original=(source as HTMLTextAreaElement).value;
    fireEvent.click(screen.getByRole("button",{name:"Run with trace"}));
    fireEvent.change(source,{target:{value:"print(3)"}});
    fireEvent.change(source,{target:{value:original}});
    await act(async()=>pending.resolve(traced));
    expect(screen.queryByRole("region",{name:"Execution Studio"})).not.toBeInTheDocument();
  });
});

describe("captured run comparison in the authenticated execution studio",()=>{
  beforeEach(()=>{runMock.mockReset();useAuthStore.setState({user:{id:"compare-student"} as AuthUser,loading:false});});
  afterEach(()=>{cleanup();setAuthToken(null);localStorage.clear();vi.restoreAllMocks();vi.clearAllMocks();vi.unstubAllEnvs();});
  it("pins only a real complete observation, compares identical input, refuses changed input and clears on account change",async()=>{
    runMock.mockResolvedValueOnce({...result("🙂\nAda Rao\n"),output_truncated:false})
      .mockResolvedValueOnce({...result("🙂\nAda  Rao\n"),output_truncated:false})
      .mockResolvedValueOnce({...result("different input"),output_truncated:false});
    workspace();
    fireEvent.change(screen.getByRole("textbox",{name:"Source code"}),{target:{value:"print(input())"}});
    fireEvent.change(screen.getByRole("textbox",{name:"Standard input"}),{target:{value:"Ada Rao\n"}});
    expect(screen.queryByRole("region",{name:"Compare captured practice runs"})).not.toBeInTheDocument();
    await act(async()=>fireEvent.click(screen.getByRole("button",{name:"Run code"})));
    fireEvent.click(screen.getByRole("button",{name:"Pin run as reference"}));
    expect(screen.getByText(/Captured stdout, stderr, compiler diagnostic and exit status match/)).toBeInTheDocument();
    fireEvent.change(screen.getByRole("textbox",{name:"Source code"}),{target:{value:"print(input().replace(' ','  '))"}});
    expect(screen.getByRole("button",{name:"Replace pinned run"})).toBeDisabled();
    await act(async()=>fireEvent.click(screen.getByRole("button",{name:"Run code"})));
    expect(screen.getByText("First captured stdout difference · line 2, column 5")).toBeInTheDocument();
    expect(screen.getByLabelText("Pinned run source")).toHaveTextContent("print(input())");
    fireEvent.change(screen.getByRole("textbox",{name:"Standard input"}),{target:{value:"new\n"}});
    await act(async()=>fireEvent.click(screen.getByRole("button",{name:"Run code"})));
    expect(screen.getByText(/Input differs from the pinned run/)).toBeInTheDocument();
    act(()=>useAuthStore.setState({user:{id:"other-account"} as AuthUser,loading:false}));
    expect(screen.queryByRole("region",{name:"Compare captured practice runs"})).not.toBeInTheDocument();
  });
  it("does not reuse previous captured output after a transport failure or cancelled run",async()=>{
    runMock.mockResolvedValueOnce({...result("old output"),output_truncated:false}).mockRejectedValueOnce(new Error("Runtime unavailable"));
    workspace();
    await act(async()=>fireEvent.click(screen.getByRole("button",{name:"Run code"})));
    fireEvent.click(screen.getByRole("button",{name:"Pin run as reference"}));
    await act(async()=>fireEvent.click(screen.getByRole("button",{name:"Run code"})));
    expect(screen.getByText(/Run the current source to compare complete captured results/)).toBeInTheDocument();
    expect(screen.getByRole("button",{name:"Replace pinned run"})).toBeDisabled();
    expect(screen.queryByText(/Captured stdout, stderr, compiler diagnostic and exit status match/)).not.toBeInTheDocument();
    const pending=deferred();
    runMock.mockReturnValueOnce(pending.promise);
    fireEvent.click(screen.getByRole("button",{name:"Run code"}));
    fireEvent.click(screen.getByRole("button",{name:"Stop execution"}));
    await act(async()=>pending.resolve({...result("late result"),output_truncated:false}));
    expect(screen.getByRole("button",{name:"Replace pinned run"})).toBeDisabled();
    expect(screen.queryByText("late result")).not.toBeInTheDocument();
  });
  it("does not allow a clipped output or terminated run to be pinned",async()=>{
    runMock.mockResolvedValueOnce({...result("partial"),output_truncated:true})
      .mockResolvedValueOnce({...result(""),output_truncated:false,exit_code:124,success:false});
    workspace();
    await act(async()=>fireEvent.click(screen.getByRole("button",{name:"Run code"})));
    expect(screen.queryByRole("button",{name:"Pin run as reference"})).not.toBeInTheDocument();
    await act(async()=>fireEvent.click(screen.getByRole("button",{name:"Run code"})));
    expect(screen.queryByRole("button",{name:"Pin run as reference"})).not.toBeInTheDocument();
  });
});
