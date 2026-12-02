import { useState, useCallback } from "react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";
import {
  Play, RefreshCw, Plus, Trash2, ArrowUp, ArrowDown
} from "lucide-react";

export interface StackLabProps {
  skillId?: string;
  sessionId?: string | null;
  sessionStudentId?: string | null;
  parameters?: Record<string, unknown>;
  onAction?: (action: string, payload: Record<string, unknown>) => void;
  className?: string;
}

const StackLab = ({
  skillId,
  sessionId,
  sessionStudentId,
  parameters,
  onAction,
  className,
}: StackLabProps) => {
  const [stack, setStack] = useState<number[]>(
    Array.isArray(parameters?.stack) ? (parameters.stack as number[]).slice() : [50, 40, 30, 20, 10]
  );
  const [value, setValue] = useState("");
  const [output, setOutput] = useState<string[]>([]);
  const [error, setError] = useState<string | null>(null);

  const handlePush = useCallback(() => {
    const val = Number(value);
    if (isNaN(val)) {
      setError("Enter a valid number");
      return;
    }
    setError(null);
    const next = [...stack, val];
    setStack(next);
    setOutput([`Pushed ${val} onto stack`]);
    setValue("");
    onAction?.("push", { value: val, stack: next });
  }, [stack, value, onAction]);

  const handlePop = useCallback(() => {
    if (stack.length === 0) {
      setError("Stack is empty — cannot pop");
      return;
    }
    setError(null);
    const removed = stack[stack.length - 1];
    const next = stack.slice(0, -1);
    setStack(next);
    setOutput([`Popped ${removed} from stack`]);
    onAction?.("pop", { value: removed, stack: next });
  }, [stack, onAction]);

  const handlePeek = useCallback(() => {
    if (stack.length === 0) {
      setError("Stack is empty — nothing to peek");
      return;
    }
    setError(null);
    setOutput([`Top of stack: ${stack[stack.length - 1]}`]);
    onAction?.("peek", { top: stack[stack.length - 1] });
  }, [stack, onAction]);

  const reset = useCallback(() => {
    setStack([50, 40, 30, 20, 10]);
    setValue("");
    setOutput([]);
    setError(null);
    onAction?.("reset", { stack: [50, 40, 30, 20, 10] });
  }, [onAction]);

  return (
    <Card tone="coding" interactive className={["max-w-2xl mx-auto", className].filter(Boolean).join(" ")}>
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="font-bold text-text-primary text-sm">Stack Laboratory</h3>
            <p className="text-xs text-text-muted">
              Last-in, first-out — push, pop, peek operations
            </p>
          </div>
          <span className="text-xs font-mono text-text-muted bg-white px-2 py-1 rounded">
            O(1) push/pop/peek
          </span>
        </div>
      </div>

      <div className="p-6">
        <div className="flex flex-col lg:flex-row gap-6">
          <div className="flex-1 min-w-0">
            <div className="mb-4">
              <label className="text-[10px] font-bold text-text-muted uppercase tracking-wider mb-2 block">
                Stack (top on right)
              </label>
              <div className="flex flex-col items-end gap-1 min-h-[200px]">
                {stack.map((v, i) => (
                  <div
                    key={i}
                    className="w-24 h-12 rounded border border-border flex items-center justify-center font-mono text-xs bg-white transition-all duration-300"
                    style={{
                      borderColor: i === stack.length - 1 ? "primary" : "border",
                      backgroundColor: i === stack.length - 1 ? "primary/10" : "white",
                    }}
                  >
                    {v}
                    <span className="text-[9px] text-text-muted block">{`idx ${i}`}</span>
                  </div>
                ))}
                {stack.length === 0 && <span className="text-text-muted text-[10px]">empty</span>}
              </div>
              <div className="mt-2 text-[10px] font-mono text-text-secondary text-right">
                Top: {stack.length > 0 ? stack[stack.length - 1] : "—"}
              </div>
            </div>

            <div className="mb-4 p-4 rounded-lg border border-border bg-white space-y-3">
              <div className="flex gap-2">
                <input
                  type="number"
                  placeholder="value to push"
                  className="flex-1 px-3 py-2 rounded-lg border border-border bg-white text-sm focus:outline-none focus:ring-2 focus:ring-primary"
                  value={value}
                  onChange={(e) => setValue(e.target.value)}
                />
                <div className="flex gap-2">
                  <Button variant="primary" size="sm" onClick={handlePush}>
                    <Plus size={12} className="mr-2" /> Push
                  </Button>
                  <Button variant="outline" size="sm" onClick={handlePop}>
                    <Trash2 size={12} className="mr-2" /> Pop
                  </Button>
                  <Button variant="outline" size="sm" onClick={handlePeek}>
                    Peek
                  </Button>
                </div>
              </div>
            </div>
          </div>

          <div className="w-full lg:w-72 space-y-3">
            <div className="space-y-2">
              <div className="flex justify-between text-[10px]">
                <span className="text-text-muted">Size</span>
                <span className="font-mono text-text-primary">{stack.length}</span>
              </div>
              <div className="flex justify-between text-[10px]">
                <span className="text-text-muted">Push</span>
                <span className="font-mono text-text-primary">O(1)</span>
              </div>
              <div className="flex justify-between text-[10px]">
                <span className="text-text-muted">Pop</span>
                <span className="font-mono text-text-primary">O(1)</span>
              </div>
              <div className="flex justify-between text-[10px]">
                <span className="text-text-muted">Peek</span>
                <span className="font-mono text-text-primary">O(1)</span>
              </div>
            </div>
            <div className="rounded-lg border border-border bg-surface p-3 text-[11px]">
              <div className="font-bold text-text-primary mb-2">State</div>
              <pre className="font-mono text-sm text-text-primary bg-slate-50 p-2 rounded overflow-auto">
                {stack.length > 0 ? `[${stack.join(", ")}]  ← top` : "[]  (empty)"}
              </pre>
            </div>
            <div className="flex gap-2 mt-4">
              <Button variant="outline" size="sm" onClick={reset}>
                <RefreshCw size={12} /> Reset
              </Button>
            </div>
            {error && (
              <div className="mt-2 rounded-lg border border-rose-400/30 p-3 bg-rose-500/5 text-xs text-rose-600">
                {error}
              </div>
            )}
          </div>
        </div>
      </div>
    </Card>
  );
};

export default StackLab;
