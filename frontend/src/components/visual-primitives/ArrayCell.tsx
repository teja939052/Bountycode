import { forwardRef, type MouseEventHandler } from "react";
import { motion } from "framer-motion";

export interface ArrayCellProps {
  value: string | number;
  index: number;
  highlighted?: boolean;
  inRange?: boolean;
  compared?: boolean;
  sorted?: boolean;
  active?: boolean;
  width?: number;
  pivot?: boolean;
  onClick?: MouseEventHandler<HTMLDivElement>;
}

const ArrayCell = forwardRef<HTMLDivElement, ArrayCellProps>(
  ({ value, index, highlighted, inRange, compared, sorted, active, pivot, onClick, width = 60, ...props }, ref) => {
    const barHeight = Math.max(20, Math.min(200, Number(value) || 20));
    return (
      <motion.div
        ref={ref}
        data-testid="array-cell"
        data-index={String(index)}
        className={[
          "relative flex flex-col items-center gap-1 transition-all duration-300",
          highlighted ? "ring-2 ring-primary" : "",
           inRange ? "bg-primary/10" : "",
          compared ? "ring-2 ring-rose-500" : "",
          sorted ? "bg-emerald-500/20 border-emerald-400/40" : "bg-surface border border-border",
          active ? "bg-primary/10" : "",
          pivot ? "ring-2 ring-amber-500" : "",
        ].join(" ").trim()}
        role={onClick ? "button" : undefined}
        tabIndex={onClick ? 0 : undefined}
        aria-label={onClick ? `Index ${index}: ${value}` : undefined}
        onClick={onClick}
        onKeyDown={onClick ? e => {if(e.key === "Enter" || e.key === " "){e.preventDefault();e.currentTarget.click();}} : undefined}
        style={{ width }}
        {...props}
      >
        <motion.div
          className="w-full rounded-lg border border-border/60 bg-white/60 flex items-center justify-center"
          initial={{ height: 0 }}
          animate={{ height: barHeight }}
          transition={{ type: "spring", stiffness: 300, damping: 25 }}
        >
          <span className="text-[10px] font-mono font-bold text-text-muted leading-none">
            {value}
          </span>
        </motion.div>
        <span className="text-[10px] font-mono text-text-muted">{index}</span>
      </motion.div>
    );
  }
);

ArrayCell.displayName = "ArrayCell";
export default ArrayCell;

export { ArrayCell };
