import { cleanup, render } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import {
  DEFAULT_THEME,
  getThemeVars,
  normalizeThemeMode,
  useThemeStore,
} from "../store/themeStore";
import { applyThemeToDocument, ThemeProvider } from "./ThemeProvider";

describe("learner theme system", () => {
  beforeEach(() => {
    useThemeStore.setState({ mode: DEFAULT_THEME });
    document.documentElement.className = "dark";
    document.documentElement.removeAttribute("data-theme");
    document.documentElement.removeAttribute("data-motion");
    vi.spyOn(window, "matchMedia").mockImplementation((query: string) => ({
      matches: false,
      media: query,
      onchange: null,
      addListener: vi.fn(),
      removeListener: vi.fn(),
      addEventListener: vi.fn(),
      removeEventListener: vi.fn(),
      dispatchEvent: vi.fn(),
    }));
  });

  afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
  });

  it("uses the approved orange palette by default", () => {
    expect(useThemeStore.getState().mode).toBe("orange");
    expect(getThemeVars()).toMatchObject({
      "--bc-canvas": "#FAF8F4",
      "--bc-workspace": "#FFFFFF",
      "--bc-ink": "#252B32",
      "--bc-border": "#DCE2E7",
      "--bc-brand": "#E87524",
      "--bc-mastery": "#267B52",
    });
  });

  it("applies an alternate light theme through the canonical provider", () => {
    useThemeStore.getState().setMode("ocean");
    render(
      <ThemeProvider>
        <span>learning</span>
      </ThemeProvider>,
    );

    expect(document.documentElement.dataset.theme).toBe("ocean");
    expect(document.documentElement.style.getPropertyValue("--bc-brand")).toBe("#2176AE");
    expect(document.documentElement.classList.contains("dark")).toBe(false);
  });

  it("falls back to orange for invalid theme ids", () => {
    expect(normalizeThemeMode("dark")).toBe("orange");
    useThemeStore.getState().setMode("not-a-theme");
    expect(useThemeStore.getState().mode).toBe("orange");
    expect(applyThemeToDocument("not-a-theme")).toBe("orange");
    expect(document.documentElement.dataset.theme).toBe("orange");
  });

  it("marks the document as reduced-motion when the preference is enabled", () => {
    vi.spyOn(window, "matchMedia").mockReturnValue({
      matches: true,
      media: "(prefers-reduced-motion: reduce)",
      onchange: null,
      addListener: vi.fn(),
      removeListener: vi.fn(),
      addEventListener: vi.fn(),
      removeEventListener: vi.fn(),
      dispatchEvent: vi.fn(),
    });

    applyThemeToDocument("orange");

    expect(document.documentElement.dataset.motion).toBe("reduced");
    expect(document.documentElement.style.getPropertyValue("--bc-motion-duration")).toBe("0ms");
  });
});
