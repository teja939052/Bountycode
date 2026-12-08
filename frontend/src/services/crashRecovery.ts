/** Keep recovery independent of React, routing, authentication and APIs. */
export function openCrashArcade(errorId?: string): void {
  if (/^\/crash(?:\/|$|\.html)/.test(window.location.pathname)) return;
  try {
    sessionStorage.setItem("bc.crash.return", (/^\/(?:reset-password|login|register|forgot-password)(?:\/|$)/.test(window.location.pathname) ? "/login" : window.location.pathname));
    if (errorId && /^[a-zA-Z0-9-]{1,80}$/.test(errorId)) {
      sessionStorage.setItem("bc.crash.ref", errorId);
    } else {
      sessionStorage.removeItem("bc.crash.ref");
    }
  } catch {
    // Private browsing/storage denial must never prevent recovery.
  }
  window.location.replace("/crash/");
}
