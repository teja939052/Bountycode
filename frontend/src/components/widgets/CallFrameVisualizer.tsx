import { motion, useReducedMotion } from "framer-motion";
import { ArrowDownToLine, ArrowUpFromLine, Layers3 } from "lucide-react";
import { Card } from "@/components/design-system/Card";
import { StackFrame } from "@/components/visual-primitives";

type FrameValue = string | number | boolean | null | undefined;

export interface RuntimeCallFrame {
  frame_id?: string;
  function?: string;
  params?: Record<string, unknown>;
  locals?: Record<string, unknown>;
  return_address?: string | number | null;
  status?: string;
}
export interface CallFrameEvent {
  kind?: "method_entry" | "method_return" | string;
  function?: string;
  frame_id?: string;
  parameters?: Record<string, unknown>;
  return_value?: unknown;
  frame_removed?: boolean;
}

export interface CallFrameVisualizerProps {
  frames?: RuntimeCallFrame[];
  event?: CallFrameEvent | null;
  className?: string;
}

function displayValue(value: unknown): FrameValue {
  if (value === null || value === undefined || typeof value === "string" || typeof value === "number" || typeof value === "boolean") {
    return value as FrameValue;
  }
  return JSON.stringify(value);
}

function displayRecord(values: Record<string, unknown> | undefined): Record<string, FrameValue> {
  return Object.fromEntries(Object.entries(values ?? {}).map(([name, value]) => [name, displayValue(value)]));
}

/**
 * Renders only the current call stack returned by the deterministic lesson
 * runtime. It deliberately has no sample/default frames: an empty runtime
 * state is shown as empty rather than being presented as execution evidence.
 */
export default function CallFrameVisualizer({ frames = [], event = null, className }: CallFrameVisualizerProps) {
  const reduceMotion = useReducedMotion();
  const orderedFrames = [...frames].reverse();
  const returned = event?.kind === "method_return" && event.frame_removed;

  return (
    <Card tone="coding" interactive={false} className={["max-w-3xl mx-auto", className].filter(Boolean).join(" ")}>
      <div className="flex items-center justify-between border-b border-border bg-surface-elevated px-5 py-4">
        <div className="flex items-center gap-2">
          <Layers3 size={17} className="text-primary" aria-hidden="true" />
          <div>
            <h3 className="text-sm font-bold text-text-primary">Call frames</h3>
            <p className="text-xs text-text-muted">Current method stack from the lesson runtime</p>
          </div>
        </div>
        <span className="rounded-full border border-border bg-white px-2 py-1 text-[11px] font-mono text-text-muted" data-testid="call-frame-count">
          {frames.length} {frames.length === 1 ? "frame" : "frames"}
        </span>
      </div>

      <div className="p-5">
        {event?.kind === "method_entry" && (
          <div className="mb-4 flex items-start gap-2 rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-900" role="status" data-testid="method-entry-event">
            <ArrowDownToLine size={15} className="mt-0.5 shrink-0" aria-hidden="true" />
            <span>
              Entered <strong className="font-mono">{event.function || "method"}</strong>; parameters were bound in the new frame.
            </span>
          </div>
        )}

        {returned && (
          <motion.div
            initial={reduceMotion ? false : { opacity: 0, y: -4 }}
            animate={{ opacity: 1, y: 0 }}
            className="mb-4 flex items-start gap-2 rounded-lg border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs text-emerald-900"
            role="status"
            data-testid="frame-removal-event"
          >
            <ArrowUpFromLine size={15} className="mt-0.5 shrink-0" aria-hidden="true" />
            <span>
              <strong className="font-mono">{event.function || "method"}</strong> returned {displayValue(event.return_value) ?? "void"}; its frame was removed and control returned to the caller.
            </span>
          </motion.div>
        )}

        {orderedFrames.length > 0 ? (
          <div className="space-y-2" aria-label="Current call stack">
            {orderedFrames.map((frame, index) => (
              <StackFrame
                key={frame.frame_id || `${frame.function || "frame"}-${index}`}
                functionName={frame.function || "anonymous"}
                params={displayRecord(frame.params)}
                locals={displayRecord(frame.locals)}
                returnAddress={frame.return_address === null || frame.return_address === undefined ? undefined : String(frame.return_address)}
                active={index === 0 && frame.status !== "returned"}
                completed={frame.status === "returned"}
              />
            ))}
          </div>
        ) : (
          <div className="rounded-lg border border-dashed border-border bg-surface px-4 py-6 text-center text-xs text-text-muted" data-testid="call-frame-empty">
            No call-frame state has been emitted by the runtime yet.
          </div>
        )}
      </div>
    </Card>
  );
}
