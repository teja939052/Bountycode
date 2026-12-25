// Best-effort post-load compiler warming. This module is dynamically imported
// so the normal BountyCode shell never waits for compiler code or assets.
let scheduled = false;

type ConnectionLike = { saveData?: boolean; effectiveType?: string };

function connectionAllowsWarmup() {
  const connection = (navigator as Navigator & { connection?: ConnectionLike }).connection;
  return !connection?.saveData && !["slow-2g", "2g", "3g"].includes(connection?.effectiveType ?? "");
}

export function scheduleCompilerBackgroundWarmup() {
  if (scheduled || typeof window === "undefined" || !connectionAllowsWarmup()) return;
  scheduled = true;

  let resumeTimer: number | undefined;
  let active: AbortController | undefined;
  let finished = false;

  const schedule = () => {
    if (finished || document.hidden || !connectionAllowsWarmup()) return;
    window.clearTimeout(resumeTimer);
    const begin = () => {
      if (finished || document.hidden || active) return;
      active = new AbortController();
      const controller = active;
      const stopAt = window.setTimeout(() => controller.abort(), 20_000);
      void import("./browserCompiler").then(async ({browserCompilerEnabled, prepareBrowserRuntime}) => {
        // Python is the default low-friction lane; warm the native lanes next.
        // Each lane is isolated and sequential so the landing page remains
        // responsive instead of competing for all low-end CPU cores at once.
        for (const language of ["python", "c", "cpp", "java"] as const) {
          if (controller.signal.aborted || !browserCompilerEnabled(language)) break;
          try { await prepareBrowserRuntime(language, controller.signal, undefined, true); }
          catch { if (controller.signal.aborted) break; }
        }
      }).catch(() => {}).finally(() => {
        window.clearTimeout(stopAt);
        if (active === controller) active = undefined;
      });
    };
    const idle = (window as Window & { requestIdleCallback?: (cb: () => void, options?: {timeout:number}) => number }).requestIdleCallback;
    if (idle) idle(begin, {timeout: 2_000});
    else resumeTimer = window.setTimeout(begin, 1_500);
  };

  const pauseForInteraction = () => {
    active?.abort();
    active = undefined;
    window.clearTimeout(resumeTimer);
    resumeTimer = window.setTimeout(schedule, 2_000);
  };
  window.addEventListener("pointerdown", pauseForInteraction, {passive: true});
  window.addEventListener("keydown", pauseForInteraction, {passive: true});
  window.addEventListener("touchstart", pauseForInteraction, {passive: true});
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) active?.abort();
    else schedule();
  }, {passive: true});
  schedule();
}
