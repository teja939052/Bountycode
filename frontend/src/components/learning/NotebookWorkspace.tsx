import type { ReactNode } from "react";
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

type NotebookWorkspaceProps = {
  enabled?: boolean;
  title: string;
  beatIndex: number;
  concept: string;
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
  const evidence = [
    authoredVisual ? "Interactive visual authored" : null,
    authoredTrace ? "Runtime trace authored" : null,
  ].filter(Boolean) as string[];

  return (
    <section
      aria-label="Notebook learning workspace"
      data-reduced-motion={reducedMotion ? "true" : "false"}
      className="mb-6 overflow-hidden rounded-[1.75rem] border border-[#d9e5dc] bg-[#fffdf9] shadow-[0_12px_40px_rgba(35,59,45,0.08)]"
    >
      <header className="border-b border-[#e5ece6] bg-[#f8fbf7] px-4 py-4 sm:px-6">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <p className="text-[10px] font-mono font-bold uppercase tracking-[0.16em] text-[#17613d]">
              BountyForge notebook
            </p>
            <p className="mt-1 text-lg font-semibold text-[#21382b]">{title}</p>
            <p className="mt-1 max-w-2xl text-sm leading-6 text-[#52695a]">{concept}</p>
          </div>
          <div className="flex items-center gap-2 text-[11px] text-[#52695a]" aria-live="polite">
            <span className="rounded-full border border-[#c9dbce] bg-white px-2.5 py-1">
              {reducedMotion ? "Reduced motion" : "Motion supported"}
            </span>
            <span>{safeProgress}% complete</span>
          </div>
        </div>

        <div className="mt-4" role="progressbar" aria-label="Notebook progress" aria-valuemin={0} aria-valuemax={100} aria-valuenow={safeProgress}>
          <div className="h-1.5 overflow-hidden rounded-full bg-[#e0ebe2]">
            <div className="h-full rounded-full bg-[#41825d] motion-reduce:transition-none" style={{ width: `${safeProgress}%`, transition: reducedMotion ? "none" : "width 280ms ease" }} />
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
                        ? "border-[#41825d] bg-[#eaf5ec] text-[#17613d]"
                        : "border-[#d9e5dc] bg-white text-[#52695a] hover:border-[#9ab6a4] hover:bg-[#f3f8f4]"
                    }`}
                  >
                    <span className="block text-[10px] font-mono uppercase tracking-wider text-[#7a9080]">0{index + 1}</span>
                    {beat} stage
                  </button>
                </li>
              );
            })}
          </ol>
        </nav>

        <div className="mt-4 flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap gap-2" aria-label="Authored evidence">
            {evidence.length > 0 ? evidence.map((item) => (
              <span key={item} className="rounded-full border border-[#c9dbce] bg-white px-2.5 py-1 text-[11px] text-[#205039]">{item}</span>
            )) : (
              <span className="rounded-full border border-[#eadfca] bg-[#fffaf0] px-2.5 py-1 text-[11px] text-[#7a5b22]">Written model only</span>
            )}
          </div>
          <div className="flex gap-2">
            <button
              type="button"
              onClick={onReplay}
              className="min-h-10 rounded-lg border border-[#9ab6a4] bg-white px-3 text-xs font-semibold text-[#205039] hover:bg-[#f3f8f4] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#17613d]"
            >
              Replay
            </button>
            <button
              type="button"
              onClick={onReset}
              className="min-h-10 rounded-lg border border-[#d9e5dc] bg-transparent px-3 text-xs font-semibold text-[#52695a] hover:bg-white focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#17613d]"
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
