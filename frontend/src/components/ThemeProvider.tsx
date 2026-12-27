import { useEffect } from "react";
import {
  DEFAULT_THEME,
  getThemeVars,
  normalizeThemeMode,
  useThemeStore,
} from "../store/themeStore";

export function prefersReducedMotion(): boolean {
  return typeof window !== "undefined" &&
    typeof window.matchMedia === "function" &&
    window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}

export function applyThemeToDocument(mode: unknown): string {
  if (typeof document === "undefined") return normalizeThemeMode(mode);

  const root = document.documentElement;
  const resolved = normalizeThemeMode(mode);
  const vars = getThemeVars(resolved);
  const reducedMotion = prefersReducedMotion();

  // Learner surfaces are light; dark editor tokens remain explicit and fixed.
  root.classList.remove("dark");
  root.setAttribute("data-theme", resolved);
  root.setAttribute("data-color-mode", "light");
  root.setAttribute("data-motion", reducedMotion ? "reduced" : "full");
  root.style.colorScheme = "light";
  Object.entries(vars).forEach(([key, value]) => root.style.setProperty(key, value));
  root.style.setProperty("--bc-motion-duration", reducedMotion ? "0ms" : "150ms");

  return resolved;
}

export function ThemeProvider({ children }: { children: React.ReactNode }) {
  const mode = useThemeStore((state) => state.mode);

  useEffect(() => {
    applyThemeToDocument(mode || DEFAULT_THEME);

    if (typeof window === "undefined" || typeof window.matchMedia !== "function") return;
    const media = window.matchMedia("(prefers-reduced-motion: reduce)");
    const onMotionChange = () => applyThemeToDocument(mode);
    media.addEventListener?.("change", onMotionChange);
    return () => media.removeEventListener?.("change", onMotionChange);
  }, [mode]);

  return <>{children}</>;
}
