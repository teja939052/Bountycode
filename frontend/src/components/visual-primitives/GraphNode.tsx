import { forwardRef } from "react";
import { motion } from "framer-motion";

export interface GraphNodeProps {
  id: string;
  label: string;
  x: number;
  y: number;
  tone?: "default" | "current" | "visited" | "target" | "done";
  size?: number;
  highlighted?: boolean;
  className?: string;
  onClick?: () => void;
}

const nodeTones: Record<string, string> = {
  default: "border-border bg-surface text-text-primary",
  current: "ring-2 ring-primary ring-offset-1 ring-offset-surface bg-primary/10 text-primary",
  visited: "border-blue-300/60 bg-blue-50/60 text-blue-800",
  target: "border-rose-300/60 bg-rose-50/60 text-rose-800",
  done: "border-emerald-300/60 bg-emerald-50/60 text-emerald-800",
};

const GraphNode = forwardRef<HTMLDivElement, GraphNodeProps>(
  ({ id, label, x, y, tone = "default", size = 44, highlighted, className, onClick }, ref) => {
    return (
      <motion.div
        ref={ref}
        data-testid="graph-node"
        data-id={id}
        data-tone={tone}
        className={[
          "absolute flex items-center justify-center rounded-full border px-3 py-1 text-[11px] font-mono font-bold transition-all duration-300 cursor-pointer select-none",
          nodeTones[tone],
          highlighted ? "ring-2 ring-primary scale-110 shadow-card" : "",
          className,
        ]
          .filter(Boolean)
          .join(" ")
          .trim()}
        style={{ left: x, top: y, width: size, height: size, cursor: onClick ? "pointer" : "default" }}
        onClick={onClick}
      >
        {label}
      </motion.div>
    );
  },
);

GraphNode.displayName = "GraphNode";
export default GraphNode;
