import { useState, useCallback, useMemo } from "react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";
import {
  MemoryCell,
  VariableBox,
  OperationCounter,
} from "@/components/visual-primitives";

export interface StackQueueLabProps {
  skillId?: string;
  sessionId?: string | null;
  sessionStudentId?: string | null;
  parameters?: Record<string, unknown>;
  onAction?: (action: string, payload: Record<string, unknown>) => void;
  className?: string;
}

const StackQueueLab = ({
  skillId,
  sessionId,
  sessionStudentId,
  parameters,
  onAction,
  className,
}: StackQueueLabProps) => {
  const structureType = (parameters?.structure as string) || "stack"; // "stack" | "queue" | "deque"
  const maxSize = Number(parameters?.max_size) || 10;
  const initialValues = Array.isArray(parameters?.initial_values)
    ? (parameters.initial_values as number[]).slice(0, maxSize)
    : [];

  const [elements, setElements] = useState<number[]>(initialValues);
  const [error, setError] = useState<string | null>(null);
  const [history, setHistory] = useState<Array<{ elements: number[]; action: string }>>([]);

  const isScored = parameters?.scored === true;
  const sessionError = isScored && (!sessionId || !sessionStudentId)
    ? "This scored activity requires an authorized server session. Please refresh the lesson."
    : null;

  const push = useCallback((value: number) => {
    if (elements.length >= maxSize) {
      setError(`${structureType === "queue" ? "Queue" : structureType === "deque" ? "Deque" : "Stack"} overflow — max size ${maxSize} reached`);
      return;
    }
    setError(null);
    if (structureType === "queue") {
      setElements((prev) => [...prev, value]);
    } else if (structureType === "deque") {
      setElements((prev) => [...prev, value]); // push to back
    } else {
      setElements((prev) => [value, ...prev]); // push to top (front)
    }
    setHistory((prev) => [...prev, { elements: [...elements, value], action: `push ${value}` }]);
    onAction?.("push", { value });
  }, [elements, maxSize, structureType, onAction]);

  const pop = useCallback(() => {
    if (elements.length === 0) {
      setError(`${structureType === "queue" ? "Queue" : structureType === "deque" ? "Deque" : "Stack"} underflow — empty`);
      return;
    }
    setError(null);
    if (structureType === "queue") {
      const value = elements[0];
      setElements((prev) => prev.slice(1));
      setHistory((prev) => [...prev, { elements: elements.slice(1), action: `pop ${value} (front)` }]);
      onAction?.("pop", { value });
    } else if (structureType === "deque") {
      const value = elements[elements.length - 1];
      setElements((prev) => prev.slice(0, -1));
      setHistory((prev) => [...prev, { elements: elements.slice(0, -1), action: `pop ${value} (back)` }]);
      onAction?.("pop", { value });
    } else {
      const value = elements[0];
      setElements((prev) => prev.slice(1));
      setHistory((prev) => [...prev, { elements: elements.slice(1), action: `pop ${value} (top)` }]);
      onAction?.("pop", { value });
    }
  }, [elements, structureType, onAction]);

  const peek = useCallback(() => {
    if (elements.length === 0) {
      setError("Empty");
      return;
    }
    setError(null);
    const value = structureType === "queue" ? elements[0] : elements[0]; // top/front
    onAction?.("peek", { value });
  }, [elements, structureType, onAction]);

  const pushFront = useCallback((value: number) => {
    if (structureType !== "deque") {
      setError("Operation only available for Deque");
      return;
    }
    if (elements.length >= maxSize) {
      setError("Deque overflow — max size reached");
      return;
    }
    setError(null);
    setElements((prev) => [value, ...prev]);
    setHistory((prev) => [...prev, { elements: [value, ...elements], action: `push_front ${value}` }]);
    onAction?.("push_front", { value });
  }, [elements, maxSize, structureType, onAction]);

  const popBack = useCallback(() => {
    if (structureType !== "deque") {
      setError("Operation only available for Deque");
      return;
    }
    if (elements.length === 0) {
      setError("Deque underflow — empty");
      return;
    }
    setError(null);
    const value = elements[0];
    setElements((prev) => prev.slice(1));
    setHistory((prev) => [...prev, { elements: elements.slice(1), action: `pop_front ${value}` }]);
    onAction?.("pop_front", { value });
  }, [elements, structureType, onAction]);

  const clear = useCallback(() => {
    setElements([]);
    setError(null);
    setHistory([]);
    onAction?.("clear", {});
  }, [onAction]);

  const undo = useCallback(() => {
    if (history.length === 0) return;
    const last = history[history.length - 1];
    setElements(last.elements);
    setHistory((prev) => prev.slice(0, -1));
    setError(null);
    onAction?.("undo", {});
  }, [history, onAction]);

  const structureLabels = {
    stack: { container: "Stack (top at left)", push: "Push", pop: "Pop", peek: "Peek (top)" },
    queue: { container: "Queue (front at left)", push: "Enqueue", pop: "Dequeue", peek: "Peek (front)" },
    deque: { container: "Deque (front at left, back at right)", push: "Push Back", pop: "Pop Back", peek: "Peek (front)" },
  };

  const labels = structureLabels[structureType as keyof typeof structureLabels];

  return (
    <Card tone="coding" interactive className={["max-w-3xl mx-auto", className].filter(Boolean).join(" ")}>
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="font-bold text-text-primary text-sm">{structureType.charAt(0).toUpperCase() + structureType.slice(1)} Laboratory</h3>
            <p className="text-xs text-text-muted">
              {labels.container} — observe LIFO/FIFO behavior
            </p>
          </div>
          <select
            className="text-xs font-mono text-text-muted bg-white px-2 py-1 rounded border border-border"
            value={structureType}
            onChange={(e) => onAction?.("change_structure", { structure: e.target.value })}
            disabled={sessionError !== null}
          >
            <option value="stack">Stack (LIFO)</option>
            <option value="queue">Queue (FIFO)</option>
            <option value="deque">Deque (Double-ended)</option>
          </select>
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
            {/* Visualization */}
            <div>
              <h4 className="font-bold text-text-primary text-sm mb-2">{labels.container}</h4>
              <div className="flex flex-wrap gap-2 min-h-[60px] items-center">
                {elements.length === 0 ? (
                  <div className="text-text-muted text-sm w-full text-center py-4">
                    Empty {structureType}
                  </div>
                ) : (
                  elements.map((value, index) => (
                    <MemoryCell
                      key={index}
                      address={structureType === "stack" || structureType === "deque"
                        ? index === 0
                          ? "TOP"
                          : structureType === "deque" && index === elements.length - 1
                          ? "BACK"
                          : String(index)
                        : index === 0
                        ? "FRONT"
                        : index === elements.length - 1
                        ? "BACK"
                        : String(index)}
                      value={value}
                      highlighted={index === 0}
                      completed={index === 0 && (structureType === "stack" || structureType === "queue")}
                      size="md"
                    />
                  ))
                )}
              </div>
              {structureType === "deque" && elements.length > 0 && (
                <p className="text-xs text-text-muted mt-1">
                  ← FRONT (index 0) · BACK (index {elements.length - 1}) →
                </p>
              )}
            </div>

            {/* Error */}
            {error && (
              <div className="rounded-lg border border-rose-400/30 p-3 bg-rose-500/5">
                <span className="text-xs text-rose-600">{error}</span>
              </div>
            )}

            {/* Controls */}
            <div className="flex flex-wrap gap-2">
              <Button
                variant="primary"
                size="sm"
                onClick={() => {
                  const val = prompt(`Value to ${labels.push.toLowerCase()}:`);
                  if (val !== null) push(Number(val));
                }}
                disabled={elements.length >= maxSize || sessionError !== null}
              >
                {labels.push}
              </Button>
              <Button
                variant="outline"
                size="sm"
                onClick={pop}
                disabled={elements.length === 0 || sessionError !== null}
              >
                {labels.pop}
              </Button>
              <Button
                variant="outline"
                size="sm"
                onClick={peek}
                disabled={elements.length === 0 || sessionError !== null}
              >
                {labels.peek}
              </Button>
              {structureType === "deque" && (
                <>
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => {
                      const val = prompt("Value to push front:");
                      if (val !== null) pushFront(Number(val));
                    }}
                    disabled={elements.length >= maxSize || sessionError !== null}
                  >
                    Push Front
                  </Button>
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={popBack}
                    disabled={elements.length === 0 || sessionError !== null}
                  >
                    Pop Front
                  </Button>
                </>
              )}
              <Button variant="ghost" size="sm" onClick={clear} disabled={sessionError !== null}>
                Clear
              </Button>
              <Button variant="ghost" size="sm" onClick={undo} disabled={history.length === 0 || sessionError !== null}>
                Undo
              </Button>
            </div>

            {/* History */}
            {history.length > 0 && (
              <div className="pt-4 border-t border-border">
                <h4 className="font-bold text-text-primary text-sm mb-2">Operation History</h4>
                <div className="flex flex-wrap gap-2">
                  {history.slice(-10).map((h, i) => (
                    <span
                      key={i}
                      className="px-2 py-1 rounded text-xs font-mono bg-blue-50 text-blue-700 border border-blue-200"
                    >
                      {h.action}
                    </span>
                  ))}
                </div>
              </div>
            )}
          </div>

          <div className="w-full lg:w-72 space-y-3">
            <OperationCounter label="Size" value={elements.length} tone="neutral" />
            <OperationCounter label="Capacity" value={maxSize} tone="warn" />
            <OperationCounter label="Operations" value={history.length} tone="success" />
            <div className="rounded-lg border border-border bg-surface p-3 text-[11px]">
              <div className="font-bold text-text-primary mb-2">Properties</div>
              <div className="space-y-1">
                <div><span className="text-text-muted">Type: </span><span className="font-mono text-text-primary">{structureType}</span></div>
                <div><span className="text-text-muted">Order: </span><span className="font-mono text-text-primary">{structureType === "stack" ? "LIFO" : structureType === "queue" ? "FIFO" : "Both"}</span></div>
                <div><span className="text-text-muted">Full: </span><span className="font-mono text-text-primary">{elements.length >= maxSize ? "Yes" : "No"}</span></div>
                <div><span className="text-text-muted">Empty: </span><span className="font-mono text-text-primary">{elements.length === 0 ? "Yes" : "No"}</span></div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </Card>
  );
};

export default StackQueueLab;