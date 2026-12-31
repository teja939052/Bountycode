// Best-effort post-load compiler warming. This module is dynamically imported
// so the normal BountyCode shell never waits for compiler code or assets.
let scheduled = false;

type ConnectionLike = { saveData?: boolean; effectiveType?: string };

function connectionAllowsWarmup() {
  const connection = (navigator as Navigator & { connection?: ConnectionLike }).connection;
  return !connection?.saveData && !["slow-2g", "2g", "3g"].includes(connection?.effectiveType ?? "");
}

export function scheduleCompilerBackgroundWarmup() {
  // Compiler pages have their own visible preparation controller. Running the
  // landing-page installer there would race that controller and its 20s abort
  // could cancel a legitimate user-requested warmup.
  if (scheduled || typeof window === "undefined" || location.pathname.startsWith("/compiler") || !connectionAllowsWarmup()) return;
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
      // Twenty seconds is the readiness target, not a reason to throw away a
      // partially downloaded verified toolchain. Keep filling the immutable
      // cache for a bounded idle window; interaction still aborts immediately.
      const stopAt = window.setTimeout(() => controller.abort(), 120_000);
      void import("./browserCompiler").then(async ({browserCompilerEnabled, prepareBrowserRuntime}) => {
        // The four runtimes are isolated in separate workers. Start their
        // immutable asset downloads together so the 20s budget is a wall-clock
        // budget for the set, rather than four serial budgets. Execution is
        // still paused as soon as the student interacts with the page.
        const languages = ["python", "c", "cpp", "java"] as const;
        await Promise.allSettled(languages
          .filter(language => browserCompilerEnabled(language))
          .map(language => prepareBrowserRuntime(language, controller.signal, undefined, true)));
      }).catch(() => {}).finally(() => {
        window.clearTimeout(stopAt);
        if (active === controller) active = undefined;
        // A tab can become visible before its aborted warmup settles. Retry
        // after the same idle window instead of silently losing preparation.
        if (controller.signal.aborted && !finished && !document.hidden && connectionAllowsWarmup()) {
          window.clearTimeout(resumeTimer);
          resumeTimer = window.setTimeout(schedule, 2_000);
        }
      });
    };
    const idle = (window as Window & { requestIdleCallback?: (cb: () => void, options?: {timeout:number}) => number }).requestIdleCallback;
    if (idle) idle(begin, {timeout: 750});
    else resumeTimer = window.setTimeout(begin, 750);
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
