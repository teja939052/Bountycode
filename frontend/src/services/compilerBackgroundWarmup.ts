// Connect early without downloading four language runtimes on the dashboard.
// Opening a coding workspace starts the actual selected-language preparation.
export function scheduleCompilerBackgroundWarmup() {
  if (typeof document === "undefined" || typeof location === "undefined") return;
  if (import.meta.env.VITE_BROWSER_COMPILER_ENABLED !== "true") return;
  const raw = import.meta.env.VITE_BROWSER_COMPILER_FULL_ORIGIN || import.meta.env.VITE_BROWSER_COMPILER_ORIGIN;
  if (!raw || navigator.onLine === false) return;
  try {
    const url = new URL(raw);
    if (url.protocol !== "https:" || url.origin === location.origin || url.username || url.password || url.pathname !== "/" || url.search || url.hash) return;
    if (Array.from(document.querySelectorAll<HTMLLinkElement>('link[rel="preconnect"]')).some(link => link.href === url.href)) return;
    const connection = document.createElement("link");
    connection.rel = "preconnect";
    connection.href = url.origin;
    connection.crossOrigin = "anonymous";
    document.head.appendChild(connection);
  } catch { /* An invalid deployment setting must not block the app. */ }
}
