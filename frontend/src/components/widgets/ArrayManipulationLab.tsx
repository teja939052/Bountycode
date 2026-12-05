import { useState, useCallback, useMemo } from "react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";
import {
  ArrayCell,
  OperationCounter,
} from "@/components/visual-primitives";
import { Play, RefreshCw, Plus, Trash2, Search } from "lucide-react";

export interface ArrayManipulationLabProps {
  skillId?: string;
  sessionId?: string | null;
  sessionStudentId?: string | null;
  parameters?: Record<string, unknown>;
  onAction?: (action: string, payload: Record<string, unknown>) => void;
  className?: string;
}

const DEFAULT_ARRAY = [10, 20, 30, 40, 50];

const ArrayManipulationLab = ({
  skillId,
  sessionId,
  sessionStudentId,
  parameters,
  onAction,
  className,
}: ArrayManipulationLabProps) => {
  const [array, setArray] = useState<number[]>(
    Array.isArray(parameters?.array) ? (parameters.array as number[]).slice() : DEFAULT_ARRAY
  );
  const [operation, setOperation] = useState<"traverse" | "insert" | "delete" | "search" | "update">("traverse");
  const [index, setIndex] = useState<number | null>(null);
  const [value, setValue] = useState("");
  const [target, setTarget] = useState("");
  const [searchResult, setSearchResult] = useState<{ index: number | null; found: boolean } | null>(null);
  const [output, setOutput] = useState<string[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [completed, setCompleted] = useState(false);

  const traverseArray = useCallback(() => {
    setOutput(array.map((v, i) => `arr[${i}] = ${v}`));
    setSearchResult(null);
  }, [array]);

  const handleInsert = useCallback(() => {
    const idx = Number(index);
    const val = Number(value);
    if (index === null || isNaN(idx) || idx < 0 || idx > array.length || isNaN(val)) {
      setError("Invalid index or value");
      return;
    }
    setError(null);
    const next = [...array];
    next.splice(idx, 0, val);
    setArray(next);
    setOutput([`Inserted ${val} at index ${idx}`]);
    setIndex(null);
    setValue("");
    onAction?.("insert", { index: idx, value: val, array: next });
  }, [array, index, value, onAction]);

  const handleDelete = useCallback(() => {
    const idx = Number(index);
    if (index === null || isNaN(idx) || idx < 0 || idx >= array.length) {
      setError("Invalid index");
      return;
    }
    setError(null);
    const removed = array[idx];
    const next = array.filter((_, i) => i !== idx);
    setArray(next);
    setOutput([`Deleted ${removed} at index ${idx}`]);
    setIndex(null);
    onAction?.("delete", { index: idx, value: removed, array: next });
  }, [array, index, onAction]);

  const handleSearch = useCallback(() => {
    const val = Number(target);
    if (isNaN(val)) {
      setError("Enter a valid number");
      return;
    }
    setError(null);
    const foundIndex = array.indexOf(val);
    setSearchResult({ index: foundIndex, found: foundIndex >= 0 });
    setOutput([foundIndex >= 0 ? `Found ${val} at index ${foundIndex}` : `${val} not in array`]);
    setTarget("");
    onAction?.("search", { target: val, found: foundIndex >= 0, index: foundIndex });
  }, [array, target, onAction]);

  const handleUpdate = useCallback(() => {
    const idx = Number(index);
    const val = Number(value);
    if (index === null || isNaN(idx) || idx < 0 || idx >= array.length || isNaN(val)) {
      setError("Invalid index or value");
      return;
    }
    setError(null);
    const next = [...array];
    const old = next[idx];
    next[idx] = val;
    setArray(next);
    setOutput([`Updated arr[${idx}]: ${old} → ${val}`]);
    setIndex(null);
    setValue("");
    onAction?.("update", { index: idx, oldValue: old, newValue: val, array: next });
  }, [array, index, value, onAction]);

  const reset = useCallback(() => {
    setArray([...DEFAULT_ARRAY]);
    setOperation("traverse");
    setIndex(null);
    setValue("");
    setTarget("");
    setSearchResult(null);
    setOutput([]);
    setError(null);
    setCompleted(false);
    onAction?.("reset", { array: DEFAULT_ARRAY });
  }, [onAction]);

  const isSorted = useMemo(() => {
    for (let i = 1; i < array.length; i++) {
      if (array[i] < array[i - 1]) return false;
    }
    return true;
  }, [array]);

  const operationLabels: Record<string, string> = {
    traverse: "Traverse",
    insert: "Insert",
    delete: "Delete",
    search: "Search",
    update: "Update",
  };

  return (
    <Card tone="coding" interactive className={["max-w-3xl mx-auto", className].filter(Boolean).join(" ")}>
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="font-bold text-text-primary text-sm">Array Manipulation Laboratory</h3>
            <p className="text-xs text-text-muted">
              Insert, delete, search, update — observe index shifts and time complexity
            </p>
          </div>
          <span className="text-xs font-mono text-text-muted bg-white px-2 py-1 rounded">
            O(1) access · O(n) insert/delete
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
              <div className="grid grid-cols-3 gap-2">
                {(["traverse", "insert", "delete", "search", "update"] as const).map((op) => (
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

            {operation === "traverse" && (
              <div className="mb-4 p-4 rounded-lg border border-border bg-white">
                <Button variant="outline" size="sm" onClick={traverseArray}>
                  <Play size={12} className="mr-2" /> Traverse Array
                </Button>
                <div className="mt-3 space-y-1">
                  {output.map((line, i) => (
                    <div key={i} className="text-[10px] font-mono text-text-secondary">
                      {line}
                    </div>
                  ))}
                </div>
              </div>
            )}

            {operation === "insert" && (
              <div className="mb-4 p-4 rounded-lg border border-border bg-white space-y-3">
                <div className="flex gap-2">
                  <input
                    type="number"
                    placeholder="index"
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
                    placeholder="index"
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
                    <Search size={12} className="mr-2" /> Search
                  </Button>
                </div>
                {searchResult && (
                  <div className="mt-2 p-2 rounded bg-blue-50 border border-blue-200 text-[10px]">
                    {searchResult.found
                      ? `Found at index ${searchResult.index}`
                      : "Not found"}
                  </div>
                )}
              </div>
            )}

            {operation === "update" && (
              <div className="mb-4 p-4 rounded-lg border border-border bg-white space-y-3">
                <div className="flex gap-2">
                  <input
                    type="number"
                    placeholder="index"
                    className="w-24 px-3 py-2 rounded-lg border border-border bg-white text-sm focus:outline-none focus:ring-2 focus:ring-primary"
                    value={index !== null ? String(index) : ""}
                    onChange={(e) => setIndex(Number(e.target.value) || null)}
                  />
                  <input
                    type="number"
                    placeholder="new value"
                    className="w-24 px-3 py-2 rounded-lg border border-border bg-white text-sm focus:outline-none focus:ring-2 focus:ring-primary"
                    value={value}
                    onChange={(e) => setValue(e.target.value)}
                  />
                  <Button variant="primary" size="sm" onClick={handleUpdate}>
                    Update
                  </Button>
                </div>
              </div>
            )}
          </div>

          <div className="w-full lg:w-72 space-y-3">
            <div className="h-48 flex items-end gap-1 border-b border-border pb-2">
              {array.map((v, i) => (
                <ArrayCell
                  key={i}
                  value={v}
                  index={i}
                  highlighted={index !== null && i === Number(index)}
                  active={false}
                  pivot={false}
                  compared={false}
                  sorted={false}
                />
              ))}
            </div>
            <div className="space-y-2">
              <OperationCounter label="Length" value={array.length} tone="neutral" />
              <OperationCounter label="Sorted" value={isSorted ? 1 : 0} tone={isSorted ? "success" : "warn"} />
            </div>
            <div className="rounded-lg border border-border bg-surface p-3 text-[11px]">
              <div className="font-bold text-text-primary mb-2">Array State</div>
              <pre className="font-mono text-sm text-text-primary bg-slate-50 p-2 rounded overflow-auto">
                [{array.join(", ")}]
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

export default ArrayManipulationLab;
