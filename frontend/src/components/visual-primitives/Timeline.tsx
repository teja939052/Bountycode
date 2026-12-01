import { forwardRef } from "react";
import { motion } from "framer-motion";

export interface TimelineProps {
  width: number;
  scale: number; // px per time unit
  currentTime: number;
  markers?: Array<{ time: number; label: string; tone?: string }>;
}

const Timeline = forwardRef<HTMLDivElement, TimelineProps>(
  ({ width, scale, currentTime, markers = [], ...props }, ref) => {
    return (
      <motion.div
        ref={ref}
        data-testid="timeline"
        className="relative w-full h-12 border-t border-border"
        style={{ width }}
        {...props}
      >
        <div className="absolute bottom-0 left-0 w-full h-[2px] bg-border" />
        <motion.div
          className="absolute bottom-[-2px] left-0 h-[4px] w-[2px] bg-primary rounded-full"
          animate={{ left: [`0px`, `${currentTime * scale}px`] }}
          transition={{ type: "spring", stiffness: 400, damping: 30 }}
        />
{markers.map((m, i) => {
            const toneColor = m.tone === "running" ? "bg-primary" : "bg-text-muted";
            return (
              <motion.div
                key={i}
                className="absolute -top-4 flex flex-col items-center"
                style={{ left: `${m.time * scale}px` }}
                animate={{ scale: [1, 1, 1] }}
              >
                <div className={`w-2 h-2 rounded-full border-2 ${toneColor}`} />
                <span className="text-[10px] font-mono text-text-muted mt-1 whitespace-nowrap">
                  {m.label}
                </span>
              </motion.div>
            );
          })}
      </motion.div>
    );
  }
);

Timeline.displayName = "Timeline";
export default Timeline;
