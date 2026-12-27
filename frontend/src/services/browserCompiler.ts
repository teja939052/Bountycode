import { buildFunctionProgram, functionOutputMatches, parseFunctionContract, supportsFunctionContract } from "./browserFunctionHarness";
import type { FunctionContract } from "./browserFunctionHarness";
import {normalizeBrowserObservation,normalizeRuntimePhase,runtimeProfile,canCompareObservation} from "../utils/runtimeEvidence.mjs";
import {buildPythonTraceProgram,parsePythonTrace} from "../utils/pythonTraceHarness.mjs";
// Practice-only execution. Never use this result as assessment evidence.
export type BrowserLanguage = "c" | "cpp" | "python" | "java";
export type PracticeResult = {
  success: boolean; stdout: string; stderr: string; compile_error?: string;
  exit_code: number; execution_time: number; output_truncated?:boolean; source: "browser-practice"; verified: false;
};
export type VisibleCase = { input: string; expected: string; isHidden?: boolean; is_hidden?: boolean };
export type RuntimeProgress = { loaded: number; total: number; cached?: boolean };
export type RuntimePhase = "connecting" | "downloading" | "verifying" | "initializing" | "compiling" | "executing" | "completed" | "cancelled" | "failed";
export type RuntimeMetrics = { language: BrowserLanguage; reused: boolean; initializationCount: number };
export type RuntimeProfile = { language: BrowserLanguage; phases: Record<string, number> };
export type BrowserTraceObservation = { success: boolean; [key: string]: unknown };
export const supportsBrowserLanguage = (language: string): language is BrowserLanguage =>
  ["c", "cpp", "python", "java"].includes(language);
export function compilerBaseUrl(raw: string | undefined, appOrigin: string): string {
  if (!raw) throw new Error("Browser compiler host is not configured.");
  const rawPath = raw.replace(/^[a-z]+:\/\/[^/]*(?=\/|$)/i, "").split(/[?#]/, 1)[0];
  if (rawPath.includes("//") || rawPath.includes("/./") || rawPath.includes("/../") || rawPath.endsWith("/..") || rawPath.endsWith("/.")) {
    throw new Error("Browser compiler requires a normalized base path.");
  }
  const url = new URL(raw);
  const segments = url.pathname.split("/").filter(Boolean);
  if (url.protocol !== "https:" || url.origin === appOrigin || url.username || url.password ||
      url.search || url.hash || !url.pathname.endsWith("/") ||
      segments.some(segment => !/^[A-Za-z0-9_-]+$/.test(segment))) {
    throw new Error("Browser compiler requires a separate HTTPS origin and safe base path.");
  }
  return url.origin + url.pathname;
}
export function compilerOrigin(raw: string | undefined, appOrigin: string): string {
  return new URL(compilerBaseUrl(raw, appOrigin)).origin;
}
export function browserCompilerEnabled(language: string) {
  return supportsBrowserLanguage(language) && import.meta.env.VITE_BROWSER_COMPILER_ENABLED === "true";
}
export function initialCompilerLanguage(pathname: string): BrowserLanguage | null {
  const match = pathname.match(/^\/compiler(?:\/(c|cpp|python|java)(?:\/examples)?)?\/?$/);
  if (match) return (match[1] as BrowserLanguage | undefined) ?? "python";
  return null;
}
export function compilerWarmupLanguages(pathname: string): BrowserLanguage[] {
  const preferred = initialCompilerLanguage(pathname);
  return preferred ? [preferred] : [];
}
// Conservative entrypoint check for LeetCode-style function-only templates.
export function isStandaloneProgram(language: string, code: string): boolean {
  if (language === "c" || language === "cpp") return /\bmain\s*\(/.test(code);
  if (language === "java") return /\bclass\s+Main\b/.test(code) && /\bstatic\s+void\s+main\s*\(/.test(code);
  if (language === "python") return /^if\s+__name__\s*==|^(?:print|input)\s*\(/m.test(code);
  return false;
}
// A Run may arrive while the same-language prewarm is still downloading and
// initializing the shared compiler frame. Let it join that work instead of
// failing at the old 60-second queue boundary.
const FRAME_QUEUE_DEADLINE_MS = 240_000;
// Keep a prepared compiler available while a student is actively studying,
// while still bounding retained iframe memory when a page is abandoned.
const FRAME_IDLE_EVICTION_MS = 10 * 60_000;
type FrameLease = { frame: HTMLIFrameElement; created: boolean; release: (discard?: boolean) => void };
type FrameWaiter = { grant: () => void; reject: (error: Error) => void; timer: number; signal?: AbortSignal; abort?: () => void };
type FramePoolEntry = { frame?: HTMLIFrameElement; busy: boolean; waiters: FrameWaiter[]; idleTimer?: number };
const framePool = new Map<string, FramePoolEntry>();
type PreparationTask = {
  controller: AbortController;
  promise: Promise<void>;
  listeners: Set<(progress: RuntimeProgress) => void>;
  users: number;
  settled: boolean;
};
const preparationTasks = new Map<string, PreparationTask>();
let preconnectedOrigin = "";
function preconnectCompiler(origin: string) {
  if (preconnectedOrigin === origin || typeof document === "undefined") return;
  const link = document.createElement("link");
  link.rel = "preconnect";
  link.href = origin;
  link.crossOrigin = "anonymous";
  document.head.appendChild(link);
  preconnectedOrigin = origin;
}
// C and C++ share a trusted compiler and a language-keyed program cache.
// Python may retain a frame with a pristine bootstrap image, never a used interpreter.
export function compilerPoolKey(origin: string, language: BrowserLanguage): string {
  return origin + ":" + (language === "c" || language === "cpp" ? "native" : language);
}
function newFrame(base: string, language: BrowserLanguage) {
  const frame = document.createElement("iframe");
  frame.sandbox.add("allow-scripts", "allow-same-origin");
  frame.src = base + (language === "java" ? "ristretto/bountyforge/index.html" : "bountyforge/index.html");
  frame.referrerPolicy = "no-referrer";
  frame.title = "Isolated practice compiler";
  frame.hidden = true;
  return frame;
}
function disposeFrame(frame: HTMLIFrameElement, base: string) {
  frame.contentWindow?.postMessage({ protocol: "bountyforge-v1", type: "dispose", id: crypto.randomUUID() }, new URL(base).origin);
}
function acquireFrame(base: string, language: BrowserLanguage, reusable: boolean, signal?: AbortSignal): Promise<FrameLease> {
  const origin = new URL(base).origin;
  if (!reusable) {
    const frame = newFrame(base, language);
    return Promise.resolve({frame, created: true, release: () => { disposeFrame(frame, base); frame.remove(); }});
  }
  const key = compilerPoolKey(base, language);
  let entry = framePool.get(key);
  if (!entry) { entry = {busy: false, waiters: []}; framePool.set(key, entry); }
  return new Promise((resolve, reject) => {
    const advance = () => {
      const next = entry!.waiters.shift();
      if (next) {
        window.clearTimeout(next.timer);
        if (next.abort) next.signal?.removeEventListener("abort", next.abort);
        next.grant();
      } else {
        if (entry!.idleTimer !== undefined) window.clearTimeout(entry!.idleTimer);
        entry!.idleTimer = window.setTimeout(() => {
          if (!entry!.busy && !entry!.waiters.length) {
            if (entry!.frame) disposeFrame(entry!.frame, base);
            entry!.frame?.remove();
            framePool.delete(key);
          }
        }, FRAME_IDLE_EVICTION_MS);
      }
    };
    const grant = () => {
      if (signal?.aborted) {
        reject(new Error("Run cancelled."));
        advance();
        return;
      }
      if (entry!.idleTimer !== undefined) window.clearTimeout(entry!.idleTimer);
      const created = !entry!.frame || !entry!.frame.isConnected;
      if (created) entry!.frame = newFrame(base, language);
      entry!.busy = true;
      let released = false;
      resolve({frame: entry!.frame!, created, release: (discard = false) => {
        if (released) return;
        released = true;
        if (discard) {
          if (entry!.frame) disposeFrame(entry!.frame, base);
          entry!.frame?.remove();
          entry!.frame = undefined;
        }
        entry!.busy = false;
        advance();
      }});
    };
    if (!entry!.busy) { grant(); return; }
    if (entry!.waiters.length >= 3) { reject(new Error("Compiler is busy; try again shortly.")); return; }
    const waiter: FrameWaiter = {grant, reject, signal, timer: window.setTimeout(() => {
      const index = entry!.waiters.indexOf(waiter);
      if (index >= 0) entry!.waiters.splice(index, 1);
      if (waiter.abort) signal?.removeEventListener("abort", waiter.abort);
      reject(new Error("Compiler queue deadline exceeded."));
    }, FRAME_QUEUE_DEADLINE_MS)};
    waiter.abort = () => {
      const index = entry!.waiters.indexOf(waiter);
      if (index >= 0) entry!.waiters.splice(index, 1);
      window.clearTimeout(waiter.timer);
      reject(new Error("Run cancelled."));
    };
    signal?.addEventListener("abort", waiter.abort, {once:true});
    entry!.waiters.push(waiter);
  });
}
function prepareBrowserRuntimeOnce(language: BrowserLanguage, signal: AbortSignal, onProgress?: (progress: RuntimeProgress) => void): Promise<void> {
  const base = compilerBaseUrl(import.meta.env.VITE_BROWSER_COMPILER_ORIGIN, location.origin);
  const origin = new URL(base).origin;
  preconnectCompiler(origin);
  const id = crypto.randomUUID();
  return acquireFrame(base, language, true, signal).then(lease => new Promise<void>((resolve, reject) => {
    let settled = false;
    let sent = false;
    const hello=()=>{if(!sent&&!settled&&(!lease.created||!lease.frame.contentDocument))lease.frame.contentWindow?.postMessage({protocol:"bountyforge-v1",type:"hello"},origin);};
    const retry=window.setInterval(hello,1000);
    const timer = window.setTimeout(() => finish(new Error("Browser runtime preparation timed out.")), 240000);
    const cancel = () => finish(new Error("Run cancelled."));
    const finish = (error?: Error) => {
      if (settled) return;
      settled = true;
      window.clearTimeout(timer);
      window.clearInterval(retry);
      window.removeEventListener("message", receive);
      signal.removeEventListener("abort", cancel);
      lease.release(Boolean(error));
      if (error) reject(error); else resolve();
    };
    const receive = (event: MessageEvent) => {
      if (event.origin !== origin || event.source !== lease.frame.contentWindow || event.data?.protocol !== "bountyforge-v1") return;
      if (event.data.type === "ready" && !sent) {
        if (language === "python" && event.data.pythonPrewarm !== true) { finish(new Error("Python preparation is unavailable.")); return; }
        if (language === "java" && event.data.javaSplitWorkers !== true) { finish(new Error("Java preparation requires the split runtime.")); return; }
        sent = true;
        window.clearInterval(retry);
        lease.frame.contentWindow?.postMessage({protocol:"bountyforge-v1",type:"prefetch",id,language}, origin);
        return;
      }
      if (!sent || event.data.id !== id) return;
      if (event.data.type === "prefetch-ready") finish();
      else if (event.data.type === "prefetch-failed") finish(new Error("Browser runtime preparation failed."));
      else if (event.data.type === "runtime-progress" &&
          Number.isInteger(event.data.loaded) && Number.isInteger(event.data.total) &&
          event.data.loaded >= 0 && event.data.loaded <= event.data.total) {
        onProgress?.({
          loaded: event.data.loaded,
          total: event.data.total,
          cached: typeof event.data.cached === "boolean" ? event.data.cached : undefined,
        });
      }
    };
    window.addEventListener("message", receive);
    signal.addEventListener("abort", cancel, {once:true});
    if (lease.created) lease.frame.addEventListener("load",hello,{once:true});
    if (!lease.frame.isConnected) document.body.appendChild(lease.frame);
    hello();
    if (signal.aborted) finish(new Error("Run cancelled."));
  }));
}

/**
 * Coalesce concurrent warmups for one language and runner revision. Multiple
 * pages can request preparation during navigation, editor mount, and an
 * explicit "prepare" click. They should share one isolated frame handshake
 * and one runtime download, while each caller keeps its own abort semantics.
 */
export function prepareBrowserRuntime(language: string, signal?: AbortSignal, onProgress?: (progress: RuntimeProgress) => void): Promise<void> {
  const pythonPrewarm = import.meta.env.VITE_BROWSER_PYTHON_PREWARM !== "false";
  const javaPrewarm = import.meta.env.VITE_BROWSER_JAVA_SPLIT_WORKERS === "true" && import.meta.env.VITE_BROWSER_JAVA_PREWARM !== "false";
  if (language !== "c" && language !== "cpp" && !(language === "python" && pythonPrewarm) && !(language === "java" && javaPrewarm)) return Promise.resolve();
  if (signal?.aborted) return Promise.reject(new Error("Run cancelled."));
  const browserLanguage = language as BrowserLanguage;
  const base = compilerBaseUrl(import.meta.env.VITE_BROWSER_COMPILER_ORIGIN, location.origin);
  const key = `${base}:${browserLanguage}`;
  let task = preparationTasks.get(key);
  if (!task) {
    const controller = new AbortController();
    const listeners = new Set<(progress: RuntimeProgress) => void>();
    const promise = prepareBrowserRuntimeOnce(browserLanguage, controller.signal, progress => {
      for (const listener of listeners) listener(progress);
    });
    task = {controller, promise, listeners, users: 0, settled: false};
    preparationTasks.set(key, task);
    const current = task;
    promise.then(() => { current.settled = true; }, () => { current.settled = true; })
      .then(() => { if (preparationTasks.get(key) === current) preparationTasks.delete(key); });
  }
  const current = task;
  current.users += 1;
  return new Promise<void>((resolve, reject) => {
    let settled = false;
    const listener = (progress: RuntimeProgress) => onProgress?.(progress);
    const finish = (error?: unknown) => {
      if (settled) return;
      settled = true;
      current.listeners.delete(listener);
      signal?.removeEventListener("abort", cancel);
      current.users -= 1;
      if (!current.users && !current.settled) current.controller.abort();
      if (error) reject(error); else resolve();
    };
    const cancel = () => finish(new Error("Run cancelled."));
    current.listeners.add(listener);
    signal?.addEventListener("abort", cancel, {once:true});
    current.promise.then(() => finish(), finish);
    if (signal?.aborted) cancel();
  });
}
// Compile the current native draft during an editor idle window. The runtime
// stores only verified output bytes keyed by the exact source, so Run can skip
// Clang/LLD when the student has paused editing. This is best-effort UX work:
// An edit supersedes a draft. A posted compile must drain before we reuse
// the frame, but a queued obsolete draft can be cancelled immediately.
export function precompileBrowserCode(language: string, code: string, signal?: AbortSignal, onProgress?: (progress: RuntimeProgress) => void): Promise<void> {
  if ((language !== "c" && language !== "cpp") || !isStandaloneProgram(language, code)) return Promise.resolve();
  if (signal?.aborted) return Promise.reject(new Error("Run cancelled."));
  if (code.length > 120000) return Promise.resolve();
  const base = compilerBaseUrl(import.meta.env.VITE_BROWSER_COMPILER_ORIGIN, location.origin);
  const origin = new URL(base).origin;
  preconnectCompiler(origin);
  const id = crypto.randomUUID();
  return acquireFrame(base, language, true, signal).then(lease => new Promise<void>((resolve, reject) => {
    let settled = false;
    let sent = false;
    let handshakeTimer: number | undefined;
    let helloRetry: number | undefined;
    const finish = (error?: Error, discard = Boolean(error)) => {
      if (settled) return;
      settled = true;
      if (handshakeTimer !== undefined) clearTimeout(handshakeTimer);
      if (helloRetry !== undefined) clearInterval(helloRetry);
      window.removeEventListener("message", receive);
      signal?.removeEventListener("abort", cancel);
      lease.release(discard);
      if (signal?.aborted) reject(new Error("Run cancelled."));
      else if (error) reject(error); else resolve();
    };
    const cancel = () => {
      finish(new Error("Run cancelled."));
    };
    const hello = () => {
      if (!sent && !settled && (!lease.created || !lease.frame.contentDocument)) {
        lease.frame.contentWindow?.postMessage({protocol:"bountyforge-v1", type:"hello"}, origin);
      }
    };
    const receive = (event: MessageEvent) => {
      if (event.origin !== origin || event.source !== lease.frame.contentWindow || event.data?.protocol !== "bountyforge-v1") return;
      if (event.data.type === "ready" && !sent) {
        if (event.data.ccSplitWorkers !== true) { finish(new Error("Native compiler split workers are unavailable.")); return; }
        sent = true;
        if (handshakeTimer !== undefined) clearTimeout(handshakeTimer);
        if (helloRetry !== undefined) clearInterval(helloRetry);
        handshakeTimer = window.setTimeout(() => finish(new Error("Draft compilation timed out.")), FRAME_QUEUE_DEADLINE_MS);
        lease.frame.contentWindow?.postMessage({protocol:"bountyforge-v1", type:"precompile", id, language, code, stdin:""}, origin);
        return;
      }
      if (!sent || event.data.id !== id) return;
      if (event.data.type === "runtime-progress" &&
          Number.isInteger(event.data.loaded) && Number.isInteger(event.data.total) &&
          event.data.loaded >= 0 && event.data.loaded <= event.data.total) {
        onProgress?.({loaded: event.data.loaded, total: event.data.total,
          cached: typeof event.data.cached === "boolean" ? event.data.cached : undefined});
        return;
      }
      if (event.data.type === "precompiled") finish();
      else if (event.data.type === "result" && event.data.result?.exit_code !== 124 &&
               typeof event.data.result?.compile_error === "string" && event.data.result.compile_error.length) {
        finish(new Error("Draft contains compiler diagnostics."), false);
      }
      else if (event.data.type === "unavailable" || event.data.type === "result") finish(new Error("Draft precompilation failed."));
    };
    handshakeTimer = window.setTimeout(() => finish(new Error("The browser runtime did not initialize.")), 60000);
    window.addEventListener("message", receive);
    signal?.addEventListener("abort", cancel, {once:true});
    helloRetry = window.setInterval(hello, 1000);
    if (lease.created) lease.frame.addEventListener("load", hello, {once:true});
    if (!lease.frame.isConnected) document.body.appendChild(lease.frame);
    hello();
    if (signal?.aborted) finish(new Error("Run cancelled."));
  }));
}
export function normalizePracticeResult(value: unknown): PracticeResult {
  return normalizeBrowserObservation(value);
}
export async function runBrowserCode(language: string, code: string, stdin = "", signal?: AbortSignal, onProgress?: (progress: RuntimeProgress) => void, onPhase?: (phase: RuntimePhase) => void, onMetrics?: (metrics: RuntimeMetrics) => void, onProfile?: (profile: RuntimeProfile) => void): Promise<PracticeResult> {
  if (!supportsBrowserLanguage(language)) throw new Error("Language is not available in the browser compiler.");
  if (!code.trim() || code.length > 120000 || stdin.length > 50000) throw new Error("Source or input exceeds practice limits.");
  if (signal?.aborted) throw new Error("Run cancelled.");
  const base = compilerBaseUrl(import.meta.env.VITE_BROWSER_COMPILER_ORIGIN, location.origin);
  const origin = new URL(base).origin;
  preconnectCompiler(origin);
  const id = crypto.randomUUID();
  const lease = await acquireFrame(base, language, (language === "python" && import.meta.env.VITE_BROWSER_PYTHON_PREWARM === "true") || language === "c" || language === "cpp" || (language === "java" && import.meta.env.VITE_BROWSER_JAVA_SPLIT_WORKERS === "true"), signal);
  const {frame} = lease;
  return new Promise((resolve, reject) => {
    let sent = false;
    let settled = false;
    let handshakeTimer: number | undefined;
    let helloRetry: number | undefined;
    const hello=()=>{if(!sent&&!settled&&(!lease.created||!frame.contentDocument))frame.contentWindow?.postMessage({protocol:"bountyforge-v1",type:"hello"},origin);};
    let lifecycleTimer: number | undefined;
    let executionTimer: number | undefined;
    let executionPhaseStarted = false;
    let ccSplitWorkers = false;
    let disposablePython = false;
    const cleanup = (removeFrame = false) => {
      if (handshakeTimer !== undefined) clearTimeout(handshakeTimer);
      if (helloRetry !== undefined) clearInterval(helloRetry);
      if (lifecycleTimer !== undefined) clearTimeout(lifecycleTimer);
      if (executionTimer !== undefined) clearTimeout(executionTimer);
      window.removeEventListener("message", receive);
      signal?.removeEventListener("abort", cancel);
      lease.release(removeFrame);
    };
    const finish = (error?: Error, result?: PracticeResult) => {
      if (settled) return;
      settled = true;
      cleanup((language === "python" && !disposablePython) || Boolean(error) || result?.exit_code === 124);
      if (error) reject(error); else resolve(result!);
    };
    const cancel = () => finish(new Error("Run cancelled."));
    const receive = (event: MessageEvent) => {
      if (event.origin !== origin || event.source !== frame.contentWindow) return;
      const message = event.data;
      if (!message || message.protocol !== "bountyforge-v1") return;
      if (message.type === "ready" && !sent) {
        sent = true;
        ccSplitWorkers = (language === "c" || language === "cpp") && message.ccSplitWorkers === true;
        disposablePython = language === "python" && message.pythonDisposable === true;
        if (handshakeTimer !== undefined) clearTimeout(handshakeTimer);
        if (helloRetry !== undefined) clearInterval(helloRetry);
        lifecycleTimer = window.setTimeout(() => finish(new Error("The browser runtime exceeded its preparation deadline. Your code is saved; try again.")), 240000);
        frame.contentWindow?.postMessage({ protocol: "bountyforge-v1", type: "run", id, language, code, stdin }, origin);
      } else if (sent && message.id === id && message.type === "result") {
        try { const result = normalizePracticeResult(message.result); onPhase?.(result.success ? "completed" : "failed"); finish(undefined, result); }
        catch (error) { finish(error instanceof Error ? error : new Error("Invalid compiler result")); }
      } else if (sent && message.id === id && message.type === "unavailable") {
        onPhase?.("failed");
        finish(new Error("Browser runtime unavailable. Your code is saved; try again."));
      } else if (sent && message.id === id && message.type === "phase") {
        const phase=normalizeRuntimePhase(message.phase);
        if(!phase||["completed","cancelled","failed"].includes(phase))return;
        onPhase?.(phase);
        if (phase === "executing" && !executionPhaseStarted) {
          executionPhaseStarted = true;
          if (lifecycleTimer !== undefined) clearTimeout(lifecycleTimer);
          if (executionTimer !== undefined) clearTimeout(executionTimer);
          executionTimer = window.setTimeout(() => finish(new Error("Program execution timed out. Stop the run and try a smaller program.")), ccSplitWorkers ? 12000 : 10000);
        }
      } else if (sent && message.id === id && message.type === "runtime-progress" &&
          Number.isInteger(message.loaded) && Number.isInteger(message.total) && message.loaded >= 0 && message.loaded <= message.total) {
        onProgress?.({ loaded: message.loaded, total: message.total });
      } else if (sent && message.id === id && message.type === "runtime-metrics" &&
          message.language===language && typeof message.reused === "boolean" && Number.isSafeInteger(message.initializationCount) && message.initializationCount>=0) {
        onMetrics?.({language: message.language, reused: message.reused, initializationCount: message.initializationCount});
      } else if (sent && message.id === id && message.type === "runtime-profile") {
        const profile=runtimeProfile(message,language);if(profile)onProfile?.(profile);
      }
    };
    handshakeTimer = window.setTimeout(() => finish(new Error("The browser runtime did not initialize. Check connectivity or try again.")), 60000);
    window.addEventListener("message", receive);
    signal?.addEventListener("abort", cancel, { once: true });
    helloRetry=window.setInterval(hello,1000);
    if (lease.created) frame.addEventListener("load",hello,{once:true});
    if (!frame.isConnected) document.body.appendChild(frame);
    // Re-handshake on every run so pooled frames work with dynamic preview origins.
    hello();
    if (signal?.aborted) cancel();
  });
}

/**
 * Opt-in visual observation through the existing isolated browser runtime.
 *
 * Normal compiler runs stay on runBrowserCode and never receive trace
 * instrumentation. The visual path owns its envelope and provenance here so
 * every consumer uses the same bounded event protocol and parser.
 */
export async function observePythonTrace(code: string, stdin = "", signal?: AbortSignal): Promise<BrowserTraceObservation> {
  const nonce = crypto.randomUUID().replaceAll("-", "");
  const observed = await runBrowserCode(
    "python",
    buildPythonTraceProgram(code, nonce),
    stdin,
    signal,
  );
  return parsePythonTrace(observed, nonce, code.split("\n").length) as BrowserTraceObservation;
}

export function visiblePracticeCases(cases: VisibleCase[]): VisibleCase[] {
  if (cases.some(c => c.isHidden || c.is_hidden)) throw new Error("Hidden cases must be executed by the server.");
  if (!cases.length || cases.length > 20) throw new Error("Select between 1 and 20 visible test cases.");
  return cases;
}
const compare = (s: string) => s.replace(/\r\n/g, "\n").trim();
export async function runBrowserTests(language: string, code: string, cases: VisibleCase[], signal?: AbortSignal, contract?: FunctionContract,onPhase?: (phase:RuntimePhase,index:number,total:number)=>void) {
  const results = [];
  if (!supportsBrowserLanguage(language)) throw new Error("Unsupported browser language.");
  if (contract && (!parseFunctionContract(contract) || !supportsFunctionContract(language, contract))) throw new Error("Unsupported function contract.");
  for (const [index,test] of visiblePracticeCases(cases).entries()) {
    const program = contract ? buildFunctionProgram(language, code, contract, test.input) : {code, stdin:test.input};
    onPhase?.("connecting",index+1,cases.length);
    const result = await runBrowserCode(language, program.code, program.stdin, signal,undefined,phase=>onPhase?.(phase,index+1,cases.length));
    results.push({ input: test.input, expected: test.expected, actual: result.stdout,
      passed: canCompareObservation(result) && (contract ? functionOutputMatches(result.stdout,test.expected,contract) : compare(result.stdout) === compare(test.expected)),
      error: result.output_truncated ? "Output incomplete; comparison unavailable." : result.compile_error || result.stderr, execution_time: result.execution_time, is_hidden: false });
    if (result.compile_error) break;
  }
  const passed_count = results.filter(r => r.passed).length;
  const all_passed = passed_count === cases.length;
  return { success: all_passed, all_passed, passed_count, total_count: cases.length, results,
    summary: "Local practice only — submit for verified grading", source: "browser-practice", verified: false };
}
