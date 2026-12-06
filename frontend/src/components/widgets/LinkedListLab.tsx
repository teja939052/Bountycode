import { useState, useCallback } from "react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";
import {
  Play, RefreshCw, Plus, Trash2, ArrowUp, ArrowDown, Share2
} from "lucide-react";

export interface LinkedListLabProps {
  skillId?: string;
  sessionId?: string | null;
  sessionStudentId?: string | null;
  parameters?: Record<string, unknown>;
  onAction?: (action: string, payload: Record<string, unknown>) => void;
  className?: string;
}

const DEFAULT_VALUES = [10, 20, 30, 40, 50];

const LinkedListLab = ({
  skillId,
  sessionId,
  sessionStudentId,
  parameters,
  onAction,
  className,
}: LinkedListLabProps) => {
  const [values, setValues] = useState<number[]>(
    Array.isArray(parameters?.values) ? (parameters.values as number[]).slice() : DEFAULT_VALUES
  );
  const [operation, setOperation] = useState<"traverse" | "insert" | "delete" | "search">("traverse");
  const [index, setIndex] = useState<number | null>(null);
  const [value, setValue] = useState("");
  const [target, setTarget] = useState("");
  const [searchResult, setSearchResult] = useState<{ index: number | null; found: boolean } | null>(null);
  const [output, setOutput] = useState<string[]>([]);
  const [error, setError] = useState<string | null>(null);

  const handleInsert = useCallback(() => {
    const idx = Number(index);
    const val = Number(value);
    if (index === null || isNaN(idx) || idx < 0 || idx > values.length || isNaN(val)) {
      setError("Invalid index or value");
      return;
    }
    setError(null);
    const next = [...values];
    next.splice(idx, 0, val);
    setValues(next);
    setOutput([`Inserted node with value ${val} at position ${idx}`]);
    setIndex(null);
    setValue("");
    onAction?.("insert", { index: idx, value: val, values: next });
  }, [values, index, value, onAction]);

  const handleDelete = useCallback(() => {
    const idx = Number(index);
    if (index === null || isNaN(idx) || idx < 0 || idx >= values.length) {
      setError("Invalid index");
      return;
    }
    setError(null);
    const removed = values[idx];
    const next = values.filter((_, i) => i !== idx);
    setValues(next);
    setOutput([`Deleted node with value ${removed} at position ${idx}`]);
    setIndex(null);
    onAction?.("delete", { index: idx, value: removed, values: next });
  }, [values, index, onAction]);

  const handleSearch = useCallback(() => {
    const val = Number(target);
    if (isNaN(val)) {
      setError("Enter a valid number");
      return;
    }
    setError(null);
    const foundIndex = values.indexOf(val);
    setSearchResult({ index: foundIndex, found: foundIndex >= 0 });
    setOutput([foundIndex >= 0 ? `Found ${val} at position ${foundIndex}` : `${val} not in list`]);
    setTarget("");
    onAction?.("search", { target: val, found: foundIndex >= 0, index: foundIndex });
  }, [values, target, onAction]);

  const reset = useCallback(() => {
    setValues([...DEFAULT_VALUES]);
    setOperation("traverse");
    setIndex(null);
    setValue("");
    setTarget("");
    setSearchResult(null);
    setOutput([]);
    setError(null);
    onAction?.("reset", { values: DEFAULT_VALUES });
  }, [onAction]);

  const operationLabels: Record<string, string> = {
    traverse: "Traverse",
    insert: "Insert node",
    delete: "Delete node",
    search: "Search",
  };

  return (
    <Card tone="coding" interactive className={["max-w-3xl mx-auto", className].filter(Boolean).join(" ")}>
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="font-bold text-text-primary text-sm">Linked List Laboratory</h3>
            <p className="text-xs text-text-muted">
              Nodes linked by pointers — traverse, insert, delete, search
            </p>
          </div>
          <span className="text-xs font-mono text-text-muted bg-white px-2 py-1 rounded">
            O(n) access · O(1) insert/delete at head
          </span>
        </div>
      </div>

      <div className="p-6">
        <div className="flex flex-col lg:flex-row gap-6">
          <div className="flex-1 min-w-0">
            <div className="mb-4">
              <label className="text-[10px] font-bold text-text-muted uppercase tracking-wider mb-2 block">
                Operation
              </label>
              <div className="grid grid-cols-2 gap-2">
                {(["traverse", "insert", "delete", "search"] as const).map((op) => (
                  <Button
                    key={op}
                    variant={operation === op ? "primary" : "outline"}
                    size="sm"
                    onClick={() => {
                      setOperation(op);
                      setIndex(null);
                      setSearchResult(null);
                    }}
                  >
                    {operationLabels[op]}
                  </Button>
                ))}
              </div>
            </div>

            {operation === "insert" && (
              <div className="mb-4 p-4 rounded-lg border border-border bg-white space-y-3">
                <div className="flex gap-2">
                  <input
                    type="number"
                    placeholder="position"
                    className="w-24 px-3 py-2 rounded-lg border border-border bg-white text-sm focus:outline-none focus:ring-2 focus:ring-primary"
                    value={index !== null ? String(index) : ""}
                    onChange={(e) => setIndex(Number(e.target.value) || null)}
                  />
                  <input
                    type="number"
                    placeholder="value"
                    className="w-24 px-3 py-2 rounded-lg border border-border bg-white text-sm focus:outline-none focus:ring-2 focus:ring-primary"
                    value={value}
                    onChange={(e) => setValue(e.target.value)}
                  />
                  <Button variant="primary" size="sm" onClick={handleInsert}>
                    <Plus size={12} className="mr-2" /> Insert
                  </Button>
                </div>
              </div>
            )}

            {operation === "delete" && (
              <div className="mb-4 p-4 rounded-lg border border-border bg-white space-y-3">
                <div className="flex gap-2">
                  <input
                    type="number"
                    placeholder="position"
                    className="w-32 px-3 py-2 rounded-lg border border-border bg-white text-sm focus:outline-none focus:ring-2 focus:ring-primary"
                    value={index !== null ? String(index) : ""}
                    onChange={(e) => setIndex(Number(e.target.value) || null)}
                  />
                  <Button variant="outline" size="sm" onClick={handleDelete} disabled={index === null}>
                    <Trash2 size={12} className="mr-2" /> Delete
                  </Button>
                </div>
              </div>
            )}

            {operation === "search" && (
              <div className="mb-4 p-4 rounded-lg border border-border bg-white space-y-3">
                <div className="flex gap-2">
                  <input
                    type="number"
                    placeholder="target value"
                    className="w-32 px-3 py-2 rounded-lg border border-border bg-white text-sm focus:outline-none focus:ring-2 focus:ring-primary"
                    value={target}
                    onChange={(e) => setTarget(e.target.value)}
                  />
                  <Button variant="outline" size="sm" onClick={handleSearch}>
                    Search
                  </Button>
                </div>
                {searchResult && (
                  <div className="mt-2 p-2 rounded bg-blue-50 border border-blue-200 text-[10px]">
                    {searchResult.found
                      ? `Found at position ${searchResult.index}`
                      : "Not found"}
                  </div>
                )}
              </div>
            )}

            <div className="mb-4 p-4 rounded-lg border border-border bg-white">
              <div className="flex items-center gap-4 min-h-[60px]">
                {values.map((v, i) => (
                  <div key={i} className="flex items-center gap-1">
                    <div className="w-12 h-12 rounded border border-border flex items-center justify-center font-mono text-xs bg-white">
                      {v}
                    </div>
                    {i < values.length - 1 && (
                      <div className="text-text-muted text-[10px]">→</div>
                    )}
                  </div>
                ))}
                <span className="text-text-muted text-[10px]">→ NULL</span>
              </div>
              <div className="mt-3 text-[10px] font-mono text-text-secondary">
                {values.map((v, i) => `Node[${i}]: ${v}`).join("  |  ")}
              </div>
            </div>
          </div>

          <div className="w-full lg:w-72 space-y-3">
            <div className="space-y-2">
              <div className="flex justify-between text-[10px]">
                <span className="text-text-muted">Length</span>
                <span className="font-mono text-text-primary">{values.length}</span>
              </div>
              <div className="flex justify-between text-[10px]">
                <span className="text-text-muted">Access</span>
                <span className="font-mono text-text-primary">O(n)</span>
              </div>
              <div className="flex justify-between text-[10px]">
                <span className="text-text-muted">Insert/Delete (head)</span>
                <span className="font-mono text-text-primary">O(1)</span>
              </div>
            </div>
            <div className="rounded-lg border border-border bg-surface p-3 text-[11px]">
              <div className="font-bold text-text-primary mb-2">List State</div>
              <pre className="font-mono text-sm text-text-primary bg-slate-50 p-2 rounded overflow-auto">
                [{values.join(" → ")} → null]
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

export default LinkedListLab;
