import { describe, expect, it, vi } from "vitest";
import { canBackgroundCompile, precompileBrowserCode, prepareBrowserRuntime, runBrowserCode } from "./browserCompiler";

it("defers speculative work on constrained devices and hidden tabs", () => {
  try {
    vi.stubGlobal("document", {visibilityState:"visible"});
    for (const overrides of [{connection:{saveData:true}}, {connection:{effectiveType:"3g"}},
      {deviceMemory:2}, {hardwareConcurrency:2}, {onLine:false}]) {
      vi.stubGlobal("navigator", overrides);
      expect(canBackgroundCompile()).toBe(false);
    }
    vi.stubGlobal("navigator", {});
    expect(canBackgroundCompile()).toBe(true);
    vi.stubGlobal("document", {visibilityState:"hidden"});
    expect(canBackgroundCompile()).toBe(false);
  } finally { vi.unstubAllGlobals(); }
});

it("cancels superseded draft compilation instead of blocking the next run", async () => {
  const origin = "https://draft.example.net";
  vi.stubEnv("VITE_BROWSER_COMPILER_ORIGIN", origin);
  const sandbox = Object.getOwnPropertyDescriptor(HTMLIFrameElement.prototype, "sandbox");
  Object.defineProperty(HTMLIFrameElement.prototype, "sandbox", {configurable:true, value:{add:vi.fn()}});
  try {
    const edit = new AbortController();
    const first = precompileBrowserCode("cpp", "int main(){", edit.signal);
    await Promise.resolve();
    const frame = document.querySelector("iframe")!;
    const source = frame.contentWindow!;
    const post = vi.spyOn(source, "postMessage").mockImplementation(() => {});
    const receive = (type:string, extra = {}) => window.dispatchEvent(new MessageEvent("message", {
      origin, source, data:{protocol:"bountyforge-v1", type, ccSplitWorkers:true, ...extra}
    }));
    const start = () => {
      receive("ready");
      const request = post.mock.calls.at(-1)![0];
      expect(request.type).toBe("precompile");
      return request.id;
    };
    const id = start();
    edit.abort("draft-edited");
    await expect(first).rejects.toThrow("cancelled");
    expect(frame.isConnected).toBe(false);
    const second = precompileBrowserCode("cpp", "int main(){return 2;}");
    await Promise.resolve();
    const nextFrame = document.querySelector("iframe")!;
    const nextSource = nextFrame.contentWindow!;
    const nextPost = vi.spyOn(nextSource, "postMessage").mockImplementation(() => {});
    const receiveNext = (type:string, extra = {}) => window.dispatchEvent(new MessageEvent("message", {
      origin, source:nextSource, data:{protocol:"bountyforge-v1", type, ccSplitWorkers:true, ...extra}
    }));
    receiveNext("ready");
    const nextRequest = nextPost.mock.calls.at(-1)![0];
    expect(nextRequest.type).toBe("precompile");
    const next = nextRequest.id;
    expect(next).not.toBe(id);
    expect(nextRequest.code).toBe("int main(){return 2;}");
    const queued = precompileBrowserCode("cpp", "int main(){return 3;}");
    const explicit = runBrowserCode("c", "int main(){}");
    receiveNext("precompiled", {id:next});
    await second;
    await Promise.resolve();
    receiveNext("ready");
    const run = nextPost.mock.calls.at(-1)![0];
    expect(run.type).toBe("run");
    receiveNext("result", {id:run.id, result:{success:true, stdout:"42", stderr:"", execution_time:1, exit_code:0}});
    expect((await explicit).stdout).toBe("42");
    await Promise.resolve();
    receiveNext("ready");
    const resumed = nextPost.mock.calls.at(-1)![0];
    expect(resumed.code).toBe("int main(){return 3;}");
    receiveNext("precompiled", {id:resumed.id});
    await queued;
    const third = precompileBrowserCode("c", "int main(){}");
    await Promise.resolve();
    receiveNext("ready");
    const thirdRequest = nextPost.mock.calls.at(-1)![0];
    receiveNext("unavailable", {id:thirdRequest.id});
    await expect(third).rejects.toThrow("failed");
    expect(nextFrame.isConnected).toBe(false);
  } finally {
    if (sandbox) Object.defineProperty(HTMLIFrameElement.prototype,"sandbox",sandbox);
    else Reflect.deleteProperty(HTMLIFrameElement.prototype,"sandbox");
    vi.restoreAllMocks();
    vi.unstubAllEnvs();
  }
});
it("negotiates Java draft compilation and preserves the frame after an acknowledged edit cancellation", async () => {
  const origin="https://java-draft.example.net";
  vi.stubEnv("VITE_BROWSER_COMPILER_ORIGIN",origin);
  vi.stubEnv("VITE_BROWSER_COMPILER_FULL_ORIGIN",origin);
  vi.stubEnv("VITE_BROWSER_JAVA_SPLIT_WORKERS","true");
  vi.stubEnv("VITE_BROWSER_JAVA_PREWARM","true");
  const sandbox=Object.getOwnPropertyDescriptor(HTMLIFrameElement.prototype,"sandbox");
  Object.defineProperty(HTMLIFrameElement.prototype,"sandbox",{configurable:true,value:{add:vi.fn()}});
  const code="public class Main { public static void main(String[] a){System.out.print(42);} }";
  try {
    const obsolete=new AbortController();
    const draft=precompileBrowserCode("java",code,obsolete.signal);
    const rejected=expect(draft).rejects.toThrow("cancelled");
    await Promise.resolve();
    const frame=document.querySelector<HTMLIFrameElement>(`iframe[src^="${origin}"]`)!;
    const owner=frame.contentWindow!;
    const post=vi.spyOn(owner,"postMessage").mockImplementation(()=>{});
    const emit=(type:string,extra={})=>window.dispatchEvent(new MessageEvent("message",{
      origin,source:owner,data:{protocol:"bountyforge-v1",type,javaSplitWorkers:true,javaDraftPrecompile:true,...extra},
    }));
    emit("ready");
    const first=post.mock.calls.at(-1)![0];
    expect(first).toMatchObject({type:"precompile",language:"java",code,stdin:""});
    obsolete.abort("draft-edited");
    expect(post.mock.calls.at(-1)![0]).toMatchObject({type:"cancel-precompile",id:first.id});
    expect(frame.isConnected).toBe(true);
    const nextCode=code.replace("42","43");
    const run=runBrowserCode("java",nextCode,"99");
    emit("precompile-cancelled",{id:"stale"});
    expect(post.mock.calls.at(-1)![0].type).toBe("cancel-precompile");
    emit("precompile-cancelled",{id:first.id});
    await rejected;
    await Promise.resolve();
    emit("ready");
    const submitted=post.mock.calls.at(-1)![0];
    expect(submitted).toMatchObject({type:"run",language:"java",code:nextCode,stdin:"99"});
    emit("result",{id:submitted.id,result:{success:true,stdout:"43",stderr:"",execution_time:0.01,exit_code:0}});
    await expect(run).resolves.toMatchObject({stdout:"43",verified:false});
    expect(frame.isConnected).toBe(true);
    const legacy=precompileBrowserCode("java",code);
    const unsupported=expect(legacy).rejects.toThrow("unavailable");
    await Promise.resolve();
    emit("ready",{javaDraftPrecompile:false});
    await unsupported;
    expect(frame.isConnected).toBe(true);
  } finally {
    if(sandbox)Object.defineProperty(HTMLIFrameElement.prototype,"sandbox",sandbox);
    else Reflect.deleteProperty(HTMLIFrameElement.prototype,"sandbox");
    vi.restoreAllMocks();vi.unstubAllEnvs();
  }
});
it("uses only the configured Full origin and retains an isolated Python frame across repeated runs", async () => {
  const origin = "https://full-only.example.net";
  vi.stubEnv("VITE_BROWSER_COMPILER_ORIGIN", "");
  vi.stubEnv("VITE_BROWSER_COMPILER_FULL_ORIGIN", origin);
  const sandbox = Object.getOwnPropertyDescriptor(HTMLIFrameElement.prototype, "sandbox");
  Object.defineProperty(HTMLIFrameElement.prototype, "sandbox", {configurable:true,value:{add:vi.fn()}});
  try {
    const warm = prepareBrowserRuntime("python", undefined, undefined, true);
    await Promise.resolve();
    const frame = document.querySelector<HTMLIFrameElement>(`iframe[src^="${origin}"]`)!;
    const source = frame.contentWindow!;
    const post = vi.spyOn(source, "postMessage").mockImplementation(() => {});
    const receive = (type:string, extra = {}) => window.dispatchEvent(new MessageEvent("message", {
      origin, source, data:{protocol:"bountyforge-v1", type, pythonSingleUse:true, pythonPrime:true, ...extra}
    }));
    receive("ready");
    await warm;
    expect(post.mock.calls.at(-1)![0].type).toBe("prime-python");
    for (const [input, expected] of [["41","42"],["99","100"]]) {
      const pending = runBrowserCode("python", "print(int(input()) + 1)", input);
      await Promise.resolve();
      receive("ready");
      const run = post.mock.calls.at(-1)![0];
      expect(run.type).toBe("run");
      expect(run.stdin).toBe(input);
      receive("result",{id:run.id,result:{success:true,stdout:expected,stderr:"",execution_time:0.01,exit_code:0}});
      expect((await pending).stdout).toBe(expected);
      expect(frame.isConnected).toBe(true);
      expect(document.querySelectorAll(`iframe[src^="${origin}"]`)).toHaveLength(1);
    }
    expect(document.querySelectorAll(`link[rel="preconnect"][href^="${origin}"]`)).toHaveLength(1);
  } finally {
    if (sandbox) Object.defineProperty(HTMLIFrameElement.prototype,"sandbox",sandbox);
    else Reflect.deleteProperty(HTMLIFrameElement.prototype,"sandbox");
    vi.restoreAllMocks();
    vi.unstubAllEnvs();
  }
});

import { compilerPoolKey, compilerOrigin, normalizePracticeResult, supportsBrowserLanguage, visiblePracticeCases, isStandaloneProgram } from "./browserCompiler";
describe("browser compiler trust boundary", () => {
  it("admits exactly the four curriculum languages", () => {
    for (const lang of ["c","cpp","java","python"]) expect(supportsBrowserLanguage(lang)).toBe(true);
    expect(supportsBrowserLanguage("javascript")).toBe(false);
  });
  it("keeps function-only templates out of standalone local execution", () => {
    expect(isStandaloneProgram("cpp", "class Solution {};")).toBe(false);
    expect(isStandaloneProgram("cpp", "int main() {}")).toBe(true);
    expect(isStandaloneProgram("java", "public class Main {public static void main(String[] a){}}")).toBe(true);
    expect(isStandaloneProgram("python", "def solution(x): return x")).toBe(false);
    expect(isStandaloneProgram("python", "print(42)")).toBe(true);
  });
  it("shares only the native compiler pool across C and C++", () => {
    const origin = "https://runner.example.net";
    expect(compilerPoolKey(origin, "c")).toBe(compilerPoolKey(origin, "cpp"));
    expect(compilerPoolKey(origin, "java")).not.toBe(compilerPoolKey(origin, "c"));
    expect(compilerPoolKey(origin, "python")).not.toBe(compilerPoolKey(origin, "c"));
    expect(compilerPoolKey("https://other.example.net", "c")).not.toBe(compilerPoolKey(origin, "c"));
  });
  it("requires a separate HTTPS origin", () => {
    expect(compilerOrigin("https://runner.example.net", "https://app.example.com")).toBe("https://runner.example.net");
    for (const value of [undefined, "https://app.example.com", "http://runner.example.net", "https://runner.example.net/path"]) {
      expect(() => compilerOrigin(value, "https://app.example.com")).toThrow();
    }
  });
  it("never trusts client verdicts, rewards or evidence", () => {
    const r = normalizePracticeResult({ success:true, stdout:"42", stderr:"", exit_code:0, execution_time:0.1, verified:true, xp_gained:999 });
    expect(r.verified).toBe(false);
    expect(r).not.toHaveProperty("xp_gained");
    expect(normalizePracticeResult({...r, exit_code:1}).success).toBe(false);
    expect(() => normalizePracticeResult({success:true})).toThrow();
  });
  it("accepts only bounded runtime events from the isolated trace channel", () => {
    const r = normalizePracticeResult({
      success: true, stdout: "2", stderr: "", exit_code: 0, execution_time: 0.2,
      trace: {
        version: "bountyforge-runtime-v1", evidence: "runtime-trace", complete: true, truncated: false, executionMs: 2,
        events: [{id: "line-1", kind: "operation", line: 1, label: "Executed line 1", evidence: "runtime-trace", payload: {phase: "line"}}],
      },
    });
    expect(r.trace?.events).toHaveLength(1);
    expect(normalizePracticeResult({
      success: true, stdout: "2", stderr: "", exit_code: 0, execution_time: 0.2,
      trace: {version: "bountyforge-runtime-v1", evidence: "runtime-trace", complete: true, truncated: false, executionMs: 2, events: [{id: "bad", kind: "operation", line: 0, label: "bad", evidence: "runtime-trace"}]},
    })).not.toHaveProperty("trace");
    const terminal = normalizePracticeResult({
      success: true, stdout: "42", stderr: "", exit_code: 0, execution_time: 0.2,
      trace: {version: "bountyforge-runtime-v1", evidence: "runtime-trace", complete: true, truncated: false, executionMs: 2,
        events: [{id: "output", kind: "output", label: "Program produced stdout", evidence: "runtime-trace", payload: {value: "42"}}, {id: "done", kind: "complete", label: "Execution completed", evidence: "runtime-trace"}]},
    });
    expect(terminal.trace?.events).toHaveLength(2);
    expect(terminal.trace?.events[0]).not.toHaveProperty("line");
    expect(normalizePracticeResult({
      success: true, stdout: "42", stderr: "", exit_code: 0, execution_time: 0.2,
      trace: {version: "bountyforge-runtime-v1", evidence: "runtime-trace", complete: true, truncated: false, executionMs: 2,
        events: [{id: "unsafe", kind: "made-up-event", label: "not accepted", evidence: "runtime-trace"}]},
    })).not.toHaveProperty("trace");
    const boundedPayload = normalizePracticeResult({
      success: true, stdout: "42", stderr: "", exit_code: 0, execution_time: 0.2,
      trace: {version: "bountyforge-runtime-v1", evidence: "runtime-trace", complete: true, truncated: false, executionMs: 2,
        events: [{id: "safe", kind: "output", label: "safe", evidence: "runtime-trace", payload: {value: "ok", nested: {secret: "drop"}, huge: "x".repeat(241)}}]},
    });
    expect(boundedPayload.trace?.events[0].payload).toEqual({value: "ok"});
    expect(boundedPayload.trace).toMatchObject({complete:false,truncated:true});
    const outsideSource = {...terminal, trace: {...terminal.trace!, events:[{id:"outside",kind:"operation",line:2,label:"Outside",evidence:"runtime-trace"}]}};
    expect(normalizePracticeResult(outsideSource, "print(42)")).not.toHaveProperty("trace");
  });
  it("rejects hidden cases and excessive workloads", () => {
    expect(() => visiblePracticeCases([{input:"",expected:"",isHidden:true}])).toThrow();
    expect(() => visiblePracticeCases([])).toThrow();
    expect(() => visiblePracticeCases(Array(21).fill({input:"",expected:""}))).toThrow();
    expect(visiblePracticeCases([{input:"",expected:""}])).toHaveLength(1);
  });
});
