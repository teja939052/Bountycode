import { forwardRef } from "react";
import { motion } from "framer-motion";

export interface GraphEdgeProps {
  from: { x: number; y: number };
  to: { x: number; y: number };
  directed?: boolean;
  weight?: string | number;
  tone?: "default" | "current" | "traversed" | "target";
  highlighted?: boolean;
  className?: string;
}

const toneStyles: Record<string, string> = {
  default: "border-t border-border/40",
  current: "border-t border-t-2 border-primary",
  traversed: "border-t border-blue-400/60",
  target: "border-t border-t-2 border-rose-500",
};

const GraphEdge = forwardRef<HTMLDivElement, GraphEdgeProps>(
  (
    {
      from,
      to,
      directed = false,
      weight,
      tone = "default",
      highlighted,
      className,
    },
    ref,
  ) => {
    const dx = to.x - from.x;
    const dy = to.y - from.y;
    const length = Math.hypot(dx, dy);
    const angle = Math.atan2(dy, dx) * (180 / Math.PI);
    const midX = (from.x + to.x) / 2;
    const midY = (from.y + to.y) / 2;

    return (
      <motion.div
        ref={ref}
        data-testid="graph-edge"
        className={[
          "absolute pointer-events-none select-none transition-all duration-300",
          highlighted ? "opacity-100" : "opacity-70",
          className,
        ]
          .filter(Boolean)
          .join(" ")
          .trim()}
        style={{
          left: from.x,
          top: from.y - 1,
          width: length,
          transform: `rotate(${angle}deg)`,
          transformOrigin: "0 0",
        }}
      >
        {/* Edge line */}
        <div
          className={[
            "absolute top-0 left-0 w-full h-[2px]",
            toneStyles[tone],
            highlighted ? "opacity-100" : "opacity-80",
          ]
            .filter(Boolean)
            .join(" ")
            .trim()}
        />

        {/* Directed arrowhead: points along the line toward `to` */}
        {directed && (
          <div
            className="absolute right-[-5px] top-1/2 -translate-y-1/2"
            style={{ width: 0, height: 0 }}
            dangerouslySetInnerHTML={{
              __html:
                '<div style="position:absolute;right:0;top:50%;translate-y:-50%;width:0;height:0;border-top:5px solid transparent;border-bottom:5px solid transparent;border-left:8px solid currentColor;"></div>',
            }}
          />
        )}

        {/* Optional weight label at midpoint */}
        {weight != null && (
          <span
            className={[
              "absolute left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 text-[10px] font-mono font-bold px-1.5 rounded border whitespace-nowrap",
              toneStyles[tone].replace("border-t", "bg-surface/90 border border-border text-text-primary"),
            ]
              .filter(Boolean)
              .join(" ")
              .trim()}
          >
            {weight}
          </span>
        )}
      </motion.div>
    );
  },
);

GraphEdge.displayName = "GraphEdge";
export default GraphEdge;
