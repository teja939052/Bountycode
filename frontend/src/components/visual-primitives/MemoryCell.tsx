import { forwardRef } from "react";
import { motion } from "framer-motion";

export interface MemoryCellProps {
  address: string;
  value: string | number;
  /** Presentation only; does not change memory semantics. */
  detailLevel?: "basic" | "bytes" | "address";
  name?: string;
  byteSize?: number;
  highlighted?: boolean;
  dereferenced?: boolean;
  null?: boolean;
  width?: number;
  size?: string;
  completed?: boolean;
}

const MemoryCell = forwardRef<HTMLDivElement, MemoryCellProps>(
  ({ address, value, detailLevel = "address", name, byteSize, highlighted, dereferenced, null: isNull, width, size, completed, ...props }, ref) => {
    const isNullStr = String(value).toUpperCase() === "NULL" || isNull;
    return (
      <motion.div
        ref={ref}
        data-testid="memory-cell"
        data-address={detailLevel === "address" ? address : undefined}
        className={[
          "flex flex-col items-center gap-1 transition-all duration-300 border rounded-lg p-2",
          highlighted ? "ring-2 ring-primary bg-primary/10" : "border-border bg-surface",
          dereferenced || completed ? "bg-emerald-50/20 border-emerald-300/40" : "",
          isNullStr ? "bg-rose-50/40 border-rose-300/40" : "",
        ].join(" ").trim()}
        style={{ width: width ?? (size === "sm" ? 54 : size === "lg" ? 90 : 70) }}
        {...props}
      >
        {name && <span className="text-xs font-semibold text-text-primary">{name}</span>}
        {detailLevel === "address" && <span className="text-xs font-mono text-text-muted">{address}</span>}
        {detailLevel !== "basic" && byteSize !== undefined && <span className="text-xs text-text-muted">{byteSize} {byteSize === 1 ? "byte" : "bytes"}</span>}
        <div className="flex items-center gap-1 text-sm font-mono font-bold text-text-primary">
          {isNullStr ? <span className="text-rose-600">NULL</span> : value}
          {dereferenced && <span className="text-xs text-emerald-600">●</span>}
        </div>
      </motion.div>
    );
  }
);

MemoryCell.displayName = "MemoryCell";
export default MemoryCell;
