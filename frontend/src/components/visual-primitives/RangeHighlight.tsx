import { forwardRef } from "react";
import { motion } from "framer-motion";

export interface RangeHighlightProps {
  className?: string;
  start: number;
  end: number; // inclusive
  label?: string;
  tone?: "compare" | "sorted" | "active" | "pivot";
}

const toneStyles: Record<string, string> = {
  compare: "bg-rose-500/15 border border-rose-400/40",
  sorted: "bg-emerald-500/15 border border-emerald-400/40",
  active: "bg-primary/15 border border-primary/40",
  pivot: "bg-amber-500/15 border border-amber-400/40",
};

const RangeHighlight = forwardRef<HTMLDivElement, RangeHighlightProps>(
  ({ start, end, label, tone = "compare", className, ...props }, ref) => {
    return (
      <motion.div
        ref={ref}
        data-testid="range-highlight"
        className={[
          "absolute top-0 bottom-0 rounded-lg pointer-events-none transition-all duration-300",
          toneStyles[tone], className || "",
        ].join(" ").trim()}
        style={{ left: `${start * 100}%`, width: `${(end - start + 1) * 100}%` }}
        {...props}
      >
        {label && (
          <span className="absolute -top-8 left-1/2 -translate-x-1/2 text-[10px] font-bold text-text-primary uppercase tracking-wider">
            {label}
          </span>
        )}
      </motion.div>
    );
  }
);

RangeHighlight.displayName = "RangeHighlight";
export default RangeHighlight;

export { RangeHighlight };
