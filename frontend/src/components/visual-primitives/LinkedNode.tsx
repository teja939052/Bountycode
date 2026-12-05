import { forwardRef } from "react";
import { motion } from "framer-motion";

export interface LinkedNodeProps {
  value: string | number;
  nextX?: number; // x position of next node for arrow
  nextY?: number;
  highlighted?: boolean;
  head?: boolean;
  tail?: boolean;
  width?: number;
}

const LinkedNode = forwardRef<HTMLDivElement, LinkedNodeProps>(
  ({ value, nextX, nextY, highlighted, head, tail, width = 100, ...props }, ref) => {
    return (
      <motion.div
        ref={ref}
        data-testid="linked-node"
        data-value={String(value)}
        className={[
          "relative flex items-center gap-2 rounded-lg border px-3 py-2 text-[11px] font-mono font-bold transition-all duration-300",
          highlighted ? "ring-2 ring-primary bg-primary/10" : "border-border bg-surface",
          head ? "border-emerald-400 bg-emerald-50/20" : "",
          tail ? "border-rose-400 bg-rose-50/20" : "",
        ].join(" ").trim()}
        style={{ width }}
        {...props}
      >
        <span className="text-text-muted">{value}</span>
        <div className="flex-1 h-1 w-full border-b border-border/40 relative" />
        <span className="text-[9px] text-text-muted">→</span>
        {head && (
          <span className="absolute -top-6 left-1/2 -translate-x-1/2 text-[9px] font-bold text-emerald-600 uppercase">
            head
          </span>
        )}
        {tail && (
          <span className="absolute -top-6 right-1/2 translate-x-1/2 text-[9px] font-bold text-rose-600 uppercase">
            tail
          </span>
        )}
        {nextX != null && nextY != null && (
          <svg
            className="absolute top-1/2 left-full translate-y-[-50%] pointer-events-none"
            width="16"
            height="16"
            viewBox="0 0 16 16"
          >
            <marker id="arrow" markerWidth="8" markerHeight="8" refX="4" refY="4" orient="auto-start-reverse">
              <path d="M0,0 L0,8 L8,4 Z" fill="currentColor" />
            </marker>
            <line x1="0" y1="8" x2="12" y2="8" stroke="currentColor" strokeWidth="2" marker-end="url(#arrow)" />
          </svg>
        )}
      </motion.div>
    );
  }
);

LinkedNode.displayName = "LinkedNode";
export default LinkedNode;

export { LinkedNode };
