import React from "react";
import ReactDOM from "react-dom/client";
import "./index.css";
import "./styles/candy.css";
import { registerServiceWorker } from "./pwa";
import { installGlobalErrorTracker } from "./services/errorTracker";
import { initSentry } from "./observability/sentry";
import { openCrashArcade } from "./services/crashRecovery";
import ErrorBoundary from "./components/ErrorBoundary";

function renderBootShell(rootEl: HTMLElement) {
  rootEl.innerHTML = `
    <div style="min-height:100vh;display:flex;align-items:center;justify-content:center;background:#F7FAF7;color:#17211B;font-family:system-ui,sans-serif;padding:24px;">
      <div style="max-width:32rem;text-align:center;">
        <div style="margin:0 auto 16px;height:56px;width:56px;border-radius:9999px;border:4px solid rgba(34,197,94,0.2);border-top-color:#22C55E;animation:spin 1s linear infinite;"></div>
        <h1 style="margin:0 0 8px;font-size:1.5rem;line-height:2rem;">Loading BountyCode</h1>
        <p style="margin:0;color:#68736B;">Preparing the app shell and safety rails...</p>
      </div>
    </div>
  `;
}

function renderFatalBootError(rootEl: HTMLElement) {
  rootEl.replaceChildren();
  const link = document.createElement("a");
  link.href = "/crash/";
  link.textContent = "BountyCode could not start. Open the recovery arcade.";
  rootEl.appendChild(link);
  openCrashArcade();
}

async function bootstrap() {
  const rootEl = document.getElementById("root");
  if (!rootEl) {
    throw new Error("Root element '#root' was not found.");
  }

  renderBootShell(rootEl);
  const root = ReactDOM.createRoot(rootEl);

  try {
    installGlobalErrorTracker();
  } catch (error) {
    console.error("Global error tracker failed to install:", error);
  }

  try {
    initSentry();
  } catch (error) {
    console.error("Sentry failed to initialize:", error);
  }

  try {
    registerServiceWorker();
  } catch (error) {
    console.error("Service worker registration failed:", error);
  }

  try {
    const [{ default: App }, queryProviderModule] = await Promise.all([
      import("./App"),
      import("./providers/QueryProvider"),
    ]);

    const QueryProvider = queryProviderModule.QueryProvider;

    let PwaInstallPrompt: React.ComponentType | null = null;
    try {
      const pwaModule = await import("./components/PwaInstallPrompt");
      PwaInstallPrompt = pwaModule.default;
    } catch (error) {
      console.warn("PWA install prompt unavailable:", error);
    }

    let DebugPanel: React.ComponentType | null = null;
    if (import.meta.env.DEV) {
      try {
        const debugModule = await import("./components/DebugPanel");
        DebugPanel = debugModule.default;
      } catch (error) {
        console.warn("Debug panel unavailable:", error);
      }
    }

    root.render(
      <React.StrictMode>
        <ErrorBoundary>
          <QueryProvider>
            <App />
          </QueryProvider>
          {DebugPanel ? <DebugPanel /> : null}
          {PwaInstallPrompt ? <PwaInstallPrompt /> : null}
        </ErrorBoundary>
      </React.StrictMode>
    );
  } catch (error) {
    console.error("Frontend bootstrap failed:", error);
    renderFatalBootError(rootEl);
  }
}

/**
 * Pause all CSS animations when the tab is hidden.
 * Toggles `data-visible` on <html> so CSS can target `.sakura-petal` etc.
 * Pure DOM — no React, no rAF, no re-renders.
 */
function applyVisibilityPause() {
  const cls = "page-hidden";
  const set = () => {
    document.documentElement.classList.toggle(cls, document.hidden);
  };
  document.addEventListener("visibilitychange", set, { passive: true });
  set(); // set initial state
}
applyVisibilityPause();

void bootstrap().catch((error) => {
  console.error("Bootstrap failed:", error);
  openCrashArcade();
});
