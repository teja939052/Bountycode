import type { ReactNode, CSSProperties } from "react";
import useReducedMotion from "../../hooks/useReducedMotion";

export const NOTEBOOK_BEATS = [
  "Feel",
  "Discover",
  "Predict",
  "Build",
  "Break",
  "Transfer",
  "Return",
] as const;

const PALETTES = {
  java: { ink: "#7c2d12", accent: "#c2410c", tint: "#fff1e8", border: "#f1c9b2", surface: "#fff8f2" },
  python: { ink: "#1e3a8a", accent: "#2563eb", tint: "#eaf1ff", border: "#c7d9f8", surface: "#f7faff" },
  memory: { ink: "#4338ca", accent: "#4f46e5", tint: "#eeecff", border: "#d8d3fc", surface: "#faf9ff" },
  algorithms: { ink: "#115e59", accent: "#0f766e", tint: "#e6f7f3", border: "#bde6dc", surface: "#f4fdfa" },
  data: { ink: "#6b21a8", accent: "#9333ea", tint: "#f5eaff", border: "#e4cff6", surface: "#fcf8ff" },
  systems: { ink: "#334155", accent: "#475569", tint: "#edf2f7", border: "#cbd5e1", surface: "#f8fafc" },
  aptitude: { ink: "#854d0e", accent: "#a16207", tint: "#fff5d8", border: "#eedfa9", surface: "#fffcf3" },
  language: { ink: "#9d174d", accent: "#be185d", tint: "#fce7f3", border: "#f4c7dd", surface: "#fff7fb" },
  general: { ink: "#17613d", accent: "#41825d", tint: "#eaf5ec", border: "#c9dbce", surface: "#f8fbf7" },
} as const;

export function resolveNotebookPalette(topic: string) {
  const key = topic.toLowerCase();
  if (/pointer|memory|reference|aliasing|heap|stack frame/.test(key)) return PALETTES.memory;
  if (/dsa|array|graph|tree|sort|search|algorithm|dynamic programming|recursion|stack|queue/.test(key)) return PALETTES.algorithms;
  if (/sql|dbms|database|relation|query/.test(key)) return PALETTES.data;
  if (/operating system|network|dns|cpu|scheduling|concurrency|computer architecture/.test(key)) return PALETTES.systems;
  if (/aptitude|quant|probability|percentage|ratio|arithmetic|logical|reasoning/.test(key)) return PALETTES.aptitude;
  if (/verbal|english|grammar|interview|communication/.test(key)) return PALETTES.language;
  if (/\b(java|jvm)\b/.test(key)) return PALETTES.java;
  if (/\bpython\b/.test(key)) return PALETTES.python;
  if (/\bcpp\b|\bc\+\+|\bc language\b/.test(key)) return PALETTES.memory;
  return PALETTES.general;
}

const BEAT_TASKS = [
  "Connect to a familiar situation",
  "Explore the underlying state",
  "Commit to a prediction",
  "Construct a working solution",
  "Find and repair a misconception",
  "Apply the idea to a new case",
  "Retrieve the idea independently",
] as const;

type NotebookWorkspaceProps = {
  enabled?: boolean;
  title: string;
  beatIndex: number;
  concept: string;
  topicId?: string;
  progress: number;
  authoredVisual?: boolean;
  authoredTrace?: boolean;
  onBeatSelect?: (index: number) => void;
  onReset?: () => void;
  onReplay?: () => void;
  children: ReactNode;
};

function clampProgress(value: number) {
  return Math.max(0, Math.min(100, Math.round(value)));
}

export default function NotebookWorkspace({
  enabled = true,
  title,
  beatIndex,
  concept,
  topicId,
  progress,
  authoredVisual = false,
  authoredTrace = false,
  onBeatSelect,
  onReset,
  onReplay,
  children,
}: NotebookWorkspaceProps) {
  const reducedMotion = useReducedMotion();
  if (!enabled) return <>{children}</>;
  const safeBeatIndex = Math.max(0, Math.min(NOTEBOOK_BEATS.length - 1, beatIndex));
  const safeProgress = clampProgress(progress);
  const palette = resolveNotebookPalette([topicId, title, concept].filter(Boolean).join(" "));
  const theme = { "--nb-ink": palette.ink, "--nb-accent": palette.accent, "--nb-tint": palette.tint, "--nb-border": palette.border, "--nb-surface": palette.surface } as CSSProperties;
  const evidence = [
    authoredVisual ? "Interactive visual authored" : null,
    authoredTrace ? "Runtime trace authored" : null,
  ].filter(Boolean) as string[];

  return (
    <section
      aria-label="Notebook learning workspace"
      style={theme}
      data-reduced-motion={reducedMotion ? "true" : "false"}
      className="mb-6 overflow-hidden rounded-[1.75rem] border border-[var(--nb-border)] bg-[#fffdf9] shadow-[0_12px_40px_rgba(35,59,45,0.08)]"
    >
      <header className="border-b border-[var(--nb-border)] bg-[var(--nb-surface)] px-4 py-4 sm:px-6">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <p className="text-[10px] font-mono font-bold uppercase tracking-[0.16em] text-[var(--nb-ink)]">
              BountyForge notebook
            </p>
            <p className="mt-1 text-lg font-semibold text-[var(--nb-ink)]">{title}</p>
            <p className="mt-1 max-w-2xl text-sm leading-6 text-slate-700">{concept}</p>
            <p className="mt-1 text-xs font-medium text-[var(--nb-ink)]">{BEAT_TASKS[safeBeatIndex]}</p>
          </div>
          <div className="flex items-center gap-2 text-[11px] text-slate-700" aria-live="polite">
            <span>{safeProgress}% complete</span>
          </div>
        </div>

        <div className="mt-4" role="progressbar" aria-label="Notebook progress" aria-valuemin={0} aria-valuemax={100} aria-valuenow={safeProgress}>
          <div className="h-1.5 overflow-hidden rounded-full bg-[var(--nb-tint)]">
            <div className="h-full rounded-full bg-[var(--nb-accent)] motion-reduce:transition-none" style={{ width: `${safeProgress}%`, transition: reducedMotion ? "none" : "width 280ms ease" }} />
          </div>
        </div>

        <nav className="mt-4" aria-label="Notebook lesson beats">
          <ol className="grid grid-cols-4 gap-2 sm:grid-cols-7">
            {NOTEBOOK_BEATS.map((beat, index) => {
              const current = index === safeBeatIndex;
              return (
                <li key={beat}>
                  <button
                    type="button"
                    aria-current={current ? "step" : undefined}
                    aria-label={`${beat} beat${current ? ", current" : ""}`}
                    aria-pressed={current}
                    onClick={() => onBeatSelect?.(index)}
                    className={`min-h-10 w-full rounded-xl border px-2 py-2 text-left text-xs font-semibold transition-colors motion-reduce:transition-none ${
                      current
                        ? "border-[var(--nb-accent)] bg-[var(--nb-tint)] text-[var(--nb-ink)]"
                        : "border-[var(--nb-border)] bg-white text-slate-700 hover:border-[var(--nb-accent)] hover:bg-[var(--nb-tint)]"
                    }`}
                  >
                    {beat}
                  </button>
                </li>
              );
            })}
          </ol>
        </nav>

        <div className="mt-4 flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap gap-2" aria-label="Authored evidence">
            {evidence.length > 0 ? evidence.map((item) => (
              <span key={item} className="rounded-full border border-[var(--nb-border)] bg-white px-2.5 py-1 text-[11px] text-[var(--nb-ink)]">{item}</span>
            )) : (
              <span className="rounded-full border border-[#eadfca] bg-[#fffaf0] px-2.5 py-1 text-[11px] text-[#7a5b22]">Written model only</span>
            )}
          </div>
          <div className="flex gap-2">
            <button
              type="button"
              onClick={onReplay}
              className="min-h-10 rounded-lg border border-[var(--nb-border)] bg-white px-3 text-xs font-semibold text-[var(--nb-ink)] hover:bg-[var(--nb-tint)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--nb-ink)]"
            >
              Replay
            </button>
            <button
              type="button"
              onClick={onReset}
              className="min-h-10 rounded-lg border border-[var(--nb-border)] bg-transparent px-3 text-xs font-semibold text-slate-700 hover:bg-white focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--nb-ink)]"
            >
              Reset
            </button>
          </div>
        </div>
      </header>

      <div className="bg-white p-3 sm:p-5" data-notebook-content="true">
        {children}
      </div>
    </section>
  );
}
