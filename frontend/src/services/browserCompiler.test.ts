import { describe, expect, it, vi } from "vitest";
import { compilerWarmupLanguages, initialCompilerLanguage, prepareBrowserRuntime, precompileBrowserCode } from "./browserCompiler";

describe("compiler entry warmup routing", () => {
  it("warms only the selected compiler route", () => {
    expect(initialCompilerLanguage("/")).toBeNull();
    expect(initialCompilerLanguage("/dashboard")).toBeNull();
    expect(initialCompilerLanguage("/compiler")).toBe("python");
    expect(initialCompilerLanguage("/compiler/java")).toBe("java");
    expect(initialCompilerLanguage("/compiler/python/examples")).toBe("python");
    expect(initialCompilerLanguage("/learn/python")).toBeNull();
    expect(compilerWarmupLanguages("/compiler/java")).toEqual(["java"]);
    expect(compilerWarmupLanguages("/")).toEqual([]);
    expect(compilerWarmupLanguages("/compiler/ruby")).toEqual([]);
    expect(compilerWarmupLanguages("/compiler/java/unknown")).toEqual([]);
  });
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
    receiveNext("precompiled", {id:next});
    await second;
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

it("coalesces concurrent runtime preparation without merging caller progress", async () => {
  const origin = "https://warm.example.net";
  vi.useFakeTimers();
  vi.stubEnv("VITE_BROWSER_COMPILER_ORIGIN", origin);
  const sandbox = Object.getOwnPropertyDescriptor(HTMLIFrameElement.prototype, "sandbox");
  Object.defineProperty(HTMLIFrameElement.prototype, "sandbox", {configurable:true, value:{add:vi.fn()}});
  try {
    const firstProgress: number[] = [];
    const secondProgress: number[] = [];
    const first = prepareBrowserRuntime("c", undefined, progress => firstProgress.push(progress.loaded));
    const second = prepareBrowserRuntime("c", undefined, progress => secondProgress.push(progress.loaded));
    await Promise.resolve();

    const frame = document.querySelector("iframe")!;
    const source = frame.contentWindow!;
    const post = vi.spyOn(source, "postMessage").mockImplementation(() => {});
    const receive = (type: string, extra = {}) => window.dispatchEvent(new MessageEvent("message", {
      origin,
      source,
      data: { protocol: "bountyforge-v1", type, ccSplitWorkers: true, ...extra },
    }));

    receive("ready");
    const prefetchCalls = post.mock.calls.filter(([message]) => (message as {type?: string}).type === "prefetch");
    expect(prefetchCalls).toHaveLength(1);
    const request = prefetchCalls[0][0] as {id: string};
    receive("runtime-progress", {id: request.id, loaded: 1, total: 2});
    receive("prefetch-ready", {id: request.id});

    await Promise.all([first, second]);
    expect(firstProgress).toEqual([1]);
    expect(secondProgress).toEqual([1]);
    vi.advanceTimersByTime(10 * 60_000 + 1);
  } finally {
    if (sandbox) Object.defineProperty(HTMLIFrameElement.prototype,"sandbox",sandbox);
    else Reflect.deleteProperty(HTMLIFrameElement.prototype,"sandbox");
    document.querySelectorAll("iframe").forEach(frame => frame.remove());
    vi.restoreAllMocks();
    vi.unstubAllEnvs();
    vi.useRealTimers();
  }
});

import { compilerBaseUrl, compilerPoolKey, compilerOrigin, normalizePracticeResult, supportsBrowserLanguage, visiblePracticeCases, isStandaloneProgram } from "./browserCompiler";
describe("browser compiler trust boundary", () => {
  it("admits exactly the four curriculum languages", () => {
    for (const lang of ["c","cpp","java","python"]) expect(supportsBrowserLanguage(lang)).toBe(true);
    expect(supportsBrowserLanguage("javascript")).toBe(false);
  });
  it("recognizes real standalone samples for all four curriculum languages", () => {
    const samples = {
      c: "#include <stdio.h>\nint main(void){ puts(\"c\"); }",
      cpp: "#include <iostream>\nint main(){ std::cout << \"cpp\"; }",
      java: "public class Main { public static void main(String[] args){ System.out.print(\"java\"); } }",
      python: "print(\"python\")",
    } as const;
    for (const [language, source] of Object.entries(samples)) {
      expect(supportsBrowserLanguage(language), language).toBe(true);
      expect(isStandaloneProgram(language, source), language).toBe(true);
    }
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
