import { forwardRef } from "react";
import { motion } from "framer-motion";

export interface ExecutionCursorProps {
  x: number;
  y: number;
  label?: string;
  tone?: "primary" | "warn" | "success";
}

const toneStyles: Record<string, string> = {
  primary: "text-primary",
  warn: "text-rose-500",
  success: "text-emerald-500",
};

const ExecutionCursor = forwardRef<SVGSVGElement, ExecutionCursorProps>(
  ({ x, y, label, tone = "primary", ...props }, ref) => {
    return (
      <motion.svg
        ref={ref}
        data-testid="execution-cursor"
        className="w-5 h-5"
        viewBox="0 0 24 24"
        style={{ left: x, top: y, position: "absolute" }}
        {...props}
      >
        <motion.path
          d="M12 2L15 8H9L12 2Z"
          fill="currentColor"
          animate={{ rotate: [0, 0, 15, 0] }}
          transition={{ repeat: Infinity, repeatType: "reverse", duration: 0.8 }}
        />
        <motion.path d="M12 8L12 14" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
        {label && (
          <text
            x={14}
            y={-6}
            className="text-[10px] font-bold text-text-primary"
            fill="currentColor"
          >
            {label}
          </text>
        )}
      </motion.svg>
    );
  }
);

ExecutionCursor.displayName = "ExecutionCursor";
export default ExecutionCursor;
