import { useState, useCallback } from "react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";
import {
  Play, RefreshCw, Plus, Trash2, ArrowUp, ArrowDown, Share2
} from "lucide-react";

export interface QueueLabProps {
  skillId?: string;
  sessionId?: string | null;
  sessionStudentId?: string | null;
  parameters?: Record<string, unknown>;
  onAction?: (action: string, payload: Record<string, unknown>) => void;
  className?: string;
}

const QueueLab = ({
  skillId,
  sessionId,
  sessionStudentId,
  parameters,
  onAction,
  className,
}: QueueLabProps) => {
  const [queue, setQueue] = useState<number[]>(
    Array.isArray(parameters?.queue) ? (parameters.queue as number[]).slice() : [10, 20, 30, 40, 50]
  );
  const [value, setValue] = useState("");
  const [output, setOutput] = useState<string[]>([]);
  const [error, setError] = useState<string | null>(null);

  const handleEnqueue = useCallback(() => {
    const val = Number(value);
    if (isNaN(val)) {
      setError("Enter a valid number");
      return;
    }
    setError(null);
    const next = [...queue, val];
    setQueue(next);
    setOutput([`Enqueued ${val} at rear`]);
    setValue("");
    onAction?.("enqueue", { value: val, queue: next });
  }, [queue, value, onAction]);

  const handleDequeue = useCallback(() => {
    if (queue.length === 0) {
      setError("Queue is empty — cannot dequeue");
      return;
    }
    setError(null);
    const removed = queue[0];
    const next = queue.slice(1);
    setQueue(next);
    setOutput([`Dequeued ${removed} from front`]);
    onAction?.("dequeue", { value: removed, queue: next });
  }, [queue, onAction]);

  const handlePeek = useCallback(() => {
    if (queue.length === 0) {
      setError("Queue is empty — nothing to peek");
      return;
    }
    setError(null);
    setOutput([`Front of queue: ${queue[0]}`]);
    onAction?.("peek", { front: queue[0] });
  }, [queue, onAction]);

  const reset = useCallback(() => {
    setQueue([10, 20, 30, 40, 50]);
    setValue("");
    setOutput([]);
    setError(null);
    onAction?.("reset", { queue: [10, 20, 30, 40, 50] });
  }, [onAction]);

  return (
    <Card tone="coding" interactive className={["max-w-2xl mx-auto", className].filter(Boolean).join(" ")}>
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="font-bold text-text-primary text-sm">Queue Laboratory</h3>
            <p className="text-xs text-text-muted">
              First-in, first-out — enqueue, dequeue, peek operations
            </p>
          </div>
          <span className="text-xs font-mono text-text-muted bg-white px-2 py-1 rounded">
            O(1) enqueue/dequeue/peek
          </span>
        </div>
      </div>

      <div className="p-6">
        <div className="flex flex-col lg:flex-row gap-6">
          <div className="flex-1 min-w-0">
            <div className="mb-4">
              <label className="text-[10px] font-bold text-text-muted uppercase tracking-wider mb-2 block">
                Queue (front → rear)
              </label>
              <div className="flex items-center gap-1 min-h-[120px]">
                {queue.map((v, i) => (
                  <div
                    key={i}
                    className="w-14 h-14 rounded border border-border flex items-center justify-center font-mono text-xs bg-white transition-all duration-300"
                    style={{
                      borderColor: i === 0 ? "primary" : "border",
                      backgroundColor: i === 0 ? "primary/10" : "white",
                    }}
                  >
                    {v}
                    <span className="text-[9px] text-text-muted block">{i === 0 ? "front" : i === queue.length - 1 ? "rear" : ""}</span>
                  </div>
                ))}
                {queue.length === 0 && <span className="text-text-muted text-[10px]">empty</span>}
              </div>
              <div className="mt-2 text-[10px] font-mono text-text-secondary">
                Front: {queue.length > 0 ? queue[0] : "—"} · Rear: {queue.length > 0 ? queue[queue.length - 1] : "—"}
              </div>
            </div>

            <div className="mb-4 p-4 rounded-lg border border-border bg-white space-y-3">
              <div className="flex gap-2">
                <input
                  type="number"
                  placeholder="value to enqueue"
                  className="flex-1 px-3 py-2 rounded-lg border border-border bg-white text-sm focus:outline-none focus:ring-2 focus:ring-primary"
                  value={value}
                  onChange={(e) => setValue(e.target.value)}
                />
                <div className="flex gap-2">
                  <Button variant="primary" size="sm" onClick={handleEnqueue}>
                    <Plus size={12} className="mr-2" /> Enqueue
                  </Button>
                  <Button variant="outline" size="sm" onClick={handleDequeue}>
                    <Trash2 size={12} className="mr-2" /> Dequeue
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
                <span className="font-mono text-text-primary">{queue.length}</span>
              </div>
              <div className="flex justify-between text-[10px]">
                <span className="text-text-muted">Enqueue</span>
                <span className="font-mono text-text-primary">O(1)</span>
              </div>
              <div className="flex justify-between text-[10px]">
                <span className="text-text-muted">Dequeue</span>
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
                {queue.length > 0 ? `[${queue.join(", ")}]  front → rear` : "[]  (empty)"}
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

export default QueueLab;
