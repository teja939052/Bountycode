import { forwardRef, useMemo } from "react";
import { motion } from "framer-motion";

/**
 * EquationBalance — graphical primitive.
 *
 * A balanced-equation / proportion visualization showing two sides of an
 * equation with a value indicator. The beam tilts toward the heavier side and
 * sits level when both sides are equal, so the visual state always reflects the
 * actual math rather than a decorative approximation.
 *
 * Used by: MathLab (percentages, ratios, profit/loss, interest, averages, ...)
 */
export interface EquationBalanceProps {
  /** Numeric value on the left side. */
  leftValue: number;
  /** Numeric value on the right side. */
  rightValue: number;
  /** Accessible label for the left side. */
  leftLabel: string;
  /** Accessible label for the right side. */
  rightLabel: string;
  /** Optional heading shown above the balance. */
  title?: string;
  /** When true the beam is forced level regardless of values. */
  forceLevel?: boolean;
  /** Additional CSS classes. */
  className?: string;
}

const MAX_TILT_DEG = 16;

/**
 * Beam tilt in degrees. Positive tilts the left side down (left heavier).
 * Capped so extreme ratios never flip the beam past a readable angle.
 */
function beamTilt(leftValue: number, rightValue: number): number {
  const total = Math.abs(leftValue) + Math.abs(rightValue);
  if (total === 0) return 0;
  const diff = leftValue - rightValue;
  const raw = (diff / total) * MAX_TILT_DEG;
  return Math.max(-MAX_TILT_DEG, Math.min(MAX_TILT_DEG, raw));
}

const EquationBalance = forwardRef<HTMLDivElement, EquationBalanceProps>(
  (
    {
      leftValue,
      rightValue,
      leftLabel,
      rightLabel,
      title,
      forceLevel = false,
      className = "",
      ...props
    },
    ref,
  ) => {
    const tilt = useMemo(() => (forceLevel ? 0 : beamTilt(leftValue, rightValue)), [
      leftValue,
      rightValue,
      forceLevel,
    ]);
    const balanced = Math.abs(leftValue - rightValue) < 1e-6;

    return (
      <motion.div
        ref={ref}
        data-testid="equation-balance"
        aria-label={`${leftLabel} ${leftValue}, ${rightLabel} ${rightValue}, ${
          balanced ? "balanced" : leftValue > rightValue ? "left heavier" : "right heavier"
        }`}
        className={`flex flex-col items-center gap-4 ${className}`}
        {...props}
      >
        {title && (
          <span className="text-[11px] font-bold text-text-muted uppercase tracking-wider">
            {title}
          </span>
        )}
        <div className="relative w-full max-w-md h-36 flex items-end justify-center">
          {/* Fulcrum */}
          <div className="absolute -bottom-2 left-1/2 -translate-x-1/2 z-10">
            <motion.div
              animate={{ scale: balanced ? [1, 1.15, 1] : 1 }}
              transition={{ duration: 0.6 }}
              className="w-0 h-0 border-l-4 border-r-4 border-t-transparent border-b-emerald-500"
            />
          </div>
          {/* Beam + pans group, rotates around the fulcrum centre */}
<motion.div
             className="relative flex items-end justify-between w-full"
             animate={{ rotate: tilt }}
             style={{ transformOrigin: "center" }}
             transition={{ type: "spring", stiffness: 220, damping: 22 }}
           >
             <Pan side="left" value={leftValue} label={leftLabel} balanced={balanced} heavier={leftValue > rightValue} />
             <Beam />
             <Pan side="right" value={rightValue} label={rightLabel} balanced={balanced} heavier={rightValue > leftValue} />
           </motion.div>
         </div>
         <div className="flex items-center gap-2 text-[11px] font-mono">
          <span
            className={`w-8 text-center rounded ${
              balanced ? "bg-emerald-500/10 text-emerald-700 border border-emerald-500/30" : "bg-white border border-border text-text-muted"
            }`}
          >
            {balanced ? "Balanced" : "Out of balance"}
          </span>
          <span className="text-text-secondary">
            Δ {Math.abs(leftValue - rightValue).toFixed(2)}
          </span>
        </div>
      </motion.div>
    );
  }
);

EquationBalance.displayName = "EquationBalance";
export default EquationBalance;

/**
 * One pan of the balance: hangs from a beam end and shows label + value.
 */
function Pan({
  side,
  value,
  label,
  balanced,
  heavier,
}: {
  side: "left" | "right";
  value: number;
  label: string;
  balanced: boolean;
  heavier: boolean;
}) {
  const panTilt = side === "left" ? -5 : 5;
  return (
    <motion.div
      key={side}
      className="flex flex-col items-center gap-1 w-32"
      animate={{ rotate: balanced ? 0 : panTilt }}
      transition={{ type: "spring", stiffness: 220, damping: 22 }}
    >
      <div className="w-10 h-10 rounded-full border border-border bg-white flex items-center justify-center shadow-sm">
        <span className="text-xs font-bold text-text-primary">{label.charAt(0)}</span>
      </div>
      <div className="text-[10px] text-text-muted text-center leading-tight">{label}</div>
      <div
        className={`text-lg font-mono font-bold ${
          heavier
            ? "text-rose-600"
            : balanced
            ? "text-emerald-600"
            : "text-text-primary"
        }`}
      >
        {Number.isFinite(value) ? value.toLocaleString(undefined, { maximumFractionDigits: 2 }) : "—"}
      </div>
    </motion.div>
  );
}

/**
 * The balance beam: a thin line between the two pans.
 */
function Beam() {
  return (
    <div className="relative w-full h-[2px] flex items-center">
      <div className="absolute left-0 right-0 top-1/2 h-[2px] bg-gradient-to-r from-primary via-surface-2 to-primary" />
      <div className="w-3 h-3 rounded-full bg-primary shadow-[0_0_8px_rgba(59,130,246,0.6)]" />
    </div>
  );
}
