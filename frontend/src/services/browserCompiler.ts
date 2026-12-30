import { buildFunctionProgram, functionOutputMatches, parseFunctionContract, supportsFunctionContract } from "./browserFunctionHarness";
import type { FunctionContract } from "./browserFunctionHarness";
import {normalizeBrowserObservation,normalizeRuntimePhase,runtimeProfile,canCompareObservation} from "../utils/runtimeEvidence.mjs";
import type { CompilerRuntimeTrace } from "./compilerVisualization";
// Practice-only execution. Never use this result as assessment evidence.
export type BrowserLanguage = "c" | "cpp" | "python" | "java";
export type PracticeResult = {
  engine?: "quick" | "full" | "server";
  success: boolean; stdout: string; stderr: string; compile_error?: string;
  exit_code: number; execution_time: number; output_truncated?:boolean; source: "browser-practice"; verified: false;
  trace?: CompilerRuntimeTrace;
};
export type VisibleCase = { input: string; expected: string; isHidden?: boolean; is_hidden?: boolean };
export type RuntimeProgress = { loaded: number; total: number; cached?: boolean };
export type RuntimePhase = "connecting" | "downloading" | "verifying" | "initializing" | "compiling" | "executing" | "completed" | "cancelled" | "failed";
export type RuntimeMetrics = { language: BrowserLanguage; reused: boolean; initializationCount: number; primed?: boolean };
export type RuntimeProfile = { language: BrowserLanguage; phases: Record<string, number> };
export type BrowserVisualRuntimeTrace = CompilerRuntimeTrace & { language: BrowserLanguage; engine?: "quick" | "full"; profile?: RuntimeProfile };
export const supportsBrowserLanguage = (language: string): language is BrowserLanguage =>
  ["c", "cpp", "python", "java"].includes(language);
export function compilerOrigin(raw: string | undefined, appOrigin: string): string {
  if (!raw) throw new Error("Browser compiler host is not configured.");
  const url = new URL(raw);
  if (url.protocol !== "https:" || url.origin === appOrigin || url.username || url.password ||
      url.pathname !== "/" || url.search || url.hash) {
    throw new Error("Browser compiler requires a separate HTTPS origin.");
  }
  return url.origin;
}
function fullCompilerOrigin(appOrigin: string) {
  return compilerOrigin(import.meta.env.VITE_BROWSER_COMPILER_FULL_ORIGIN || import.meta.env.VITE_BROWSER_COMPILER_ORIGIN, appOrigin);
}
// Only speculative work uses this policy. Run and manual preparation always work.
export function canBackgroundCompile() {
  const device = navigator as Navigator & {
    deviceMemory?: number;
    connection?: { saveData?: boolean; effectiveType?: string };
  };
  return document.visibilityState !== "hidden" && navigator.onLine !== false &&
    !device.connection?.saveData &&
    !["slow-2g","2g","3g"].includes(device.connection?.effectiveType ?? "") &&
    (device.deviceMemory ?? Infinity) > 4 && (device.hardwareConcurrency || Infinity) > 4;
}
export function browserCompilerEnabled(language: string) {
  return supportsBrowserLanguage(language) && import.meta.env.VITE_BROWSER_COMPILER_ENABLED === "true";
}
export async function runBrowserVisualTrace(language: string, code: string, stdin = "", signal?: AbortSignal): Promise<BrowserVisualRuntimeTrace> {
  if (!supportsBrowserLanguage(language)) throw new Error("Language is not available in the browser compiler.");
  return runBrowserFullVisualTrace(language, code, stdin, signal);
}
export async function runBrowserFullVisualTrace(language: string, code: string, stdin = "", signal?: AbortSignal): Promise<BrowserVisualRuntimeTrace> {
  if (!supportsBrowserLanguage(language)) throw new Error("Full runtime tracing is unavailable for this language.");
  let profile: RuntimeProfile | undefined;
  const result = await runBrowserCode(language, code, stdin, signal, undefined, undefined, undefined, value => { profile = value; }, true);
  const trace = result.trace;
  if (!trace || trace.evidence !== "runtime-trace" || !trace.events.length) throw new Error("The Full runtime could not produce bounded trace evidence.");
  return { ...trace, language, engine: "full", ...(profile ? {profile} : {}) };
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
const FRAME_IDLE_EVICTION_MS = 2 * 60_000;
type FrameLease = { frame: HTMLIFrameElement; created: boolean; release: (discard?: boolean) => void };
type FrameWaiter = { background: boolean; grant: () => void; reject: (error: Error) => void; timer: number; signal?: AbortSignal; abort?: () => void };
type FramePoolEntry = { frame?: HTMLIFrameElement; busy: boolean; waiters: FrameWaiter[]; idleTimer?: number };
const framePool = new Map<string, FramePoolEntry>();
let legacyPythonPreparation: AbortController | undefined;
function cancelLegacyPythonPreparation() {
  legacyPythonPreparation?.abort();
  legacyPythonPreparation = undefined;
}
const preconnectedOrigins = new Set<string>();
function preconnectCompiler(origin: string) {
  if (preconnectedOrigins.has(origin) || typeof document === "undefined") return;
  if (Array.from(document.querySelectorAll<HTMLLinkElement>('link[rel="preconnect"]')).some(link => link.href === origin + "/")) {
    preconnectedOrigins.add(origin);
    return;
  }
  const link = document.createElement("link");
  link.rel = "preconnect";
  link.href = origin;
  link.crossOrigin = "anonymous";
  document.head.appendChild(link);
  preconnectedOrigins.add(origin);
}
// C and C++ share a trusted compiler and a language-keyed program cache.
// Python can retain the frame only if the bridge guarantees single-use workers.
export function compilerPoolKey(origin: string, language: BrowserLanguage): string {
  return origin + ":" + (language === "c" || language === "cpp" ? "native" : language);
}
function newFrame(origin: string, language: BrowserLanguage) {
  const frame = document.createElement("iframe");
  frame.sandbox.add("allow-scripts", "allow-same-origin");
  frame.src = origin + (language === "java" ? "/ristretto/bountyforge/" : "/bountyforge/");
  frame.referrerPolicy = "no-referrer";
  frame.title = "Isolated practice compiler";
  frame.hidden = true;
  return frame;
}
function disposeFrame(frame: HTMLIFrameElement, origin: string) {
  frame.contentWindow?.postMessage({ protocol: "bountyforge-v1", type: "dispose", id: crypto.randomUUID() }, origin);
}
// A student switching languages should not retain several heavyweight
// compiler heaps. Leave in-flight work alone, retain the selected pool only.
function evictIdleFrames(except?: string) {
  for (const [key, entry] of framePool) {
    if (key === except || entry.busy || entry.waiters.length) continue;
    if (entry.idleTimer !== undefined) window.clearTimeout(entry.idleTimer);
    if (entry.frame) {
      disposeFrame(entry.frame, new URL(entry.frame.src).origin);
      entry.frame.remove();
    }
    framePool.delete(key);
  }
}
function acquireFrame(origin: string, language: BrowserLanguage, reusable: boolean, signal?: AbortSignal, background = true): Promise<FrameLease> {
  if (signal?.aborted) return Promise.reject(new Error("Run cancelled."));
  const key = compilerPoolKey(origin, language);
  if (language !== "python") cancelLegacyPythonPreparation();
  evictIdleFrames(reusable ? key : undefined);
  if (!reusable) {
    const frame = newFrame(origin, language);
    return Promise.resolve({frame, created: true, release: () => { disposeFrame(frame, origin); frame.remove(); }});
  }
  let entry = framePool.get(key);
  if (!entry) {
    // The public compiler HTML can seed the full runtime before React mounts.
    // Adopt only a same-origin, language-matched frame; never trust an
    // arbitrary iframe already present in the document.
    const expectedPath = language === "java" ? "/ristretto/bountyforge/" : "/bountyforge/";
    const seeded = Array.from(document.querySelectorAll<HTMLIFrameElement>("iframe[data-bf-runtime]"))
      .find(candidate => {
        if (candidate.dataset.bfRuntime !== language) return false;
        try {
          const url = new URL(candidate.src, document.baseURI);
          return url.origin === origin && url.pathname === expectedPath;
        } catch { return false; }
      });
    entry = {busy: false, waiters: [], frame: seeded};
    framePool.set(key, entry);
  }
  return new Promise((resolve, reject) => {
    const advance = () => {
      const next = entry!.waiters.shift();
      if (next) {
        window.clearTimeout(next.timer);
        if (next.abort) next.signal?.removeEventListener("abort", next.abort);
        next.grant();
      } else {
        if (entry!.idleTimer !== undefined) window.clearTimeout(entry!.idleTimer);
        // Do not retain an idle frame in a hidden tab, or alongside a
        // newer active runtime. Active/queued leases are never evicted.
        if (document.visibilityState === "hidden" || [...framePool].some(([other, value]) => other !== key && value.busy)) {
          if (entry!.frame) disposeFrame(entry!.frame, origin);
          entry!.frame?.remove();
          framePool.delete(key);
          return;
        }
        entry!.idleTimer = window.setTimeout(() => {
          if (framePool.get(key) === entry && !entry!.busy && !entry!.waiters.length) {
            if (entry!.frame) disposeFrame(entry!.frame, origin);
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
      if (created) entry!.frame = newFrame(origin, language);
      entry!.busy = true;
      let released = false;
      resolve({frame: entry!.frame!, created, release: (discard = false) => {
        if (released) return;
        released = true;
        if (discard) {
          if (entry!.frame) disposeFrame(entry!.frame, origin);
          entry!.frame?.remove();
          entry!.frame = undefined;
        }
        entry!.busy = false;
        advance();
      }});
    };
    if (!entry!.busy) { grant(); return; }
    if (entry!.waiters.length >= 3) { reject(new Error("Compiler is busy; try again shortly.")); return; }
    const waiter: FrameWaiter = {background, grant, reject, signal, timer: window.setTimeout(() => {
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
    const before = background ? -1 : entry!.waiters.findIndex(item => item.background);
    if (before < 0) entry!.waiters.push(waiter);
    else entry!.waiters.splice(before, 0, waiter);
  });
}
type Warmup = { controller: AbortController; listeners: Set<(p: RuntimeProgress) => void>; users: number; promise: Promise<void> };
const warmups = new Map<string, Warmup>();
export function prepareBrowserRuntime(language: string, signal?: AbortSignal, onProgress?: (progress: RuntimeProgress) => void, force = false): Promise<void> {
  if (language !== "c" && language !== "cpp" && language !== "python" && !(language === "java" && import.meta.env.VITE_BROWSER_JAVA_SPLIT_WORKERS === "true" && import.meta.env.VITE_BROWSER_JAVA_PREWARM === "true")) return Promise.resolve();
  // Explicit manual preparation and Run remain available on every device.
  if (signal?.aborted) return Promise.reject(new Error("Run cancelled."));
  if (!force && !canBackgroundCompile()) return Promise.resolve();
  let origin: string;
  try { origin = fullCompilerOrigin(location.origin); }
  catch (error) { return Promise.reject(error); }
  const key = origin + ":" + language;
  let task = warmups.get(key);
  if (!task) {
    const controller = new AbortController();
    const listeners = new Set<(p: RuntimeProgress) => void>();
    const promise = prepareBrowserRuntimeOnce(origin, language, controller.signal, p => {
      for (const listener of listeners) listener(p);
    }, force);
    task = {controller, listeners, users: 0, promise};
    warmups.set(key, task);
    const current = task;
    const forget = () => { if (warmups.get(key) === current) warmups.delete(key); };
    void promise.then(forget, forget);
  }
  const current = task;
  current.users++;
  return new Promise<void>((resolve, reject) => {
    let settled = false;
    const listener = (p: RuntimeProgress) => {
      try { onProgress?.(p); } catch (error) { finish(error); }
    };
    const finish = (error?: unknown) => {
      if (settled) return;
      settled = true;
      signal?.removeEventListener("abort", cancel);
      current.listeners.delete(listener);
      if (--current.users === 0 && warmups.get(key) === current) {
        // Detach synchronously so an immediate retry cannot join aborted work.
        warmups.delete(key);
        current.controller.abort();
      }
      if (error !== undefined) reject(error); else resolve();
    };
    const cancel = () => finish(new Error("Run cancelled."));
    current.listeners.add(listener);
    signal?.addEventListener("abort", cancel, {once: true});
    void current.promise.then(() => finish(), finish);
    if (signal?.aborted) cancel();
  });
}
// The deployed legacy bridge advertises a persistent interpreter. Never
// reuse a consumed interpreter; instead prime a fresh isolated frame after a
// normal result on capable devices. This is source-free and never delays
// delivery of stdout. A queued explicit Run takes priority.
function replenishLegacyPython(origin: string) {
  if (!canBackgroundCompile() || legacyPythonPreparation) return;
  const entry = framePool.get(compilerPoolKey(origin, "python"));
  if (entry?.busy || entry?.waiters.length) return;
  const controller = new AbortController();
  legacyPythonPreparation = controller;
  const onHidden = () => {
    if (document.visibilityState === "hidden") controller.abort();
  };
  document.addEventListener("visibilitychange", onHidden);
  void prepareBrowserRuntime("python", controller.signal).catch(() => {}).finally(() => {
    document.removeEventListener("visibilitychange", onHidden);
    if (legacyPythonPreparation === controller) legacyPythonPreparation = undefined;
  });
}
function prepareBrowserRuntimeOnce(origin: string, language: BrowserLanguage, signal: AbortSignal, onProgress: (progress: RuntimeProgress) => void, force = false): Promise<void> {
  preconnectCompiler(origin);
  const id = crypto.randomUUID();
  return acquireFrame(origin, language, true, signal).then(lease => new Promise<void>((resolve, reject) => {
    let settled = false;
    let sent = false;
    const hello=()=>{if(!sent&&!settled&&(!lease.created||!lease.frame.contentDocument))lease.frame.contentWindow?.postMessage({protocol:"bountyforge-v1",type:"hello"},origin);};
    const retry=window.setInterval(hello,1000);
    const timer = window.setTimeout(() => finish(new Error("Browser runtime preparation timed out.")), language === "python" ? 5000 : 240000);
    const cancel = () => finish(new Error("Run cancelled."));
    const finish = (error?: Error) => {
      if (settled) return;
      settled = true;
      window.clearTimeout(timer);
      window.clearInterval(retry);
      window.removeEventListener("message", receive);
      signal?.removeEventListener("abort", cancel);
      lease.release(Boolean(error));
      if (error) reject(error); else resolve();
    };
    const receive = (event: MessageEvent) => {
      if (event.origin !== origin || event.source !== lease.frame.contentWindow || event.data?.protocol !== "bountyforge-v1") return;
      if (event.data.type === "ready" && !sent) {
        if (language === "java" && event.data.javaSplitWorkers !== true) { finish(new Error("Java preparation requires the split runtime.")); return; }
        sent = true;
        window.clearInterval(retry);
        if (language === "python") {
          // This is a hint, never a readiness claim. Release the frame
          // immediately so Run can use the worker even mid-initialization.
          if (event.data.pythonPrime === true && (event.data.pythonSingleUse === true || event.data.pythonPersistent === true) && (canBackgroundCompile() || force)) {
            lease.frame.contentWindow?.postMessage({protocol:"bountyforge-v1",type:"prime-python",id,language}, origin);
          }
          finish();
          return;
        }
        if (!force && !canBackgroundCompile()) { finish(new Error("Background preparation deferred.")); return; }
        lease.frame.contentWindow?.postMessage({protocol:"bountyforge-v1",type:"prefetch",id,language,
          prepareNext:language === "java" && canBackgroundCompile()}, origin);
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
    signal?.addEventListener("abort", cancel, {once:true});
    if (lease.created) lease.frame.addEventListener("load",hello,{once:true});
    if (!lease.frame.isConnected) document.body.appendChild(lease.frame);
    hello();
    if (signal?.aborted) finish(new Error("Run cancelled."));
  }));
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
  const origin = fullCompilerOrigin(location.origin);
  preconnectCompiler(origin);
  const id = crypto.randomUUID();
  return acquireFrame(origin, language, true, signal).then(lease => new Promise<void>((resolve, reject) => {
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
  const result = normalizeBrowserObservation(value);
  const candidate = value && typeof value === "object" ? (value as {trace?: unknown}).trace : undefined;
  if (!candidate || typeof candidate !== "object" || Array.isArray(candidate)) return result;
  const source = candidate as Record<string, unknown>;
  if (source.version !== "bountyforge-runtime-v1" || source.evidence !== "runtime-trace" || typeof source.complete !== "boolean" || typeof source.truncated !== "boolean" || typeof source.executionMs !== "number" || !Number.isFinite(source.executionMs) || !Array.isArray(source.events)) return result;
  const allowedKinds = new Set<CompilerRuntimeTrace["events"][number]["kind"]>(["allocation", "loop-check", "memory-read", "variable-write", "output", "operation", "call", "diagnostic", "complete"]);
  const normalizePayload = (value: unknown): Record<string, string | number> | undefined => {
    if (!value || typeof value !== "object" || Array.isArray(value)) return undefined;
    const payload: Record<string, string | number> = {};
    for (const [key, item] of Object.entries(value as Record<string, unknown>).slice(0, 16)) {
      if (!/^[A-Za-z_][A-Za-z0-9_.-]{0,63}$/.test(key)) continue;
      if (typeof item === "string" && item.length <= 240) payload[key] = item;
      else if (typeof item === "number" && Number.isFinite(item) && Math.abs(item) <= 1_000_000_000) payload[key] = item;
    }
    return Object.keys(payload).length ? payload : undefined;
  };
  const boundedEvents = source.events.slice(0, 256);
  const events = boundedEvents.filter((item): item is Record<string, unknown> => {
    if (!item || typeof item !== "object" || Array.isArray(item)) return false;
    const candidate = item as Record<string, unknown>;
    const lineIsValid = candidate.line === undefined || (Number.isInteger(candidate.line) && Number(candidate.line) >= 1);
    return typeof candidate.id === "string" && typeof candidate.kind === "string" && allowedKinds.has(candidate.kind as CompilerRuntimeTrace["events"][number]["kind"]) && typeof candidate.label === "string" && candidate.evidence === "runtime-trace" && lineIsValid;
  }).slice(0, 256).map((item) => ({
    id: String(item.id).slice(0, 120),
    kind: item.kind as CompilerRuntimeTrace["events"][number]["kind"],
    label: String(item.label).slice(0, 180),
    evidence: "runtime-trace" as const,
    ...(item.line !== undefined ? {line: Number(item.line)} : {}),
    ...(normalizePayload(item.payload) ? {payload: normalizePayload(item.payload)} : {}),
  }));
  if (!events.length || events.length !== boundedEvents.length) return result;
  return {...result, trace: {version: "bountyforge-runtime-v1", evidence: "runtime-trace", complete: source.complete, truncated: source.truncated, events, executionMs: source.executionMs}};
}
export async function runBrowserCode(language: string, code: string, stdin = "", signal?: AbortSignal, onProgress?: (progress: RuntimeProgress) => void, onPhase?: (phase: RuntimePhase) => void, onMetrics?: (metrics: RuntimeMetrics) => void, onProfile?: (profile: RuntimeProfile) => void, trace=false): Promise<PracticeResult> {
  if (!supportsBrowserLanguage(language)) throw new Error("Language is not available in the browser compiler.");
  if (!code.trim() || code.length > 120000 || stdin.length > 50000) throw new Error("Source or input exceeds practice limits.");
  if (signal?.aborted) throw new Error("Run cancelled.");
  const origin = fullCompilerOrigin(location.origin);
  preconnectCompiler(origin);
  const id = crypto.randomUUID();
  const lease = await acquireFrame(origin, language, language !== "java" || import.meta.env.VITE_BROWSER_JAVA_SPLIT_WORKERS === "true", signal, false);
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
    let singleUsePython = false;
    let legacyPythonPrime = false;
    const cleanup = (removeFrame = false) => {
      if (handshakeTimer !== undefined) clearTimeout(handshakeTimer);
      if (helloRetry !== undefined) clearInterval(helloRetry);
      if (lifecycleTimer !== undefined) clearTimeout(lifecycleTimer);
      if (executionTimer !== undefined) clearTimeout(executionTimer);
      window.removeEventListener("message", receive);
      signal?.removeEventListener("abort", cancel);
      lease.release(removeFrame || (language === "python" && !singleUsePython));
    };
    const finish = (error?: Error, result?: PracticeResult) => {
      if (settled) return;
      settled = true;
      cleanup(Boolean(error) || result?.exit_code === 124);
      if (error) reject(error); else {
        resolve(result!);
        if (legacyPythonPrime && !trace && result?.exit_code !== 124 && !signal?.aborted) replenishLegacyPython(origin);
      }
    };
    const cancel = () => finish(new Error("Run cancelled."));
    const receive = (event: MessageEvent) => {
      if (event.origin !== origin || event.source !== frame.contentWindow) return;
      const message = event.data;
      if (!message || message.protocol !== "bountyforge-v1") return;
      if (message.type === "ready" && !sent) {
        sent = true;
        ccSplitWorkers = (language === "c" || language === "cpp") && message.ccSplitWorkers === true;
        singleUsePython = language === "python" && message.pythonSingleUse === true;
        legacyPythonPrime = language === "python" && !singleUsePython && message.pythonPersistent === true && message.pythonPrime === true;
        if (handshakeTimer !== undefined) clearTimeout(handshakeTimer);
        if (helloRetry !== undefined) clearInterval(helloRetry);
        lifecycleTimer = window.setTimeout(() => finish(new Error("The browser runtime exceeded its preparation deadline. Your code is saved; try again.")), 240000);
        frame.contentWindow?.postMessage({ protocol: "bountyforge-v1", type: "run", id, language, code, stdin, trace,
          prepareNext: !trace && (singleUsePython || language === "java") && canBackgroundCompile() }, origin);
      } else if (sent && message.id === id && message.type === "result") {
        try { const result = normalizePracticeResult(message.result); onPhase?.(result.success ? "completed" : "failed"); finish(undefined, {...result, engine:"full"}); }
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
        onMetrics?.({language: message.language, reused: message.reused, initializationCount: message.initializationCount,
          ...(language === "python" && message.primed === true ? {primed:true} : {})});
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
