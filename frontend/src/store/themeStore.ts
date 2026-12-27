import { create } from "zustand";
import { persist } from "zustand/middleware";

export const THEME_MODES = ["orange", "ocean", "forest", "plum"] as const;
export type ThemeMode = (typeof THEME_MODES)[number];

export const DEFAULT_THEME: ThemeMode = "orange";

export interface ThemeInfo {
  id: ThemeMode;
  name: string;
  description: string;
  preview: { from: string; to: string };
}

type ThemeTokens = Record<string, string>;

const theme = (tokens: {
  canvas: string;
  canvasRgb: string;
  workspace: string;
  workspaceRgb: string;
  mutedSurface: string;
  mutedSurfaceRgb: string;
  ink: string;
  inkRgb: string;
  inkSecondary: string;
  inkMuted: string;
  border: string;
  borderRgb: string;
  borderSoft: string;
  brand: string;
  brandRgb: string;
  brandHover: string;
  brandSoft: string;
  mastery: string;
  masteryRgb: string;
  masterySoft: string;
  warning: string;
  warningRgb: string;
  error: string;
  errorRgb: string;
  info: string;
  infoRgb: string;
}): ThemeTokens => ({
  "--bc-canvas": tokens.canvas,
  "--bc-canvas-rgb": tokens.canvasRgb,
  "--bc-workspace": tokens.workspace,
  "--bc-workspace-rgb": tokens.workspaceRgb,
  "--bc-surface-muted": tokens.mutedSurface,
  "--bc-surface-muted-rgb": tokens.mutedSurfaceRgb,
  "--bc-ink": tokens.ink,
  "--bc-ink-rgb": tokens.inkRgb,
  "--bc-ink-secondary": tokens.inkSecondary,
  "--bc-ink-muted": tokens.inkMuted,
  "--bc-border": tokens.border,
  "--bc-border-rgb": tokens.borderRgb,
  "--bc-border-soft": tokens.borderSoft,
  "--bc-brand": tokens.brand,
  "--bc-brand-rgb": tokens.brandRgb,
  "--bc-brand-hover": tokens.brandHover,
  "--bc-brand-soft": tokens.brandSoft,
  "--bc-mastery": tokens.mastery,
  "--bc-mastery-rgb": tokens.masteryRgb,
  "--bc-mastery-soft": tokens.masterySoft,
  "--bc-warning": tokens.warning,
  "--bc-warning-rgb": tokens.warningRgb,
  "--bc-error": tokens.error,
  "--bc-error-rgb": tokens.errorRgb,
  "--bc-info": tokens.info,
  "--bc-info-rgb": tokens.infoRgb,

  // Compiler/editor surfaces are intentionally dark in every learner theme.
  "--bc-editor-bg": "#111827",
  "--bc-editor-panel": "#1F2937",
  "--bc-editor-ink": "#F9FAFB",
  "--bc-editor-border": "#374151",
  "--bc-motion-duration": "150ms",
});

export const THEME_CSS_VARS: Record<ThemeMode, ThemeTokens> = {
  orange: theme({
    canvas: "#FAF8F4",
    canvasRgb: "250 248 244",
    workspace: "#FFFFFF",
    workspaceRgb: "255 255 255",
    mutedSurface: "#F4F0E8",
    mutedSurfaceRgb: "244 240 232",
    ink: "#252B32",
    inkRgb: "37 43 50",
    inkSecondary: "#4E5964",
    inkMuted: "#5B6873",
    border: "#DCE2E7",
    borderRgb: "220 226 231",
    borderSoft: "#E9EDF0",
    brand: "#B7470B",
    brandRgb: "183 71 11",
    brandHover: "#913B08",
    brandSoft: "rgb(183 71 11 / 0.12)",
    mastery: "#236F4A",
    masteryRgb: "35 111 74",
    masterySoft: "rgb(35 111 74 / 0.12)",
    warning: "#8A5A00",
    warningRgb: "138 90 0",
    error: "#B33F34",
    errorRgb: "179 63 52",
    info: "#1E6594",
    infoRgb: "30 101 148",
  }),
  ocean: theme({
    canvas: "#F3F8FC",
    canvasRgb: "243 248 252",
    workspace: "#FFFFFF",
    workspaceRgb: "255 255 255",
    mutedSurface: "#EAF3F8",
    mutedSurfaceRgb: "234 243 248",
    ink: "#1E3345",
    inkRgb: "30 51 69",
    inkSecondary: "#496477",
    inkMuted: "#5C707D",
    border: "#D4E2EC",
    borderRgb: "212 226 236",
    borderSoft: "#E5EFF5",
    brand: "#185D8E",
    brandRgb: "24 93 142",
    brandHover: "#124A72",
    brandSoft: "rgb(24 93 142 / 0.12)",
    mastery: "#236F4A",
    masteryRgb: "35 111 74",
    masterySoft: "rgb(35 111 74 / 0.12)",
    warning: "#8A5A00",
    warningRgb: "138 90 0",
    error: "#B33F34",
    errorRgb: "179 63 52",
    info: "#1E6594",
    infoRgb: "30 101 148",
  }),
  forest: theme({
    canvas: "#F3F8F4",
    canvasRgb: "243 248 244",
    workspace: "#FFFFFF",
    workspaceRgb: "255 255 255",
    mutedSurface: "#EAF3EC",
    mutedSurfaceRgb: "234 243 236",
    ink: "#23362A",
    inkRgb: "35 54 42",
    inkSecondary: "#4D6654",
    inkMuted: "#5F7266",
    border: "#D6E5D9",
    borderRgb: "214 229 217",
    borderSoft: "#E6F0E8",
    brand: "#246344",
    brandRgb: "36 99 68",
    brandHover: "#1C4E35",
    brandSoft: "rgb(36 99 68 / 0.12)",
    mastery: "#236F4A",
    masteryRgb: "35 111 74",
    masterySoft: "rgb(35 111 74 / 0.12)",
    warning: "#8A5A00",
    warningRgb: "138 90 0",
    error: "#B33F34",
    errorRgb: "179 63 52",
    info: "#1E6594",
    infoRgb: "30 101 148",
  }),
  plum: theme({
    canvas: "#FAF7FC",
    canvasRgb: "250 247 252",
    workspace: "#FFFFFF",
    workspaceRgb: "255 255 255",
    mutedSurface: "#F3ECF8",
    mutedSurfaceRgb: "243 236 248",
    ink: "#30283A",
    inkRgb: "48 40 58",
    inkSecondary: "#5B5066",
    inkMuted: "#6A6075",
    border: "#E5DBEE",
    borderRgb: "229 219 238",
    borderSoft: "#F0EAF5",
    brand: "#7B4BA2",
    brandRgb: "123 75 162",
    brandHover: "#633A84",
    brandSoft: "rgb(123 75 162 / 0.12)",
    mastery: "#236F4A",
    masteryRgb: "35 111 74",
    masterySoft: "rgb(35 111 74 / 0.12)",
    warning: "#8A5A00",
    warningRgb: "138 90 0",
    error: "#B33F34",
    errorRgb: "179 63 52",
    info: "#1E6594",
    infoRgb: "30 101 148",
  }),
};

export const THEME_INFO: ThemeInfo[] = [
  { id: "orange", name: "Orange", description: "Warm, focused and energetic.", preview: { from: "#E87524", to: "#FAF8F4" } },
  { id: "ocean", name: "Ocean", description: "Cool, calm and clear.", preview: { from: "#2176AE", to: "#F3F8FC" } },
  { id: "forest", name: "Forest", description: "Grounded, steady and fresh.", preview: { from: "#2F7D57", to: "#F3F8F4" } },
  { id: "plum", name: "Plum", description: "Quiet, thoughtful and warm.", preview: { from: "#7B4BA2", to: "#FAF7FC" } },
];

export function normalizeThemeMode(value: unknown): ThemeMode {
  return typeof value === "string" && (THEME_MODES as readonly string[]).includes(value)
    ? (value as ThemeMode)
    : DEFAULT_THEME;
}

export function getThemeVars(mode?: unknown): ThemeTokens {
  return THEME_CSS_VARS[normalizeThemeMode(mode)];
}

interface ThemeState {
  mode: ThemeMode;
  setMode: (mode: unknown) => void;
  toggleMode: (mode: unknown) => void;
}

export const useThemeStore = create<ThemeState>()(
  persist(
    (set) => ({
      mode: DEFAULT_THEME,
      setMode: (mode) => set({ mode: normalizeThemeMode(mode) }),
      toggleMode: (mode) =>
        set((state) => {
          const next = normalizeThemeMode(mode);
          return { mode: state.mode === next ? DEFAULT_THEME : next };
        }),
    }),
    {
      name: "bountycode-theme-v2",
      partialize: (state) => ({ mode: state.mode }),
      merge: (persisted, current) => ({
        ...current,
        mode: normalizeThemeMode((persisted as { mode?: unknown } | undefined)?.mode),
      }),
    },
  ),
);
