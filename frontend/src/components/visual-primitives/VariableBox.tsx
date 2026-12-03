import { forwardRef } from "react";
import { motion } from "framer-motion";

export type VariableType =
  | "string"
  | "number"
  | "boolean"
  | "null"
  | "undefined"
  | "object"
  | "array"
  | "function"
  | "unknown";

export interface VariableBoxProps {
  name: string;
  value: string | number | boolean | null | undefined;
  type?: VariableType;
  highlighted?: boolean;
  changed?: boolean;
  selected?: boolean;
  readonly?: boolean;
  onClick?: () => void;
  size?: "sm" | "md" | "lg";
  showType?: boolean;
}

/**
 * VariableBox - graphical primitive: a labeled variable cell showing name/value/type.
 *
 * Semantic highlighting is driven by the variable's declared/inferred type so the
 * student can distinguish strings, numbers, booleans, nulls and containers at a
 * glance without reading every value.
 */
const TYPE_CONFIG: Record<VariableType, { bg: string; border: string; text: string; dot: string }> = {
  string: { bg: "bg-emerald-50", border: "border-emerald-200", text: "text-emerald-700", dot: "text-emerald-500" },
  number: { bg: "bg-blue-50", border: "border-blue-200", text: "text-blue-700", dot: "text-blue-500" },
  boolean: { bg: "bg-amber-50", border: "border-amber-200", text: "text-amber-700", dot: "text-amber-500" },
  null: { bg: "bg-slate-50", border: "border-slate-200", text: "text-slate-500", dot: "text-slate-400" },
  undefined: { bg: "bg-slate-50", border: "border-slate-200", text: "text-slate-400", dot: "text-slate-400" },
  object: { bg: "bg-purple-50", border: "border-purple-200", text: "text-purple-700", dot: "text-purple-500" },
  array: { bg: "bg-purple-50", border: "border-purple-200", text: "text-purple-700", dot: "text-purple-500" },
  function: { bg: "bg-indigo-50", border: "border-indigo-200", text: "text-indigo-700", dot: "text-indigo-500" },
  unknown: { bg: "bg-white", border: "border-border", text: "text-text-primary", dot: "text-text-muted" },
};

function inferType(value: string | number | boolean | null | undefined): VariableType {
  if (value === null || value === undefined) return value === null ? "null" : "undefined";
  if (typeof value === "string") return "string";
  if (typeof value === "boolean") return "boolean";
  if (typeof value === "number") return "number";
  return "unknown";
}

const SIZE_CONFIG: Record<string, { gap: string; px: string; py: string; text: string }> = {
  sm: { gap: "gap-1.5", px: "px-2", py: "py-1", text: "text-[11px]" },
  md: { gap: "gap-2", px: "px-3", py: "py-1.5", text: "text-xs" },
  lg: { gap: "gap-2.5", px: "px-3.5", py: "py-2", text: "text-sm" },
};

const VariableBox = forwardRef<HTMLDivElement, VariableBoxProps>(
  (
    {
      name,
      value,
      type: typeProp = "unknown",
      highlighted = false,
      changed = false,
      selected = false,
      readonly = false,
      onClick,
      size = "md",
      showType = true,
      ...props
    },
    ref,
  ) => {
    const type = typeProp === "unknown" ? inferType(value as any) : typeProp;
    const style = TYPE_CONFIG[type];
    const sizeCfg = SIZE_CONFIG[size];

    const isChanged = changed;
    const bg = isChanged ? "bg-amber-100" : highlighted ? style.bg : selected ? "bg-blue-50" : "bg-white";
    const border = isChanged
      ? "border-amber-400"
      : highlighted
      ? style.border
      : selected
      ? "border-blue-300"
      : "border-border";
    const text = isChanged ? "text-amber-800" : style.text;
    const nameColor = isChanged ? "text-amber-700" : "text-text-muted";

    const displayValue =
      value === null ? "null" : value === undefined ? "undefined" : String(value);

    return (
      <motion.div
        ref={ref}
        data-testid="variable-box"
        data-name={name}
        whileHover={{ scale: 1.02 }}
        whileTap={{ scale: 0.98 }}
        animate={{ scale: isChanged || highlighted || selected ? 1.03 : 1 }}
        transition={{ duration: 0.2 }}
        className={[
          "flex items-center gap-1.5 rounded-lg border text-xs font-mono",
          sizeCfg.gap,
          sizeCfg.px,
          sizeCfg.py,
          sizeCfg.text,
          border,
          bg,
          readonly ? "cursor-default opacity-90" : "cursor-pointer",
        ]
          .join(" ")
          .trim()}
        onClick={onClick}
        {...props}
      >
        <span className={`font-semibold ${nameColor} select-none`}>{name}</span>
        <span className="text-text-muted">=</span>
        <span className={`font-bold ${text}`}>{displayValue}</span>
        {showType && (
          <span
            className={`rounded-full px-1.5 py-0.5 text-[10px] font-bold border ${border} ${text} opacity-80`}
          >
            {type}
          </span>
        )}
      </motion.div>
    );
  }
);

VariableBox.displayName = "VariableBox";
export { VariableBox };
export default VariableBox;
