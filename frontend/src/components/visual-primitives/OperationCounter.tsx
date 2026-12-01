import { forwardRef } from "react";
import { motion } from "framer-motion";

export interface OperationCounterProps {
  label: string;
  value: number;
  tone?: "neutral" | "success" | "warn";
}

const toneStyles: Record<string, string> = {
  neutral: "text-text-secondary",
  success: "text-emerald-600",
  warn: "text-rose-600",
};

const OperationCounter = forwardRef<HTMLDivElement, OperationCounterProps>(
  ({ label, value, tone = "neutral", ...props }, ref) => {
    return (
      <motion.div
        ref={ref}
        data-testid="operation-counter"
        animate={{ opacity: [0, 1], y: [10, 0] }}
        transition={{ duration: 0.2 }}
        className={[
          "flex items-center gap-2 px-3 py-1.5 rounded-lg border border-border bg-surface/50 text-[11px] font-mono font-bold",
          toneStyles[tone],
        ].join(" ").trim()}
        {...props}
      >
        <span className="text-text-muted">{label}</span>
        <span className="text-text-primary">{value}</span>
      </motion.div>
    );
  }
);

OperationCounter.displayName = "OperationCounter";
export default OperationCounter;
