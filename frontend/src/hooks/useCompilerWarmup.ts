import { useEffect } from "react";
import { browserCompilerEnabled, prepareBrowserRuntime } from "../services/browserCompiler";

// Explicitly opening a coding workspace is intent to run code. Start its
// selected language immediately; do not download every language on app load.
export function useCompilerWarmup(language: string) {
  useEffect(() => {
    if (!browserCompilerEnabled(language)) return;
    const controller = new AbortController();
    let started = false;
    const start = () => {
      if (started || document.hidden || navigator.onLine === false) return;
      started = true;
      void prepareBrowserRuntime(language, controller.signal, undefined, true).catch(() => {});
    };
    start();
    document.addEventListener("visibilitychange", start);
    window.addEventListener("online", start);
    return () => {
      document.removeEventListener("visibilitychange", start);
      window.removeEventListener("online", start);
      controller.abort();
    };
  }, [language]);
}
