import { forwardRef } from "react";
import { motion } from "framer-motion";

export interface NumberLineProps {
  min: number;
  max: number;
  value: number;
  step?: number;
  label?: string;
  tone?: string;
}

const NumberLine = forwardRef<HTMLDivElement, NumberLineProps>(
  ({ min, max, value, step = 1, label, tone, ...props }, ref) => {
    const clamped = Math.min(Math.max(value, min), max);
    const pct = ((clamped - min) / (max - min)) * 100;
    const tickCount = Math.floor((max - min) / step) + 1;
    const ticks = Array.from({ length: tickCount }, (_, i) => min + i * step);
    return (
      <motion.div
        ref={ref}
        data-testid="number-line"
        className="w-full h-12 flex items-end gap-1"
        {...props}
      >
        <div className="relative flex-1 h-6 border-t border-border">
          <motion.div
            className="absolute h-full w-[3px] bg-primary rounded-full"
            animate={{ width: [`0%`, `${pct}%`] }}
            transition={{ type: "spring", stiffness: 300, damping: 25 }}
            style={{ left: "0%" }}
          />
          {ticks.map((t) => {
            const tpct = ((t - min) / (max - min)) * 100;
            const active = t === clamped;
            return (
              <motion.div
                key={t}
                className="absolute -top-4 w-1 h-4 border border-border rounded-t"
                animate={{ scale: [1, active ? 1.4 : 1, 1] }}
                transition={{ duration: 0.2 }}
                style={{ left: `${tpct}%` }}
                style={{ backgroundColor: active ? "currentColor" : "transparent" }}
              >
                <span
                  className="absolute -top-10 left-1/2 -translate-x-1/2 text-[10px] font-mono text-text-muted"
                  style={{ color: active ? "currentColor" : "inherit" }}
                >
                  {t}
                </span>
              </motion.div>
            );
          })}
        </div>
        {label && (
          <span className="text-[11px] font-mono text-text-muted">{label}</span>
        )}
      </motion.div>
    );
  }
);

NumberLine.displayName = "NumberLine";
export default NumberLine;
