import { motion } from "framer-motion";

/**
 * TableCell - a single cell in a relational table visualization.
 *
 * Used by RelationalLab to render table values with explicit NULL,
 * highlighted, and selected states. Graphics communicate actual data
 * state (never decorative).
 */
export interface TableCellProps {
  value: string | number | null | undefined;
  /** Treat the cell as NULL regardless of the raw value. */
  isNull?: boolean;
  highlighted?: boolean;
  selected?: boolean;
  /** Header cell styling (bold, bottom border). */
  header?: boolean;
  onClick?: () => void;
  className?: string;
}

const BASE_BG = "#ffffff";
const BASE_BORDER = "#e5e7eb";
const MUTED_TEXT = "#6b7280";
const NULL_TEXT = "#9ca3af";

function cellFill(props: {
  isNull: boolean;
  highlighted: boolean;
  selected: boolean;
  header: boolean;
}): string {
  if (props.isNull) return "#f3f4f6";
  if (props.highlighted) return "#fef3c7";
  if (props.selected) return "#dbeafe";
  if (props.header) return "#f8fafc";
  return BASE_BG;
}

function cellBorder(props: {
  isNull: boolean;
  highlighted: boolean;
  selected: boolean;
  header: boolean;
}): string {
  if (props.selected) return "#3b82f6";
  if (props.highlighted) return "#f59e0b";
  if (props.header) return "#cbd5e1";
  return BASE_BORDER;
}

function cellTextColor(props: {
  isNull: boolean;
  highlighted: boolean;
  selected: boolean;
  header: boolean;
}): string {
  if (props.isNull) return NULL_TEXT;
  if (props.header) return "#334155";
  return "#1f2937";
}

export function TableCell({
  value,
  isNull = false,
  highlighted = false,
  selected = false,
  header = false,
  onClick,
  className = "",
}: TableCellProps) {
  const nullState = isNull || value === null || value === undefined;
  const display = nullState ? "NULL" : String(value ?? "");

  const fill = cellFill({ isNull: nullState, highlighted, selected, header });
  const border = cellBorder({ isNull: nullState, highlighted, selected, header });
  const textColor = cellTextColor({ isNull: nullState, highlighted, selected, header });

  return (
    <motion.div
      whileHover={{ scale: 1.02 }}
      whileTap={{ scale: 0.98 }}
      animate={{
        scale: nullState || highlighted || selected || header ? 1.02 : 1,
        backgroundColor: nullState ? "#f3f4f6" : fill,
      }}
      transition={{ duration: 0.2 }}
      style={{
        backgroundColor: fill,
        border: `2px solid ${border}`,
        borderRadius: header ? 0 : 6,
        borderBottom: header ? `3px solid ${border}` : undefined,
        cursor: onClick ? "pointer" : "default",
        userSelect: "none",
      }}
      onClick={onClick}
      className={`flex items-center justify-center text-xs font-mono leading-none ${textColor} ${className} ${
        nullState ? "italic opacity-70" : ""
      } ${
        header ? "font-semibold text-text-muted border-b border-border pb-1" : "px-2 py-1.5"
      }`}
      title={nullState ? "NULL (no value)" : undefined}
    >
      {nullState ? (
        <span className="text-text-muted">NULL</span>
      ) : (
        <span>{display}</span>
      )}
    </motion.div>
  );
}
