import { forwardRef } from "react";
import { motion } from "framer-motion";

export interface ProportionBarProps {
  value: number; // 0-100
  label: string;
  totalLabel?: string;
  tone?: "primary" | "success" | "warn" | "neutral";
}

const toneStyles: Record<string, string> = {
  primary: "bg-primary",
  success: "bg-emerald-500",
  warn: "bg-rose-500",
  neutral: "bg-surface-2",
};

const ProportionBar = forwardRef<HTMLDivElement, ProportionBarProps>(
  ({ value, label, totalLabel, tone = "primary", ...props }, ref) => {
    const clamped = Math.min(Math.max(value, 0), 100);
    return (
      <motion.div
        ref={ref}
        data-testid="proportion-bar"
        className="flex flex-col gap-2"
        {...props}
      >
        <div className="flex items-center justify-between text-[11px] font-mono text-text-muted">
          <span>{label}</span>
          <span>{clamped}%</span>
        </div>
        <div className="h-3 w-full rounded-full border border-border bg-white/50 overflow-hidden">
          <motion.div
            className="h-full rounded-full transition-all duration-500 ease-out"
            style={{ width: `${clamped}%`, backgroundColor: toneStyles[tone] }}
            animate={{ width: [`0%`, `${clamped}%`] }}
          />
        </div>
        {totalLabel && (
          <span className="text-[10px] text-text-muted">{totalLabel}</span>
        )}
      </motion.div>
    );
  }
);

ProportionBar.displayName = "ProportionBar";
export default ProportionBar;
