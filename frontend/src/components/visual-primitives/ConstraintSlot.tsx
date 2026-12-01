import { forwardRef, useMemo } from "react";
import { motion } from "framer-motion";

/**
 * ConstraintSlot — graphical primitive.
 *
 * A single slot in a constraint arrangement. It shows the assigned entity, its
 * position, and the satisfied / violated / empty state so students can read the
 * logical state of the arrangement at a glance without colour alone.
 */
export interface ConstraintSlotProps {
  /** Position index in the arrangement (e.g. 0, 1, 2). */
  position: number;
  /** Entity currently placed in this slot, or null when empty. */
  entity: string | null;
  /** Whether the constraints touching this slot are currently satisfied. */
  satisfied?: boolean;
  /** Whether the constraints touching this slot are currently violated. */
  violated?: boolean;
  /** Whether this slot is the active selection target. */
  highlighted?: boolean;
  /** Click handler — receives the slot position. */
  onClick?: (position: number) => void;
  /** Additional CSS classes. */
  className?: string;
}

const ConstraintSlot = forwardRef<HTMLDivElement, ConstraintSlotProps>(
  (
    {
      position,
      entity,
      satisfied = false,
      violated = false,
      highlighted = false,
      onClick,
      className = "",
      ...props
    },
    ref,
  ) => {
    const state = useMemo(() => {
      if (violated) return "violated";
      if (satisfied) return "satisfied";
      if (entity !== null) return "filled";
      return "empty";
    }, [entity, satisfied, violated]);

    const styles = {
      empty: { bg: "bg-white", border: "border-slate-200", text: "text-text-muted", ring: "ring-offset-0" },
      filled: { bg: "bg-primary/10", border: "border-primary/30", text: "text-primary", ring: "ring-1 ring-primary" },
      satisfied: { bg: "bg-emerald-50/60", border: "border-emerald-300", text: "text-emerald-700", ring: "ring-2 ring-emerald-500" },
      violated: { bg: "bg-rose-50/60", border: "border-rose-300", text: "text-rose-700", ring: "ring-2 ring-rose-500" },
    }[state];

    const isInteractive = state === "empty" || state === "filled";

    return (
      <motion.div
        ref={ref}
        data-testid="constraint-slot"
        aria-label={
          entity === null
            ? `Position ${position}, empty`
            : `Position ${position}, entity ${entity}, ${state}`
        }
        aria-checked={state === "satisfied" ? true : state === "violated" ? false : undefined}
        className={`flex flex-col items-center justify-center gap-2 cursor-pointer rounded-xl border p-3 transition-colors duration-200 min-h-32 ${className} ${styles.bg} ${styles.border} ${styles.text} ${styles.ring}`}
        style={{ cursor: onClick ? "pointer" : "default" }}
        onClick={() => onClick && isInteractive ? onClick(position) : undefined}
        {...props}
      >
        <span className="text-[10px] font-mono text-text-muted">
          Pos {position}
        </span>
        {entity !== null ? (
          <motion.span
            animate={{ scale: state === "satisfied" ? [1, 1.12, 1] : 1 }}
            transition={{ duration: 0.2 }}
            className={`text-xl font-mono font-bold ${state === "violated" ? "text-rose-600" : ""} opacity-90`}
          >
            {entity}
          </motion.span>
        ) : (
          <span className="text-xs text-text-muted">Empty</span>
        )}
        <span
          className={`text-[10px] font-semibold uppercase tracking-wider px-2 py-0.5 rounded ${
            state === "satisfied"
              ? "bg-emerald-100 text-emerald-700 border border-emerald-200"
              : state === "violated"
              ? "bg-rose-100 text-rose-700 border border-rose-200"
              : "bg-surface-2 text-text-muted border border-surface-2"
          }`}
        >
          {state === "satisfied" ? "satisfied" : state === "violated" ? "violated" : state === "filled" ? "filled" : "empty"}
        </span>
      </motion.div>
    );
  },
);

ConstraintSlot.displayName = "ConstraintSlot";
export default ConstraintSlot;
