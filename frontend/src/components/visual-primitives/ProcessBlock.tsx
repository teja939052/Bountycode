import { forwardRef } from "react";
import { motion } from "framer-motion";

export interface ProcessBlockProps {
  id: string;
  burstTime: number;
  remainingTime: number;
  state: "new" | "ready" | "running" | "waiting" | "terminated";
  timeQuantum?: number;
  widthPerUnit: number;
  onClick?: () => void;
}

const stateStyles: Record<string, string> = {
  new: "bg-surface-2 border-border text-text-muted",
  ready: "bg-amber-500/20 border-amber-400 text-amber-800",
  running: "bg-primary/20 border-primary text-primary",
  waiting: "bg-rose-500/20 border-rose-400 text-rose-800",
  terminated: "bg-emerald-500/20 border-emerald-400 text-emerald-800",
};

const ProcessBlock = forwardRef<HTMLDivElement, ProcessBlockProps>(
  ({ id, burstTime, remainingTime, state, timeQuantum, widthPerUnit = 20, onClick, ...props }, ref) => {
    const pct = (remainingTime / burstTime) * 100;
    const totalWidth = burstTime * widthPerUnit;
    return (
      <motion.div
        ref={ref}
        data-testid="process-block"
        data-id={id}
        data-state={state}
        className={[
          "relative flex flex-col items-center gap-1 rounded-lg border px-2 py-2 text-[10px] font-mono transition-all duration-300 cursor-pointer",
          stateStyles[state],
        ].join(" ").trim()}
        style={{ width: totalWidth }}
        onClick={onClick}
        {...props}
      >
        <div className="flex items-center justify-between w-full text-text-primary font-bold">
          <span>{id}</span>
          <span>{remainingTime}</span>
        </div>
        <div className="w-full h-1.5 rounded-full border border-border bg-white/40 overflow-hidden">
          <motion.div
            className="h-full rounded-full transition-all duration-500 ease-out"
            style={{ width: `${pct}%`, backgroundColor: "currentColor" }}
            animate={{ width: [`0%`, `${pct}%`] }}
          />
        </div>
        {timeQuantum != null && (
          <span className="text-[9px] text-text-muted">q={timeQuantum}</span>
        )}
      </motion.div>
    );
  }
);

ProcessBlock.displayName = "ProcessBlock";
export default ProcessBlock;
