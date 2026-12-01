import { useState, useCallback, useMemo } from "react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";
import {
  MemoryCell,
  OperationCounter,
} from "@/components/visual-primitives";

export interface HashTableLabProps {
  skillId?: string;
  sessionId?: string | null;
  sessionStudentId?: string | null;
  parameters?: Record<string, unknown>;
  onAction?: (action: string, payload: Record<string, unknown>) => void;
  className?: string;
}

const DEFAULT_CAPACITY = 10;
const DEFAULT_LOAD_FACTOR = 0.75;

const hashFunction = (key: string | number, capacity: number): number => {
  const str = String(key);
  let hash = 0;
  for (let i = 0; i < str.length; i++) {
    hash = ((hash << 5) - hash) + str.charCodeAt(i);
    hash |= 0;
  }
  return Math.abs(hash) % capacity;
};

const HashTableLab = ({
  skillId,
  sessionId,
  sessionStudentId,
  parameters,
  onAction,
  className,
}: HashTableLabProps) => {
  const capacity = Number(parameters?.capacity) || DEFAULT_CAPACITY;
  const loadFactor = Number(parameters?.load_factor) || DEFAULT_LOAD_FACTOR;
  const collisionStrategy = (parameters?.collision_strategy as string) || "chaining"; // chaining, linear_probing

  const [buckets, setBuckets] = useState<Array<Array<{ key: string | number; value: any }>>>(() =>
    Array.from({ length: capacity }, () => [])
  );
  const [size, setSize] = useState(0);
  const [stepIndex, setStepIndex] = useState(0);
  const [frames, setFrames] = useState<Array<{
    buckets: Array<Array<{ key: string | number; value: any }>>;
    size: number;
    action: string;
    description: string;
    key?: string | number;
    index?: number;
  }>>([]);
  const [error, setError] = useState<string | null>(null);
  const [resizeCount, setResizeCount] = useState(0);

  const isScored = parameters?.scored === true;
  const sessionError = isScored && (!sessionId || !sessionStudentId)
    ? "This scored activity requires an authorized server session. Please refresh the lesson."
    : null;

  const checkResize = useCallback(() => {
    if (size / capacity > loadFactor) {
      const newCapacity = capacity * 2;
      const newBuckets = Array.from({ length: newCapacity }, () => []);
      for (const bucket of buckets) {
        for (const entry of bucket) {
          const idx = hashFunction(entry.key, newCapacity);
          newBuckets[idx].push(entry);
        }
      }
      setBuckets(newBuckets);
      setResizeCount(c => c + 1);
      return true;
    }
    return false;
  }, [buckets, capacity, loadFactor, size]);

  const put = useCallback((key: string | number, value: any) => {
    setError(null);
    const newFrames: typeof frames = [];
    const idx = hashFunction(key, capacity);
    const bucket = buckets[idx];

    newFrames.push({
      buckets: [...buckets.map(b => [...b])],
      size,
      action: "hash",
      description: `Hash(${key}) = ${idx}`,
      key,
      index: idx,
    });

    const existing = bucket.findIndex(e => e.key === key);
    if (existing >= 0) {
      const newBuckets = buckets.map((b, i) => i === idx ? b.map((e, j) => j === existing ? { key, value } : e) : [...b]);
      newFrames.push({
        buckets: newBuckets,
        size,
        action: "update",
        description: `Updated existing key ${key} at bucket ${idx}`,
        key,
        index: idx,
      });
      setBuckets(newBuckets);
    } else {
      const newBuckets = buckets.map((b, i) => i === idx ? [...b, { key, value }] : [...b]);
      newFrames.push({
        buckets: newBuckets,
        size: size + 1,
        action: "insert",
        description: `Inserted (${key}, ${value}) at bucket ${idx}`,
        key,
        index: idx,
      });
      setBuckets(newBuckets);
      setSize(s => s + 1);
      checkResize();
    }
    setFrames(newFrames);
    setStepIndex(0);
    onAction?.("put", { key, value, index: idx });
  }, [buckets, capacity, size, checkResize, onAction]);

  const get = useCallback((key: string | number) => {
    setError(null);
    const newFrames: typeof frames = [];
    const idx = hashFunction(key, capacity);
    const bucket = buckets[idx];

    newFrames.push({
      buckets: [...buckets.map(b => [...b])],
      size,
      action: "hash",
      description: `Hash(${key}) = ${idx}, searching bucket ${idx}`,
      key,
      index: idx,
    });

    const found = bucket.find(e => e.key === key);
    if (found) {
      newFrames.push({
        buckets: [...buckets.map(b => [...b])],
        size,
        action: "found",
        description: `Found key ${key} with value ${found.value} at bucket ${idx}`,
        key,
        index: idx,
      });
    } else {
      newFrames.push({
        buckets: [...buckets.map(b => [...b])],
        size,
        action: "not_found",
        description: `Key ${key} not found in bucket ${idx}`,
        key,
        index: idx,
      });
    }
    setFrames(newFrames);
    setStepIndex(0);
    onAction?.("get", { key, found: !!found });
  }, [buckets, capacity, size, onAction]);

  const remove = useCallback((key: string | number) => {
    setError(null);
    const newFrames: typeof frames = [];
    const idx = hashFunction(key, capacity);
    const bucket = buckets[idx];

    newFrames.push({
      buckets: [...buckets.map(b => [...b])],
      size,
      action: "hash",
      description: `Hash(${key}) = ${idx}, searching bucket ${idx}`,
      key,
      index: idx,
    });

    const existing = bucket.findIndex(e => e.key === key);
    if (existing >= 0) {
      const newBuckets = buckets.map((b, i) => i === idx ? b.filter((_, j) => j !== existing) : [...b]);
      newFrames.push({
        buckets: newBuckets,
        size: size - 1,
        action: "remove",
        description: `Removed key ${key} from bucket ${idx}`,
        key,
        index: idx,
      });
      setBuckets(newBuckets);
      setSize(s => s - 1);
    } else {
      newFrames.push({
        buckets: [...buckets.map(b => [...b])],
        size,
        action: "not_found",
        description: `Key ${key} not found for removal`,
        key,
        index: idx,
      });
    }
    setFrames(newFrames);
    setStepIndex(0);
    onAction?.("remove", { key });
  }, [buckets, capacity, size, onAction]);

  const stepForward = useCallback(() => {
    if (stepIndex >= frames.length - 1) return;
    setStepIndex(i => i + 1);
    onAction?.("step_forward", { step: stepIndex + 1 });
  }, [stepIndex, frames, onAction]);

  const stepBackward = useCallback(() => {
    if (stepIndex <= 0) return;
    setStepIndex(i => i - 1);
    onAction?.("step_backward", { step: stepIndex - 1 });
  }, [stepIndex, frames, onAction]);

  const reset = useCallback(() => {
    setBuckets(Array.from({ length: capacity }, () => []));
    setSize(0);
    setFrames([]);
    setStepIndex(0);
    setResizeCount(0);
    setError(null);
    onAction?.("reset", {});
  }, [capacity, onAction]);

  const totalEntries = useMemo(() => buckets.reduce((sum, b) => sum + b.length, 0), [buckets]);
  const maxChainLength = useMemo(() => Math.max(...buckets.map(b => b.length), 0), [buckets]);

  return (
    <Card tone="coding" interactive className={["max-w-4xl mx-auto", className].filter(Boolean).join(" ")}>
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="font-bold text-text-primary text-sm">Hash Table Laboratory</h3>
            <p className="text-xs text-text-muted">
              Chaining vs linear probing, load factor, resizing, collisions
            </p>
          </div>
          <div className="flex items-center gap-2">
            <select
              className="text-xs font-mono text-text-muted bg-white px-2 py-1 rounded border border-border"
              value={collisionStrategy}
              onChange={(e) => onAction?.("change_strategy", { strategy: e.target.value })}
              disabled={sessionError !== null}
            >
              <option value="chaining">Chaining</option>
              <option value="linear_probing">Linear Probing</option>
            </select>
            <span className="text-xs text-text-muted">Cap: {capacity} | LF: {loadFactor}</span>
          </div>
        </div>
      </div>

      {sessionError && (
        <div className="m-4 p-3 rounded-lg border border-rose-400/30 bg-rose-500/5 text-xs text-rose-600">
          {sessionError}
        </div>
      )}

      <div className="p-6">
        <div className="flex flex-col lg:flex-row gap-6">
          <div className="flex-1 min-w-0 space-y-4">
            {/* Hash Table Visualization */}
            <div>
              <h4 className="font-bold text-text-primary text-sm mb-2">Hash Table (Capacity: {capacity})</h4>
              <div className="grid grid-cols-2 sm:grid-cols-5 gap-2">
                {buckets.map((bucket, index) => (
                  <div
                    key={index}
                    className={`p-2 rounded-lg border ${frames[stepIndex]?.index === index ? "border-primary/50 bg-primary/5" : "border-border bg-white"}`}
                  >
                    <div className="text-[10px] font-bold text-text-muted mb-1">Bucket {index}</div>
                    <div className="space-y-1 max-h-32 overflow-y-auto">
                      {bucket.length === 0 ? (
                        <div className="text-[10px] text-text-muted text-center py-2">empty</div>
                      ) : (
                        bucket.map((entry, entryIndex) => (
                          <div
                            key={`${index}-${entryIndex}`}
                            className={`p-1.5 rounded text-[10px] font-mono ${frames[stepIndex]?.action === "found" && frames[stepIndex]?.index === index && frames[stepIndex]?.key === entry.key ? "bg-emerald-100 text-emerald-800" : frames[stepIndex]?.action === "insert" && frames[stepIndex]?.index === index && frames[stepIndex]?.key === entry.key ? "bg-blue-100 text-blue-800" : "bg-slate-50 text-text-primary"}`}
                          >
                            {entry.key}: {entry.value}
                          </div>
                        ))
                      )}
                    </div>
                    <div className="text-[9px] text-text-muted mt-1">
                      Chain: {bucket.length}
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Operation Controls */}
            <div className="flex flex-wrap gap-2">
              <div className="flex items-center gap-2">
                <input
                  type="text"
                  placeholder="Key"
                  className="px-2 py-1.5 rounded border border-border bg-white text-sm w-24"
                  onKeyDown={(e) => {
                    if (e.key === "Enter") {
                      const key = e.currentTarget.value;
                      if (key) put(isNaN(Number(key)) ? key : Number(key), `val_${key}`);
                      e.currentTarget.value = "";
                    }
                  }}
                  disabled={sessionError !== null}
                />
                <input
                  type="text"
                  placeholder="Value"
                  className="px-2 py-1.5 rounded border border-border bg-white text-sm w-24"
                  onKeyDown={(e) => {
                    if (e.key === "Enter") {
                      const value = e.currentTarget.value;
                      if (value) put(`key_${Date.now()}`, value);
                      e.currentTarget.value = "";
                    }
                  }}
                  disabled={sessionError !== null}
                />
              </div>
              <Button variant="primary" size="sm" onClick={() => {
                const key = prompt("Key to insert/update:");
                const value = prompt("Value:");
                if (key && value) put(isNaN(Number(key)) ? key : Number(key), value);
              }} disabled={sessionError !== null}>
                Put
              </Button>
              <Button variant="outline" size="sm" onClick={() => {
                const key = prompt("Key to get:");
                if (key) get(isNaN(Number(key)) ? key : Number(key));
              }} disabled={sessionError !== null}>
                Get
              </Button>
              <Button variant="outline" size="sm" onClick={() => {
                const key = prompt("Key to remove:");
                if (key) remove(isNaN(Number(key)) ? key : Number(key));
              }} disabled={sessionError !== null}>
                Remove
              </Button>
            </div>

            {frames.length > 0 && (
              <div className="p-3 rounded-lg bg-blue-50 border border-blue-200">
                <div className="flex items-center justify-between">
                  <span className="font-bold text-text-primary text-sm">Step {stepIndex + 1} / {frames.length}</span>
                  <span className="text-xs font-mono text-blue-600">{frames[stepIndex]?.action}</span>
                </div>
                <p className="text-sm text-text-secondary mt-1">{frames[stepIndex]?.description}</p>
              </div>
            )}

            {error && (
              <div className="rounded-lg border border-rose-400/30 p-3 bg-rose-500/5">
                <span className="text-xs text-rose-600">{error}</span>
              </div>
            )}

            <div className="flex flex-wrap gap-2">
              <Button variant="outline" size="sm" onClick={stepBackward} disabled={stepIndex <= 0}>
                Previous
              </Button>
              <Button variant="outline" size="sm" onClick={stepForward} disabled={stepIndex >= frames.length - 1}>
                Next
              </Button>
              <Button variant="ghost" size="sm" onClick={reset}>
                Reset
              </Button>
            </div>
          </div>

          <div className="w-full lg:w-72 space-y-3">
            <OperationCounter label="Size" value={size} tone="neutral" />
            <OperationCounter label="Capacity" value={capacity} tone="success" />
            <OperationCounter label="Load Factor" value={Math.round((size / capacity) * 100) + "%"} tone="warn" />
            <OperationCounter label="Resizes" value={resizeCount} tone="neutral" />
            <OperationCounter label="Max Chain" value={maxChainLength} tone="warn" />
            <div className="rounded-lg border border-border bg-surface p-3 text-[11px]">
              <div className="font-bold text-text-primary mb-2">Stats</div>
              <div className="space-y-1">
                <div>Entries: {totalEntries}</div>
                <div>Empty buckets: {buckets.filter(b => b.length === 0).length}</div>
                <div>Used buckets: {buckets.filter(b => b.length > 0).length}</div>
                <div>Avg chain: {(totalEntries / buckets.filter(b => b.length > 0).length || 0).toFixed(2)}</div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </Card>
  );
};

export default HashTableLab;