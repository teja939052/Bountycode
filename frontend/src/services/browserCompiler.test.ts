import { describe, expect, it, vi } from "vitest";
import { precompileBrowserCode, prepareBrowserRuntime } from "./browserCompiler";

it("drains a posted superseded draft without destroying compiler initialization", async () => {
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
    const rejected = expect(first).rejects.toThrow("cancelled");
    const second = precompileBrowserCode("cpp", "int main(){return 2;}");
    await Promise.resolve();
    expect(frame.isConnected).toBe(true);
    expect(post.mock.calls.at(-1)![0].id).toBe(id);
    receive("precompiled", {id});
    await rejected;
    await Promise.resolve();
    const nextFrame = document.querySelector("iframe")!;
    expect(nextFrame).toBe(frame);
    const nextPost = post;
    const receiveNext = receive;
    receiveNext("ready");
    const nextRequest = nextPost.mock.calls.at(-1)![0];
    expect(nextRequest.type).toBe("precompile");
    const next = nextRequest.id;
    expect(next).not.toBe(id);
    expect(nextRequest.code).toBe("int main(){return 2;}");
    receiveNext("precompiled", {id:next});
    await expect(second).resolves.toBe("compiled");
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
it("retains the loading frame when an unsent preparation is superseded", async () => {
  vi.stubEnv("VITE_BROWSER_COMPILER_ORIGIN", "https://loading.example.net");
  const sandbox = Object.getOwnPropertyDescriptor(HTMLIFrameElement.prototype,"sandbox");
  Object.defineProperty(HTMLIFrameElement.prototype,"sandbox",{configurable:true,value:{add:vi.fn()}});
  try {
    const edit = new AbortController();
    const first = prepareBrowserRuntime("cpp",edit.signal);
    await Promise.resolve();
    const frame = document.querySelector("iframe")!;
    edit.abort("draft-edited");
    await expect(first).rejects.toThrow("cancelled");
    expect(frame.isConnected).toBe(true);
    const close = new AbortController();
    const second = precompileBrowserCode("cpp","int main(){return 1;}",close.signal);
    await Promise.resolve();
    expect(document.querySelector("iframe")).toBe(frame);
    close.abort();
    await expect(second).rejects.toThrow("cancelled");
    expect(frame.isConnected).toBe(false);
  } finally {
    if(sandbox) Object.defineProperty(HTMLIFrameElement.prototype,"sandbox",sandbox);
    else Reflect.deleteProperty(HTMLIFrameElement.prototype,"sandbox");
    vi.unstubAllEnvs();
  }
});
import { compilerBaseUrl, compilerPoolKey, compilerOrigin, normalizePracticeResult, supportsBrowserLanguage, visiblePracticeCases, isStandaloneProgram } from "./browserCompiler";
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
    expect(compilerBaseUrl("https://runner.example.net/releases/9faf1070/", "https://app.example.com")).toBe("https://runner.example.net/releases/9faf1070/");
    for (const value of [undefined, "https://app.example.com", "http://runner.example.net", "https://runner.example.net/path", "https://runner.example.net/releases/../", "https://runner.example.net/releases//9faf/"]) {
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
  it("rejects hidden cases and excessive workloads", () => {
    expect(() => visiblePracticeCases([{input:"",expected:"",isHidden:true}])).toThrow();
    expect(() => visiblePracticeCases([])).toThrow();
    expect(() => visiblePracticeCases(Array(21).fill({input:"",expected:""}))).toThrow();
    expect(visiblePracticeCases([{input:"",expected:""}])).toHaveLength(1);
  });
});

it("requests exact Java draft compilation only from a compatible split runtime", async () => {
  const origin = "https://java-draft.example.net";
  vi.stubEnv("VITE_BROWSER_COMPILER_ORIGIN", origin);
  vi.stubEnv("VITE_BROWSER_JAVA_SPLIT_WORKERS", "true");
  vi.stubEnv("VITE_BROWSER_JAVA_PREWARM", "true");
  const sandbox = Object.getOwnPropertyDescriptor(HTMLIFrameElement.prototype, "sandbox");
  Object.defineProperty(HTMLIFrameElement.prototype, "sandbox", {configurable:true, value:{add:vi.fn()}});
  const code = "public class Main { public static void main(String[] args) {} }";
  try {
    const unsupported = precompileBrowserCode("java", code);
    await Promise.resolve();
    const frame = document.querySelector("iframe")!;
    const source = frame.contentWindow!;
    const post = vi.spyOn(source, "postMessage").mockImplementation(() => {});
    const receive = (type:string, extra = {}) => window.dispatchEvent(new MessageEvent("message",{
      origin,source,data:{protocol:"bountyforge-v1",type,...extra}
    }));
    receive("ready",{javaSplitWorkers:true});
    const fallback = post.mock.calls.at(-1)![0];
    expect(fallback).toMatchObject({type:"prefetch",language:"java"});
    expect(fallback).not.toHaveProperty("code");
    receive("prefetch-ready",{id:fallback.id});
    await expect(unsupported).resolves.toBe("runtime-ready");
    expect(post.mock.calls.some(([message])=>message.type==="precompile")).toBe(false);
    expect(frame.isConnected).toBe(true);
    const supported = precompileBrowserCode("java", code);
    await Promise.resolve();
    receive("ready",{javaSplitWorkers:true,javaDraftCompile:true});
    const request = post.mock.calls.at(-1)![0];
    expect(request).toMatchObject({type:"precompile",language:"java",code,stdin:""});
    receive("precompiled",{id:request.id});
    await expect(supported).resolves.toBe("compiled");
    // Remove the pooled frame after a simulated runtime failure.
    const failed = precompileBrowserCode("java",code);
    await Promise.resolve();
    receive("ready",{javaDraftCompile:true});
    receive("unavailable",{id:post.mock.calls.at(-1)![0].id});
    await expect(failed).rejects.toThrow("failed");
    expect(frame.isConnected).toBe(false);
  } finally {
    if (sandbox) Object.defineProperty(HTMLIFrameElement.prototype,"sandbox",sandbox);
    else Reflect.deleteProperty(HTMLIFrameElement.prototype,"sandbox");
    vi.restoreAllMocks();
    vi.unstubAllEnvs();
  }
});
