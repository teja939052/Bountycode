import {useEffect, useRef} from "react";
import {browserCompilerEnabled, canBackgroundCompile, prepareBrowserRuntime} from "../services/browserCompiler";

// A hint only. Initialization may still be running when the student presses
// Run. Renew the one-minute spare only on activity, never on a background timer.
export function usePythonWarmup(language: string, draft: string) {
  const refresh = useRef<(() => void) | undefined>(undefined);
  useEffect(() => {
    if (language !== "python" || !browserCompilerEnabled(language)) return;
    let pending: AbortController | undefined;
    let renewAt = 0;
    const prime = () => {
      if (pending || performance.now() < renewAt || !canBackgroundCompile()) return;
      const controller = new AbortController();
      pending = controller;
      renewAt = performance.now() + 30_000;
      void Promise.resolve(prepareBrowserRuntime("python", controller.signal))
        .catch(() => { /* Run can initialize its own worker. */ })
        .finally(() => { if (pending === controller) pending = undefined; });
    };
    const onVisibility = () => {
      if (document.hidden) {
        pending?.abort();
        pending = undefined;
        renewAt = 0;
      } else prime();
    };
    refresh.current = prime;
    prime();
    document.addEventListener("visibilitychange",onVisibility);
    return () => {
      document.removeEventListener("visibilitychange",onVisibility);
      pending?.abort();
      refresh.current = undefined;
    };
  }, [language]);
  useEffect(() => { refresh.current?.(); }, [draft]);
}
