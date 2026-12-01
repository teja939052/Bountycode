import { useState, useCallback } from "react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";

interface Process {
  id: string;
  arrivalTime: number;
  burstTime: number;
  remainingTime: number;
  startTime?: number;
  endTime?: number;
  waitingTime: number;
  turnaroundTime: number;
}

interface SystemLabProps {
  skillId?: string;
  onComplete?: (correct: boolean) => void;
}

const DEFAULT_PROCESSES: Process[] = [
  { id: "P1", arrivalTime: 0, burstTime: 5, remainingTime: 5, waitingTime: 0, turnaroundTime: 0 },
  { id: "P2", arrivalTime: 1, burstTime: 3, remainingTime: 3, waitingTime: 0, turnaroundTime: 0 },
  { id: "P3", arrivalTime: 2, burstTime: 6, remainingTime: 6, waitingTime: 0, turnaroundTime: 0 },
  { id: "P4", arrivalTime: 3, burstTime: 2, remainingTime: 2, waitingTime: 0, turnaroundTime: 0 },
];

export function SystemLab({
  skillId = "cs_fundamentals.operating_systems",
  onComplete,
}: SystemLabProps) {
  const [algorithm, setAlgorithm] = useState<"fcfs" | "sjf" | "rr">("fcfs");
  const [quantum, setQuantum] = useState<number>(2);
  const [processes, setProcesses] = useState<Process[]>(DEFAULT_PROCESSES);
  const [schedule, setSchedule] = useState<Array<{ id: string; start: number; end: number }>>([]);
  const [results, setResults] = useState<Process[]>([]);
  const [simulating, setSimulating] = useState<boolean>(false);

  const [inputValue, setInputValue] = useState<string>("");
  const [error, setError] = useState<string | null>(null);

  const handlePush = useCallback(() => {
    const val = parseInt(inputValue, 10);
    if (isNaN(val)) {
      setError("Enter a valid number");
      return;
    }
    setError(null);
    setStack((prev) => [...prev, val]);
    setInputValue("");
  }, [inputValue]);

  const handlePop = useCallback(() => {
    setStack((prev) => {
      if (prev.length === 0) {
        setError("Stack is empty");
        return prev;
      }
      const rest = prev.slice(1);
      return rest;
    });
  }, []);

  const handleEnqueue = useCallback(() => {
    const val = parseInt(inputValue, 10);
    if (isNaN(val)) {
      setError("Enter a valid number");
      return;
    }
    setError(null);
    setQueue((prev) => [...prev, val]);
    setInputValue("");
  }, [inputValue]);

  const handleDequeue = useCallback(() => {
    setQueue((prev) => {
      if (prev.length === 0) {
        setError("Queue is empty");
        return prev;
      }
      return prev.slice(1);
    });
  }, []);

  const handleLinkedListInsert = useCallback(() => {
    const val = parseInt(inputValue, 10);
    if (isNaN(val)) {
      setError("Enter a valid number");
      return;
    }
    setError(null);
    setLinkedList((prev) => [...prev, val]);
    setInputValue("");
  }, [inputValue]);

  const handleLinkedListDelete = useCallback(() => {
    const val = parseInt(inputValue, 10);
    if (isNaN(val)) {
      setError("Enter a valid number");
      return;
    }
    setError(null);
    setLinkedList((prev) => prev.filter((v) => v !== val));
  }, [inputValue]);

  const handleHashInsert = useCallback(() => {
    const val = parseInt(inputValue, 10);
    if (isNaN(val)) {
      setError("Enter a valid number");
      return;
    }
    setError(null);
    setHashTable((prev) => {
      const next = new Map(prev);
      next.set(val % 10, val);
      return next;
    });
    setInputValue("");
  }, [inputValue]);

  const handleHeapInsert = useCallback(() => {
    const val = parseInt(inputValue, 10);
    if (isNaN(val)) {
      setError("Enter a valid number");
      return;
    }
    setError(null);
    setHeap((prev) => {
      const next = [...prev, val];
      let i = next.length - 1;
      while (i > 0) {
        const parent = Math.floor((i - 1) / 2);
        if (next[parent] < next[i]) {
          [next[parent], next[i]] = [next[i], next[parent]];
          i = parent;
        } else {
          break;
        }
      }
      return next;
    });
    setInputValue("");
  }, [inputValue]);

  const handleHeapExtract = useCallback(() => {
    setHeap((prev) => {
      if (prev.length === 0) {
        setError("Heap is empty");
        return prev;
      }
      if (prev.length === 1) return [];
      const root = prev[0];
      prev[0] = prev.pop()!;
      let i = 0;
      while (true) {
        const left = 2 * i + 1;
        const right = 2 * i + 2;
        let largest = i;
        if (left < prev.length && prev[left] > prev[largest]) largest = left;
        if (right < prev.length && prev[right] > prev[largest]) largest = right;
        if (largest === i) break;
        [prev[i], prev[largest]] = [prev[largest], prev[i]];
        i = largest;
      }
      return prev;
    });
  }, []);

  const handleReset = useCallback(() => {
    setStack([]);
    setQueue([]);
    setLinkedList([]);
    setHashTable(new Map());
    setHeap([]);
    setInputValue("");
    setError(null);
  }, []);

  const stackNodes = stack.map(function (val, i) {
    return (
      <VariableBox
        key={i}
        name={"[" + (stack.length - 1 - i) + "]"}
        value={val}
        readonly
        size="sm"
        showType={true}
        highlighted={i === stack.length - 1}
      />
    );
  });

  const queueNodes = queue.map(function (val, i) {
    return (
      <VariableBox
        key={i}
        name={"[" + i + "]"}
        value={val}
        readonly
        size="sm"
        showType={true}
        highlighted={i === 0}
      />
    );
  });

  const linkedNodes = linkedList.map(function (val, i) {
    return (
      <div key={i} className="flex items-center gap-2">
        <VariableBox
          key={i}
          name={"node[" + i + "]"}
          value={val}
          readonly
          size="sm"
          showType={true}
        />
        {i < linkedList.length - 1 && (
          <div className="text-xs font-mono text-text-muted">→</div>
        )}
      </div>
    );
  });

  const hashEntries = Array.from(hashTable.entries()).map(function (entry) {
    var key = entry[0];
    var val = entry[1];
    return (
      <VariableBox
        key={key}
        name={"hash(" + key + ")"}
        value={val}
        readonly
        size="sm"
        showType={true}
      />
    );
  });

  const heapNodes = heap.map(function (val, i) {
    return (
      <VariableBox
        key={i}
        name={"[" + i + "]"}
        value={val}
        readonly
        size="sm"
        showType={true}
        highlighted={i === 0}
      />
    );
  });

  const structureButtons = [ "stack", "queue", "linked_list", "hash_table", "heap" ].map(function (t) {
    return (
      <Button
        key={t}
        variant={structureType === t ? "primary" : "outline"}
        size="sm"
        onClick={function () { setStructureType(t); }}
      >
        {t.replace("_", " ").toUpperCase()}
      </Button>
    );
  });

  return (
    <Card tone="dsa" interactive className="max-w-4xl mx-auto">
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="font-bold text-text-primary text-sm">Data Structure Laboratory</h3>
            <p className="text-xs text-text-muted">
              Construct and manipulate: stacks, queues, linked lists, hash tables, heaps
            </p>
          </div>
          <div className="flex items-center gap-2">
            <span className="text-[10px] font-bold text-text-muted uppercase tracking-wider">
              Structure: {structureType.replace("_", " ").toUpperCase()}
            </span>
          </div>
        </div>
      </div>

      <div className="p-6">
        {structureButtons}

        {structureType === "stack" && (
          <div className="mb-6">
            <div className="flex items-center gap-2 mb-3">
              <p className="text-[10px] font-bold text-text-muted">LIFO - Last In, First Out</p>
              <span className="text-xs font-mono text-text-muted">push / pop / peek</span>
            </div>
            <div className="flex flex-col items-center gap-2">
              {stackNodes}
              {stack.length === 0 && (
                <span className="text-xs text-text-muted">Stack is empty</span>
              )}
            </div>
            <div className="mt-4 flex gap-2">
              <div className="flex-1">
                <input
                  className="px-2 py-1 rounded border border-border bg-white text-xs w-full"
                  type="number"
                  value={inputValue}
                  onChange={(e: any) => setInputValue(e.target.value)}
                  placeholder="Enter value"
                />
              </div>
              <Button variant="primary" size="sm" onClick={handlePush} disabled={!inputValue.trim()}>
                Push
              </Button>
              <Button variant="outline" size="sm" onClick={handlePop} disabled={stack.length === 0}>
                Pop
              </Button>
            </div>
          </div>
        )}

        {structureType === "queue" && (
          <div className="mb-6">
            <div className="flex items-center gap-2 mb-3">
              <p className="text-[10px] font-bold text-text-muted">FIFO - First In, First Out</p>
              <span className="text-xs font-mono text-text-muted">enqueue / dequeue</span>
            </div>
            <div className="flex flex-col items-center gap-2">
              {queueNodes}
              {queue.length === 0 && (
                <span className="text-xs text-text-muted">Queue is empty</span>
              )}
            </div>
            <div className="mt-4 flex gap-2">
              <div className="flex-1">
                <input
                  className="px-2 py-1 rounded border border-border bg-white text-xs w-full"
                  type="number"
                  value={inputValue}
                  onChange={(e: any) => setInputValue(e.target.value)}
                  placeholder="Enter value"
                />
              </div>
              <Button variant="primary" size="sm" onClick={handleEnqueue} disabled={!inputValue.trim()}>
                Enqueue
              </Button>
              <Button variant="outline" size="sm" onClick={handleDequeue} disabled={queue.length === 0}>
                Dequeue
              </Button>
            </div>
          </div>
        )}

        {structureType === "linked_list" && (
          <div className="mb-6">
            <div className="flex items-center gap-2 mb-3">
              <p className="text-[10px] font-bold text-text-muted">Singly Linked List</p>
              <span className="text-xs font-mono text-text-muted">nodes connected by pointers</span>
            </div>
            <div className="flex flex-col items-center gap-2">
              {linkedNodes}
              {linkedList.length === 0 && (
                <span className="text-xs text-text-muted">Linked list is empty</span>
              )}
            </div>
            <div className="mt-4 flex gap-2">
              <div className="flex-1">
                <input
                  className="px-2 py-1 rounded border border-border bg-white text-xs w-full"
                  type="number"
                  value={inputValue}
                  onChange={(e: any) => setInputValue(e.target.value)}
                  placeholder="Enter value"
                />
              </div>
              <Button variant="primary" size="sm" onClick={handleLinkedListInsert} disabled={!inputValue.trim()}>
                Insert
              </Button>
              <Button variant="outline" size="sm" onClick={handleLinkedListDelete} disabled={!inputValue.trim()}>
                Delete Value
              </Button>
            </div>
          </div>
        )}

        {structureType === "hash_table" && (
          <div className="mb-6">
            <div className="flex items-center gap-2 mb-3">
              <p className="text-[10px] font-bold text-text-muted">Hash Table (key → value)</p>
              <span className="text-xs font-mono text-text-muted">hash(key) = key % 10</span>
            </div>
            <div className="grid grid-cols-2 gap-2">
              {hashEntries}
            </div>
            {hashTable.size === 0 && (
              <span className="text-xs text-text-muted">Hash table is empty</span>
            )}
            <div className="mt-4 flex gap-2">
              <div className="flex-1">
                <input
                  className="px-2 py-1 rounded border border-border bg-white text-xs w-full"
                  type="number"
                  value={inputValue}
                  onChange={(e: any) => setInputValue(e.target.value)}
                  placeholder="Enter value"
                />
              </div>
              <Button variant="primary" size="sm" onClick={handleHashInsert} disabled={!inputValue.trim()}>
                Insert
              </Button>
            </div>
          </div>
        )}

        {structureType === "heap" && (
          <div className="mb-6">
            <div className="flex items-center gap-2 mb-3">
              <p className="text-[10px] font-bold text-text-muted">Max Heap</p>
              <span className="text-xs font-mono text-text-muted">parent ≥ children</span>
            </div>
            <div className="flex flex-col items-center gap-2">
              {heapNodes}
              {heap.length === 0 && (
                <span className="text-xs text-text-muted">Heap is empty</span>
              )}
            </div>
            <div className="mt-4 flex gap-2">
              <div className="flex-1">
                <input
                  className="px-2 py-1 rounded border border-border bg-white text-xs w-full"
                  type="number"
                  value={inputValue}
                  onChange={(e: any) => setInputValue(e.target.value)}
                  placeholder="Enter value"
                />
              </div>
              <Button variant="primary" size="sm" onClick={handleHeapInsert} disabled={!inputValue.trim()}>
                Insert
              </Button>
              <Button variant="outline" size="sm" onClick={handleHeapExtract} disabled={heap.length === 0}>
                Extract Max
              </Button>
            </div>
          </div>
        )}

        <div className="mt-6 flex gap-2">
          <Button variant="outline" size="sm" onClick={handleReset}>
            Reset
          </Button>
          <Button variant="primary" size="sm" onClick={function () { setCompleted(true); }}>
            Complete
          </Button>
        </div>

        {error && (
          <div className="mt-4 rounded-lg border border-rose-400/30 p-3 bg-rose-500/5">
            <span className="text-xs text-rose-600">{error}</span>
          </div>
        )}
      </div>
    </Card>
  );
}

export default DataStructureLab;
