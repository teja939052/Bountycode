import React, { useState, useMemo } from "react";
import { motion, AnimatePresence } from "framer-motion";

/**
 * Visual Primitive Library
 *
 * Reusable building blocks for interactive learning experiences.
 * All components use explicit, semantic visual conventions:
 * - Active elements are highlighted
 * - Changed values visibly transition
 * - Invalid operations receive clear feedback
 * - References use directional connections (arrows/lines)
 * - Waiting states remain visible
 * - Completed operations are distinguishable
 * - Constraints and violations are identifiable
 * - Before/after states can be compared
 */

// ════════════════════════════════════════════════════════════════════════════════
// Memory Cell - A single box with address and value
// Used for: variable state, memory model, pointer dereferencing
// ════════════════════════════════════════════════════════════════════════════════
interface MemoryCellProps {
  address: number | string;
  value: string | number;
  highlighted?: boolean;
  selected?: boolean;
  error?: boolean;
  completed?: boolean;
  onClick?: () => void;
  size?: "sm" | "md" | "lg";
}

export function MemoryCell({
  address,
  value,
  highlighted = false,
  selected = false,
  error = false,
  completed = false,
  onClick,
  size = "md",
}: MemoryCellProps) {
  const sizeConfig = {
    sm: { w: 56, h: 40, fontSize: 12 },
    md: { w: 80, h: 56, fontSize: 14 },
    lg: { w: 112, h: 72, fontSize: 16 },
  }[size];

  const baseFill = error
    ? "#fef2f2"
    : completed
    ? "#f0fdf4"
    : highlighted
    ? "#fef3c7"
    : selected
    ? "#dbeafe"
    : "#ffffff";

  const borderColor = error
    ? "#f87171"
    : completed
    ? "#86efac"
    : highlighted
    ? "#f59e0b"
    : selected
    ? "#3b82f6"
    : "#e5e7eb";

  return (
    <motion.div
      whileHover={{ scale: 1.05 }}
      whileTap={{ scale: 0.95 }}
      animate={{ scale: highlighted || selected || completed ? 1.05 : 1 }}
      transition={{ duration: 0.2 }}
      style={{
        width: sizeConfig.w,
        height: sizeConfig.h,
        border: `2px solid ${borderColor}`,
        borderRadius: 8,
        backgroundColor: baseFill,
        cursor: onClick ? "pointer" : "default",
      }}
      onClick={onClick}
      className="flex flex-col items-center justify-center font-mono text-sm leading-none"
    >
      <div
        className="text-[10px] text-text-muted mb-0.5"
        style={{ letterSpacing: "0.5px" }}
      >
        {address}
      </div>
      <div className={`font-bold text-text-primary ${error ? "text-rose-600" : ""}`}>
        {value}
      </div>
    </motion.div>
  );
}

// ════════════════════════════════════════════════════════════════════════════════
// Pointer Arrow - A directional arrow from one element to another
// Used for: pointer dereferencing, linked list traversal, reference visualization
// ════════════════════════════════════════════════════════════════════════════════
interface PointerArrowProps {
  fromX: number;
  fromY: number;
  toX: number;
  toY: number;
  highlighted?: boolean;
  label?: string;
  labelPosition?: "start" | "middle" | "end";
  color?: string;
  strokeWidth?: number;
}

export function PointerArrow({
  fromX,
  fromY,
  toX,
  toY,
  highlighted = false,
  label,
  labelPosition = "middle",
  color = "#3b82f6",
  strokeWidth = 2,
}: PointerArrowProps) {
  // Calculate arrowhead position (slightly before target)
  const dx = toX - fromX;
  const dy = toY - fromY;
  const dist = Math.sqrt(dx * dx + dy * dy);
  const arrowLen = 12;
  const arrowEndX = dist > arrowLen ? toX - (dx / dist) * arrowLen : fromX;
  const arrowEndY = dist > arrowLen ? toY - (dy / dist) * arrowLen : fromY;

  const arrowAngle = Math.atan2(dy, dx);
  const arrowHeadX1 = arrowEndX - arrowLen * Math.cos(arrowAngle - 0.5);
  const arrowHeadY1 = arrowEndY - arrowLen * Math.sin(arrowAngle - 0.5);
  const arrowHeadX2 = arrowEndX - arrowLen * Math.cos(arrowAngle + 0.5);
  const arrowHeadY2 = arrowEndY - arrowLen * Math.sin(arrowAngle + 0.5);

  return (
    <g>
      {/* Main arrow line */}
      <motion.line
        x1={fromX}
        y1={fromY}
        x2={arrowEndX}
        y2={arrowEndY}
        stroke={highlighted ? "#f59e0b" : color}
        strokeWidth={strokeWidth}
        strokeLinecap="round"
        animate={{ strokeDasharray: [0, 200], strokeDashoffset: [200, 0] }}
        transition={{ duration: 0.6, ease: "easeInOut" }}
      />
      {/* Arrowhead */}
      <motion.polygon
        points={`${arrowEndX},${arrowEndY} ${arrowHeadX1},${arrowHeadY1} ${arrowHeadX2},${arrowHeadY2}`}
        fill={highlighted ? "#f59e0b" : color}
        animate={{ opacity: [0, 1] }}
        transition={{ delay: 0.3, duration: 0.3 }}
      />
      {/* Optional label */}
      {label && (
        <motion.text
          x={
            labelPosition === "start"
              ? fromX + 5
              : labelPosition === "end"
              ? toX + 5
              : (fromX + toX) / 2 + 5
          }
          y={
            labelPosition === "start"
              ? fromY - 5
              : labelPosition === "end"
              ? toY - 5
              : (fromY + toY) / 2 - 5
          }
          fill={highlighted ? "#f59e0b" : color}
          fontSize={10}
          fontWeight="600"
          fontFamily="system-ui, sans-serif"
          animate={{ opacity: [0, 1] }}
          transition={{ delay: 0.4, duration: 0.3 }}
        >
          {label}
        </motion.text>
      )}
    </g>
  );
}

// ════════════════════════════════════════════════════════════════════════════════
// Stack Frame - A visual frame in the call stack
// Used for: recursion visualization, call stack, function execution
// ════════════════════════════════════════════════════════════════════════════════
interface StackFrameProps {
  functionName: string;
  args: Record<string, string | number>;
  locals: Record<string, string | number>;
  active?: boolean;
  completed?: boolean;
  returned?: string | number;
  onClick?: () => void;
}

export function StackFrame({
  functionName,
  args,
  locals,
  active = false,
  completed = false,
  returned,
  onClick,
}: StackFrameProps) {
  const argsEntries = Object.entries(args);
  const localsEntries = Object.entries(locals);

  return (
    <motion.div
      whileHover={{ scale: 1.02 }}
      animate={{
        scale: active || completed ? 1.02 : 1,
        opacity: completed ? 0.6 : 1,
      }}
      transition={{ duration: 0.2 }}
      className={`relative rounded-lg border p-3 mb-2 text-sm font-mono ${
        active
          ? "bg-amber-50 border-amber-300"
          : completed
          ? "bg-emerald-50 border-emerald-200"
          : "bg-white border-slate-200"
      }`}
      onClick={onClick}
    >
      {/* Frame header */}
      <div className="flex items-center gap-2 mb-2">
        <div className={`w-2 h-2 rounded-full ${active ? "bg-primary" : "bg-slate-400"}`} />
        <span className="font-bold text-sm">{functionName}</span>
        {active && (
          <span className="text-xs bg-amber-100 text-amber-700 px-1.5 py-0.5 rounded">
            Active
          </span>
        )}
        {completed && (
          <span className="text-xs bg-emerald-100 text-emerald-700 px-1.5 py-0.5 rounded">
            Done
          </span>
        )}
      </div>

      {/* Arguments */}
      {argsEntries.length > 0 && (
        <div className="mb-2">
          <div className="text-[10px] text-text-muted uppercase tracking-wider mb-1">
            Arguments
          </div>
          <div className="grid grid-cols-2 gap-1">
            {argsEntries.map(([key, val]) => (
              <div key={key} className="text-xs">
                <span className="text-text-muted">{key}:</span>
                <span className="ml-1">{String(val)}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Locals */}
      {localsEntries.length > 0 && (
        <div className="mb-2">
          <div className="text-[10px] text-text-muted uppercase tracking-wider mb-1">
            Locals
          </div>
          <div className="grid grid-cols-2 gap-1">
            {localsEntries.map(([key, val]) => (
              <div key={key} className="text-xs">
                <span className="text-text-muted">{key}:</span>
                <span className="ml-1">{String(val)}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Returned value */}
      {returned !== undefined && (
        <div className="mt-2 pt-2 border-t border-slate-100">
          <div className="text-[10px] text-text-muted uppercase tracking-wider mb-1">
            Returns
          </div>
          <div className="text-xs font-bold">{String(returned)}</div>
        </div>
      )}
    </motion.div>
  );
}

// ════════════════════════════════════════════════════════════════════════════════
// Array Cell - A cell in an array visualization
// Used for: array algorithms, sorting, searching
// ════════════════════════════════════════════════════════════════════════════════
interface ArrayCellProps {
  index: number;
  value: string | number;
  highlighted?: boolean;
  compared?: boolean;
  sorted?: boolean;
  pivot?: boolean;
  selected?: boolean;
  onClick?: () => void;
  size?: "sm" | "md" | "lg";
}

export function ArrayCell({
  index,
  value,
  highlighted = false,
  compared = false,
  sorted = false,
  selected = false,
  pivot = false,
  onClick,
  size = "md",
}: ArrayCellProps) {
  const sizeConfig = {
    sm: { w: 48, h: 40, fontSize: 12 },
    md: { w: 64, h: 56, fontSize: 14 },
    lg: { w: 96, h: 72, fontSize: 16 },
  }[size];

  let bgColor = "#ffffff";
  let borderColor = "#e5e7eb";
  let textColor = "#1f2937";

  if (sorted) {
    bgColor = "#dcfce7";
    borderColor = "#86efac";
    textColor = "#166534";
  } else if (pivot) {
    bgColor = "#fef3c7";
    borderColor = "#f59e0b";
    textColor = "#92400e";
  } else if (selected) {
    bgColor = "#dbeafe";
    borderColor = "#3b82f6";
    textColor = "#1e40af";
  } else if (compared) {
    bgColor = "#fef2f2";
    borderColor = "#f87171";
    textColor = "#991b1b";
  } else if (highlighted) {
    bgColor = "#fef3c7";
    borderColor = "#f59e0b";
    textColor = "#92400e";
  }

  return (
    <motion.div
      whileHover={{ scale: 1.05 }}
      animate={{ scale: highlighted || compared || selected || sorted ? 1.05 : 1 }}
      transition={{ duration: 0.2 }}
      style={{
        width: sizeConfig.w,
        height: sizeConfig.h,
        border: `2px solid ${borderColor}`,
        borderRadius: 6,
        backgroundColor: bgColor,
        cursor: onClick ? "pointer" : "default",
      }}
      onClick={onClick}
      className="flex flex-col items-center justify-center"
    >
      <div className="text-[10px] text-text-muted mb-0.5">
        [{index}]
      </div>
      <div className={`font-bold ${textColor === "#1f2937" ? "text-text-primary" : ""}`}>
        {value}
      </div>
    </motion.div>
  );
}

// ════════════════════════════════════════════════════════════════════════════════
// Variable Box - A named variable with its value
// Used for: variable state, scope visualization
// ════════════════════════════════════════════════════════════════════════════════
interface VariableBoxProps {
  name: string;
  value: string | number;
  highlighted?: boolean;
  selected?: boolean;
  onClick?: () => void;
}

export function VariableBox({
  name,
  value,
  highlighted = false,
  selected = false,
  onClick,
}: VariableBoxProps) {
  const bgColor = highlighted ? "#fef3c7" : selected ? "#dbeafe" : "#ffffff";
  const borderColor = highlighted ? "#f59e0b" : selected ? "#3b82f6" : "#e5e7eb";

  return (
    <motion.div
      whileHover={{ scale: 1.02 }}
      animate={{ scale: highlighted || selected ? 1.02 : 1 }}
      transition={{ duration: 0.2 }}
      className={`flex items-center gap-2 px-3 py-2 rounded-lg border border-solid ${borderColor} ${bgColor} cursor-pointer`}
      onClick={onClick}
    >
      <span className="text-xs font-mono text-text-muted">{name}</span>
      <span className="ml-1 text-xs font-mono font-bold">{String(value)}</span>
    </motion.div>
  );
}

// ════════════════════════════════════════════════════════════════════════════════
// Table Row - A row in a relational table visualization
// Used for: SQL joins, filtering, aggregation
// ════════════════════════════════════════════════════════════════════════════════
interface TableRowProps {
  rowData: Record<string, string | number>;
  highlighted?: boolean;
  selected?: boolean;
  joined?: boolean;
  onClick?: () => void;
}

export function TableRow({
  rowData,
  highlighted = false,
  selected = false,
  joined = false,
  onClick,
}: TableRowProps) {
  const keys = Object.keys(rowData);

  return (
    <motion.div
      whileHover={{ backgroundColor: highlighted || selected ? "rgba(59, 130, 246, 0.1)" : "rgba(0, 0, 0, 0.02)" }}
      animate={{ backgroundColor: highlighted || selected ? "rgba(59, 130, 246, 0.1)" : joined ? "rgba(16, 185, 129, 0.1)" : "rgba(0, 0, 0, 0.02)" }}
      transition={{ duration: 0.2 }}
      className="flex items-center gap-2 px-3 py-2 border-b border-slate-100 text-sm font-mono"
      onClick={onClick}
    >
      {keys.map((key) => (
        <span
          key={key}
          className={`w-16 text-xs truncate ${selected || highlighted ? "font-bold" : "text-text-muted"}`}
        >
          {String(rowData[key])}
        </span>
      ))}
    </motion.div>
  );
}

// ════════════════════════════════════════════════════════════════════════════════
// Value Badge - A small badge showing a value
// Used for: variable values, array values, comparison results
// ════════════════════════════════════════════════════════════════════════════════
interface ValueBadgeProps {
  value: string | number;
  highlighted?: boolean;
  changed?: boolean;
  correct?: boolean;
  incorrect?: boolean;
}

export function ValueBadge({
  value,
  highlighted = false,
  changed = false,
  correct = false,
  incorrect = false,
}: ValueBadgeProps) {
  let bgColor = "bg-white";
  let borderColor = "border-slate-200";
  let textColor = "text-text-primary";

  if (changed) {
    bgColor = "bg-fef3c7";
    borderColor = "border-f59e0b";
    textColor = "text-amber-700";
  } else if (correct) {
    bgColor = "bg-dcfce7";
    borderColor = "border-86efac";
    textColor = "text-166534";
  } else if (incorrect) {
    bgColor = "bg-fef2f2";
    borderColor = "border-f87171";
    textColor = "text-991b1b";
  } else if (highlighted) {
    bgColor = "bg-fef3c7";
    borderColor = "border-f59e0b";
    textColor = "text-92400e";
  }

  return (
    <span className={`inline-flex items-center gap-1 px-2 py-1 rounded text-xs font-mono font-bold border ${bgColor} ${borderColor} ${textColor}`}>
      {value}
    </span>
  );
}
