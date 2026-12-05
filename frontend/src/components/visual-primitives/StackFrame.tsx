import { forwardRef } from "react";
import { motion } from "framer-motion";
import { VariableBox } from "./VariableBox";

export interface StackFrameProps {
  functionName: string;
  params?: Record<string, string | number | boolean | null | undefined>;
  locals?: Record<string, string | number | boolean | null | undefined>;
  returnAddress?: string;
  active?: boolean;
  completed?: boolean;
  returned?: string | number | boolean | null | undefined;
  onClick?: () => void;
}

/**
 * StackFrame - graphical primitive: a function call frame showing locals,
 * parameters and return address.
 *
 * Renders one frame in the call stack. Active frames are highlighted; completed
 * frames are faded. Variables inside the frame reuse VariableBox for consistent
 * semantic highlighting across the laboratory.
 */
const StackFrame = forwardRef<HTMLDivElement, StackFrameProps>(
  (
    {
      functionName,
      params = {},
      locals = {},
      returnAddress,
      active = false,
      completed = false,
      returned,
      onClick,
      ...props
    },
    ref,
  ) => {
    const paramEntries = Object.entries(params);
    const localEntries = Object.entries(locals);

    const base = "relative rounded-lg border p-3 mb-2 text-sm font-mono transition-all duration-200";
    const variant = active
      ? "bg-amber-50 border-amber-300 shadow-sm"
      : completed
      ? "bg-emerald-50 border-emerald-200 opacity-90"
      : "bg-white border-slate-200";

    return (
      <motion.div
        ref={ref}
        data-testid="stack-frame"
        data-function={functionName}
        whileHover={{ scale: 1.02 }}
        animate={{
          scale: active || completed ? 1.02 : 1,
          opacity: completed ? 0.7 : 1,
        }}
        transition={{ duration: 0.2 }}
        className={`${base} ${variant}`}
        onClick={onClick}
        {...props}
      >
        {/* Frame header */}
        <div className="flex items-center gap-2 mb-3">
          <div
            className={`w-2 h-2 rounded-full ${active ? "bg-primary" : completed ? "bg-emerald-500" : "bg-slate-400"}`}
          />
          <span className={`font-bold text-text-primary ${active ? "text-amber-800" : ""}`}>
            {functionName}
          </span>
          {active && (
            <span className="ml-auto text-xs bg-amber-100 text-amber-700 px-1.5 py-0.5 rounded">
              Active
            </span>
          )}
          {completed && (
            <span className="ml-auto text-xs bg-emerald-100 text-emerald-700 px-1.5 py-0.5 rounded">
              Done
            </span>
          )}
        </div>

        {/* Return address */}
        {returnAddress && (
          <div className="mb-2">
            <div className="text-[10px] text-text-muted uppercase tracking-wider mb-1">
              Return address
            </div>
            <div className="font-mono text-xs text-text-primary">{String(returnAddress)}</div>
          </div>
        )}

        {/* Parameters */}
        {paramEntries.length > 0 && (
          <div className="mb-2">
            <div className="text-[10px] text-text-muted uppercase tracking-wider mb-1">
              Parameters
            </div>
            <div className="grid grid-cols-2 gap-1">
              {paramEntries.map(([key, val]) => (
                <VariableBox
                  key={key}
                  name={key}
                  value={val}
                  readonly
                  size="sm"
                  showType
                />
              ))}
            </div>
          </div>
        )}

        {/* Locals */}
        {localEntries.length > 0 && (
          <div className="mb-2">
            <div className="text-[10px] text-text-muted uppercase tracking-wider mb-1">
              Locals
            </div>
            <div className="grid grid-cols-2 gap-1">
              {localEntries.map(([key, val]) => (
                <VariableBox
                  key={key}
                  name={key}
                  value={val}
                  readonly
                  size="sm"
                  showType
                />
              ))}
            </div>
          </div>
        )}

        {/* Empty state */}
        {paramEntries.length === 0 && localEntries.length === 0 && (
          <div className="text-xs text-text-muted italic">No variables</div>
        )}

        {/* Returned value */}
        {returned !== undefined && returned !== null && (
          <div className="mt-2 pt-2 border-t border-slate-100">
            <div className="text-[10px] text-text-muted uppercase tracking-wider mb-1">
              Returns
            </div>
            <div className="text-xs font-bold text-emerald-700">
              {String(returned)}
            </div>
          </div>
        )}
      </motion.div>
    );
  }
);

StackFrame.displayName = "StackFrame";
export default StackFrame;

export { StackFrame };
