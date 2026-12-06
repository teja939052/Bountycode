import { useState, useCallback, useMemo } from "react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";
import {
  MemoryCell,
  PointerArrow,
  VariableBox,
  OperationCounter,
} from "@/components/visual-primitives";

const POINTERLAB = ({
  skillId,
  sessionId,
  sessionStudentId,
  parameters,
  onAction,
  className,
}: {
  skillId?: string;
  sessionId?: string | null;
  sessionStudentId?: string | null;
  parameters?: Record<string, unknown>;
  onAction?: (action: string, payload: Record<string, unknown>) => void;
  className?: string;
}) => {
  const arraySize = Math.max(1, Math.min(64, Math.trunc(Number(parameters?.array_size) || 5)));
  const elementSize = Math.max(1, Math.min(64, Math.trunc(Number(parameters?.element_size) || 4)));
  const baseAddress = Number(parameters?.base_address) || 1000;
  const initialValues = Array.isArray(parameters?.initial_values)
    ? (parameters.initial_values as number[]).slice(0, arraySize)
    : Array.from({ length: arraySize }, (_, i) => i * 10);

  const [memory, setMemory] = useState<Record<number, number>>({});
  const [pointers, setPointers] = useState<Record<string, { address: number | null; value: number | null }>>({});
  const [output, setOutput] = useState<string[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [history, setHistory] = useState<string[]>([]);

  const isScored = parameters?.scored === true;
  const sessionError = isScored && (!sessionId || !sessionStudentId)
    ? "This scored activity requires an authorized server session. Please refresh the lesson."
    : null;

  // Initialize memory
  const initMemory = useCallback(() => {
    const mem: Record<number, number> = {};
    for (let i = 0; i < arraySize; i++) {
      mem[baseAddress + i * elementSize] = initialValues[i] ?? 0;
    }
    setMemory(mem);
  }, [arraySize, elementSize, baseAddress, initialValues.join(",")]);

  const validateAddress = useCallback((addr: number): string | null => {
    if (addr < baseAddress || addr >= baseAddress + arraySize * elementSize) {
      return `Address ${addr} is outside array bounds`;
    }
    if ((addr - baseAddress) % elementSize !== 0) {
      return `Address ${addr} is not aligned to element size ${elementSize}`;
    }
    return null;
  }, [baseAddress, arraySize, elementSize]);

  const allocatePointer = useCallback((name: string) => {
    if (!name) return;
    if (pointers[name]) {
      setError(`Pointer ${name} already exists`);
      return;
    }
    setPointers((prev) => ({ ...prev, [name]: { address: null, value: null } }));
    setHistory((prev) => [...prev, `Allocated pointer ${name}`]);
    onAction?.("allocate_pointer", { name });
  }, [pointers, onAction]);

  const assignAddress = useCallback((name: string, address: number) => {
    const err = validateAddress(address);
    if (err) {
      setError(err);
      return;
    }
    if (!pointers[name]) {
      setError(`Pointer ${name} not declared`);
      return;
    }
    setPointers((prev) => ({
      ...prev,
      [name]: { ...prev[name], address },
    }));
    setHistory((prev) => [...prev, `Pointer ${name} = 0x${address.toString(16)}`]);
    onAction?.("assign_pointer_address", { name, address });
  }, [pointers, validateAddress, onAction]);

  const dereferenceRead = useCallback((name: string, targetVar: string) => {
    if (!pointers[name]) {
      setError(`Pointer ${name} not declared`);
      return;
    }
    const addr = pointers[name].address;
    if (addr === null) {
      setError(`Pointer ${name} is NULL`);
      return;
    }
    if (!memory.hasOwnProperty(addr)) {
      setError(`Pointer ${name} points to invalid address`);
      return;
    }
    const value = memory[addr];
    setPointers((prev) => ({
      ...prev,
      [name]: { ...prev[name], value },
    }));
    setOutput((prev) => [...prev, `*${name} = ${value}`]);
    setHistory((prev) => [...prev, `Read *${name} = ${value} from 0x${addr.toString(16)}`]);
    onAction?.("dereference_read", { name, address: addr, value });
  }, [pointers, memory, onAction]);

  const dereferenceWrite = useCallback((name: string, value: number) => {
    if (!pointers[name]) {
      setError(`Pointer ${name} not declared`);
      return;
    }
    const addr = pointers[name].address;
    if (addr === null) {
      setError(`Pointer ${name} is NULL`);
      return;
    }
    if (!memory.hasOwnProperty(addr)) {
      setError(`Pointer ${name} points to invalid address`);
      return;
    }
    setMemory((prev) => ({ ...prev, [addr]: value }));
    setHistory((prev) => [...prev, `Write *${name} = ${value} to 0x${addr.toString(16)}`]);
    onAction?.("dereference_write", { name, address: addr, value });
  }, [pointers, memory, onAction]);

  const pointerIncrement = useCallback((name: string) => {
    if (!pointers[name]) {
      setError(`Pointer ${name} not declared`);
      return;
    }
    const addr = pointers[name].address;
    if (addr === null) {
      setError(`Pointer ${name} is NULL`);
      return;
    }
    const newAddr = addr + elementSize;
    const err = validateAddress(newAddr);
    if (err) {
      setError(err);
      return;
    }
    setPointers((prev) => ({
      ...prev,
      [name]: { ...prev[name], address: newAddr },
    }));
    setHistory((prev) => [...prev, `Pointer ${name}++ → 0x${newAddr.toString(16)}`]);
    onAction?.("pointer_increment", { name, oldAddress: addr, newAddress: newAddr });
  }, [pointers, elementSize, validateAddress, onAction]);

  const pointerDecrement = useCallback((name: string) => {
    if (!pointers[name]) {
      setError(`Pointer ${name} not declared`);
      return;
    }
    const addr = pointers[name].address;
    if (addr === null) {
      setError(`Pointer ${name} is NULL`);
      return;
    }
    const newAddr = addr - elementSize;
    if (newAddr < baseAddress) {
      setError("Pointer decremented before array start");
      return;
    }
    setPointers((prev) => ({
      ...prev,
      [name]: { ...prev[name], address: newAddr },
    }));
    setHistory((prev) => [...prev, `Pointer ${name}-- → 0x${newAddr.toString(16)}`]);
    onAction?.("pointer_decrement", { name, oldAddress: addr, newAddress: newAddr });
  }, [pointers, elementSize, baseAddress, onAction]);

  const reset = useCallback(() => {
    initMemory();
    setPointers({});
    setOutput([]);
    setError(null);
    setHistory([]);
    onAction?.("reset", {});
  }, [initMemory, onAction]);

  const sortedMemory = useMemo(() => {
    return Object.entries(memory).sort(([a], [b]) => Number(a) - Number(b));
  }, [memory]);

  const pointerStates = useMemo(() => {
    const result: Record<string, { address: number | null; value: number | null }> = {};
    for (const name of Object.keys(pointers)) {
      result[name] = { ...pointers[name] };
    }
    return result;
  }, [pointers]);

  return (
    <Card tone="coding" interactive className={["max-w-4xl mx-auto", className].filter(Boolean).join(" ")}>
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="font-bold text-text-primary text-sm">C Pointer Arithmetic Laboratory</h3>
            <p className="text-xs text-text-muted">
              Manipulate pointers, dereference, and observe memory layout
            </p>
          </div>
          <span className="text-xs font-mono text-text-muted bg-white px-2 py-1 rounded">
            Array: {arraySize} × {elementSize} bytes @ 0x{baseAddress.toString(16)}
          </span>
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
            {/* Memory visualization */}
            <div>
              <h4 className="font-bold text-text-primary text-sm mb-2">Memory (address → value)</h4>
              <div className="flex flex-wrap gap-2">
                {sortedMemory.map(([addrStr, value]) => {
                  const addr = Number(addrStr);
                  return (
                    <MemoryCell
                      key={addr}
                      address={`0x${addr.toString(16)}`}
                      value={value}
                      highlighted={addr === baseAddress}
                      size="sm"
                    />
                  );
                })}
              </div>
            </div>

            {/* Pointer controls */}
            <div className="p-4 rounded-lg border border-border bg-white">
              <h4 className="font-bold text-text-primary text-sm mb-2">Pointer Operations</h4>
              <div className="space-y-3">
                <div>
                  <label className="text-[10px] font-bold text-text-muted uppercase tracking-wider mb-1 block">
                    Pointer Name
                  </label>
                  <input
                    type="text"
                    placeholder="e.g., ptr1"
                    className="w-full px-2 py-1 rounded border border-border bg-white text-sm text-text-primary focus:outline-none focus:ring-2 focus:ring-primary"
                    disabled={sessionError !== null}
                  />
                </div>
                <div className="flex gap-2">
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => {
                      const name = prompt("Pointer name:");
                      if (name) allocatePointer(name);
                    }}
                    disabled={sessionError !== null}
                  >
                    Allocate Pointer
                  </Button>
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => {
                      const name = prompt("Pointer name:");
                      const addr = prompt("Address (hex or decimal):");
                      if (name && addr) assignAddress(name, parseInt(addr.startsWith("0x") ? addr.slice(2) : addr, addr.startsWith("0x") ? 16 : 10));
                    }}
                    disabled={sessionError !== null || Object.keys(pointers).length === 0}
                  >
                    Assign Address
                  </Button>
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => {
                      const name = prompt("Pointer name:");
                      if (name) dereferenceRead(name, name);
                    }}
                    disabled={sessionError !== null || Object.keys(pointers).length === 0}
                  >
                    Read *ptr
                  </Button>
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => {
                      const name = prompt("Pointer name:");
                      const val = prompt("Value:");
                      if (name && val) dereferenceWrite(name, Number(val));
                    }}
                    disabled={sessionError !== null || Object.keys(pointers).length === 0}
                  >
                    Write *ptr
                  </Button>
                </div>
                <div className="flex gap-2">
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => {
                      const name = prompt("Pointer name:");
                      if (name) pointerIncrement(name);
                    }}
                    disabled={sessionError !== null || Object.keys(pointers).length === 0}
                  >
                    ptr++
                  </Button>
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => {
                      const name = prompt("Pointer name:");
                      if (name) pointerDecrement(name);
                    }}
                    disabled={sessionError !== null || Object.keys(pointers).length === 0}
                  >
                    ptr--
                  </Button>
                  <Button variant="ghost" size="sm" onClick={reset}>
                    Reset
                  </Button>
                </div>
              </div>
            </div>

            {/* Pointer states */}
            <div>
              <h4 className="font-bold text-text-primary text-sm mb-2">Pointer States</h4>
              <div className="space-y-2">
                {Object.keys(pointers).length === 0 ? (
                  <span className="text-text-muted text-sm">No pointers allocated</span>
                ) : (
                  Object.entries(pointerStates).map(([name, state]) => (
                    <div
                      key={name}
                      className="flex flex-col gap-1 p-3 rounded-lg border border-border bg-white min-w-[200px]"
                    >
                      <div className="flex items-center gap-2">
                        <span className="font-mono font-bold text-text-primary">{name}</span>
                        <span className="text-[10px] text-text-muted px-2 py-0.5 rounded bg-primary/10 text-primary">
                          pointer
                        </span>
                      </div>
                      <VariableBox
                        name="address"
                        value={state.address === null ? "NULL" : `0x${state.address.toString(16)}`}
                      />
                      {state.value !== null && (
                        <VariableBox name="*value" value={state.value} highlighted />
                      )}
                    </div>
                  ))
                )}
              </div>
            </div>

            {/* Output */}
            <div>
              <h4 className="font-bold text-text-primary text-sm mb-2">Output</h4>
              <pre className="font-mono text-sm text-text-primary bg-slate-50 p-3 rounded min-h-[60px]">
                {output.length === 0 ? "(no output)" : output.join("\n")}
              </pre>
            </div>

            {error && (
              <div className="rounded-lg border border-rose-400/30 p-3 bg-rose-500/5">
                <span className="text-xs text-rose-600">{error}</span>
              </div>
            )}
          </div>

          <div className="w-full lg:w-72 space-y-3">
            <OperationCounter label="Memory cells" value={Object.keys(memory).length} tone="neutral" />
            <OperationCounter label="Pointers" value={Object.keys(pointers).length} tone="warn" />
            <OperationCounter label="Output lines" value={output.length} tone="success" />
            <div className="rounded-lg border border-border bg-surface p-3 text-[11px]">
              <div className="font-bold text-text-primary mb-2">Memory Layout</div>
              <div className="font-mono text-text-secondary">
                Base: 0x{baseAddress.toString(16)}<br />
                Size: {arraySize} × {elementSize} = {arraySize * elementSize} bytes<br />
                Range: 0x{baseAddress.toString(16)} – 0x{(baseAddress + arraySize * elementSize - 1).toString(16)}
              </div>
            </div>
          </div>
        </div>
      </div>
    </Card>
  );
};

export default POINTERLAB;