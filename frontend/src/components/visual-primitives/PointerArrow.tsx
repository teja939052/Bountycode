import { forwardRef } from "react";
import { motion } from "framer-motion";

export interface PointerArrowProps {
  fromX: number;
  fromY: number;
  toX: number;
  toY: number;
  highlighted?: boolean;
  label?: string;
  color?: string;
  strokeWidth?: number;
}

const PointerArrow = forwardRef<SVGSVGElement, PointerArrowProps>(
  ({ fromX, fromY, toX, toY, highlighted, label, color: customColor, strokeWidth, ...props }, ref) => {
    const dx = toX - fromX;
    const dy = toY - fromY;
    const len = Math.sqrt(dx * dx + dy * dy) || 1;
    const ux = dx / len;
    const uy = dy / len;
    const arrowLen = 12;
    const ax = toX - ux * arrowLen;
    const ay = toY - uy * arrowLen;
    const perpX = -uy * 6;
    const perpY = ux * 6;
    const color = highlighted ? "stroke-rose-500" : "stroke-text-secondary";
    return (
      <motion.svg
        ref={ref}
        data-testid="pointer-arrow"
        className="w-full h-full absolute top-0 left-0 pointer-events-none"
        style={{ width: "100%", height: "100%" }}
        {...props}
      >
        <motion.line
          x1={fromX}
          y1={fromY}
          x2={ax}
          y2={ay}
          stroke={customColor || "currentColor"}
          strokeWidth={strokeWidth ?? (highlighted ? 3 : 2)}
          strokeLinecap="round"
          className={customColor ? undefined : color}
          animate={{ strokeDasharray: [20, 20] }}
          transition={{ repeat: Infinity, duration: 1 }}
        />
        <motion.polygon
          points={`${toX},${toY} ${ax + perpX},${ay + perpY} ${ax - perpX},${ay - perpY}`}
          fill={customColor || "currentColor"}
          className={customColor ? undefined : color.replace("stroke", "fill")}
        />
        {label && (
          <text
            x={(fromX + toX) / 2}
            y={(fromY + toY) / 2 - 6}
            className="text-[10px] font-bold text-text-primary"
            fill="currentColor"
            textAnchor="middle"
          >
            {label}
          </text>
        )}
      </motion.svg>
    );
  }
);

PointerArrow.displayName = "PointerArrow";
export default PointerArrow;

export { PointerArrow };
