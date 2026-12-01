import { useState, useCallback, useMemo } from "react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";
import {
  MemoryCell,
  PointerArrow,
  VariableBox,
  OperationCounter,
} from "@/components/visual-primitives";

export interface MemoryPointerLabProps {
  skillId?: string;
  sessionId?: string | null;
  sessionStudentId?: string | null;
  parameters?: Record<string, unknown>;
  onAction?: (action: string, payload: Record<string, unknown>) => void;
  className?: string;
}

const DEFAULT_ARRAY_SIZE = 5;
const DEFAULT_ELEMENT_SIZE = 4;
const DEFAULT_BASE_ADDRESS = 1000;

const CMemoryLab = ({
  skillId,
  sessionId,
  sessionStudentId,
  parameters,
  onAction,
  className,
}: MemoryPointerLabProps) => {
  const arraySize = Number(parameters?.array_size) || DEFAULT_ARRAY_SIZE;
  const elementSize = Number(parameters?.element_size) || DEFAULT_ELEMENT_SIZE;
  const baseAddress = Number(parameters?.base_address) || DEFAULT_BASE_ADDRESS;
  const initialValues = Array.isArray(parameters?.initial_values)
    ? (parameters.initial_values as number[]).slice(0, arraySize)
    : Array.from({ length: arraySize }, (_, i) => i * 10);

  const [memory, setMemory] = useState<Record<number, number>>({});
  const [variables, setVariables] = useState<Record<string, number | null>>({});
  const [pointerVars, setPointerVars] = useState<Set<string>>(new Set());
  const [output, setOutput] = useState<string[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [history, setHistory] = useState<Array<{
    memory: Record<number, number>;
    variables: Record<string, number | null>;
    pointerVars: Set<string>;
    output: string[];
  }>>([]);

  const isScored = parameters?.scored === true;
  const sessionError = isScored && (!sessionId || !sessionStudentId)
    ? "This scored activity requires an authorized server session. Please refresh the lesson."
    : null;

  // Initialize memory
  useMemo(() => {
    const mem: Record<number, number> = {};
    for (let i = 0; i < arraySize; i++) {
      const addr = baseAddress + i * elementSize;
      mem[addr] = initialValues[i] ?? 0;
    }
    setMemory(mem);
  }, [arraySize, elementSize, baseAddress, initialValues.join(",")]);

  const validateAddress = useCallback((addr: number) => {
    if (addr < baseAddress || addr >= baseAddress + arraySize * elementSize) {
      return `Address ${addr} is outside array bounds [${baseAddress}, ${baseAddress + arraySize * elementSize})`;
    }
    if ((addr - baseAddress) % elementSize !== 0) {
      return `Address ${addr} is not aligned to element size ${elementSize}`;
    }
    return null;
  }, [baseAddress, arraySize, elementSize]);

  const declarePointer = useCallback((name: string) => {
    if (!name) return;
    setPointerVars((prev) => {
      const next = new Set(prev);
      next.add(name);
      return next;
    });
    setVariables((prev) => ({ ...prev, [name]: null }));
    setHistory((prev) => [...prev, { memory, variables: { ...variables, [name]: null }, pointerVars: new Set(prev.pointerVars).add(name), output }]);
    onAction?.("declare_pointer", { name });
  }, [memory, variables, output, onAction]);

  const assignPointer = useCallback((name: string, address: number) => {
    const err = validateAddress(address);
    if (err) {
      setError(err);
      return;
    }
    if (!pointerVars.has(name)) {
      setError(`Variable '${name}' is not declared as a pointer`);
      return;
    }
    setVariables((prev) => ({ ...prev, [name]: address }));
    setHistory((prev) => [...prev, { memory, variables: { ...variables, [name]: address }, pointerVars, output }]);
    onAction?.("assign_pointer", { name, address });
  }, [pointerVars, memory, variables, output, validateAddress, onAction]);

  const dereferenceRead = useCallback((name: string, targetVar: string) => {
    if (!pointerVars.has(name)) {
      setError(`Variable '${name}' is not a pointer`);
      return;
    }
    const addr = variables[name];
    if (addr === null || addr === undefined) {
      setError(`Pointer '${name}' is uninitialized (NULL)`);
      return;
    }
    if (!memory.hasOwnProperty(addr)) {
      setError(`Pointer '${name}' points to invalid address ${addr}`);
      return;
    }
    setVariables((prev) => ({ ...prev, [targetVar]: memory[addr] }));
    setHistory((prev) => [...prev, { memory, variables: { ...variables, [targetVar]: memory[addr] }, pointerVars, output }]);
    onAction?.("dereference_read", { name, targetVar, value: memory[addr] });
  }, [pointerVars, memory, variables, output, onAction]);

  const dereferenceWrite = useCallback((name: string, value: number) => {
    if (!pointerVars.has(name)) {
      setError(`Variable '${name}' is not a pointer`);
      return;
    }
    const addr = variables[name];
    if (addr === null || addr === undefined) {
      setError(`Pointer '${name}' is uninitialized (NULL)`);
      return;
    }
    if (!memory.hasOwnProperty(addr)) {
      setError(`Pointer '${name}' points to invalid address ${addr}`);
      return;
    }
    setMemory((prev) => ({ ...prev, [addr]: value }));
    setHistory((prev) => [...prev, { memory: { ...memory, [addr]: value }, variables, pointerVars, output }]);
    onAction?.("dereference_write", { name, address: addr, value });
  }, [pointerVars, memory, variables, output, onAction]);

  const pointerIncrement = useCallback((name: string) => {
    if (!pointerVars.has(name)) {
      setError(`Variable '${name}' is not a pointer`);
      return;
    }
    const addr = variables[name];
    if (addr === null || addr === undefined) {
      setError(`Pointer '${name}' is uninitialized (NULL)`);
      return;
    }
    const newAddr = addr + elementSize;
    const err = validateAddress(newAddr);
    if (err) {
      setError(err);
      return;
    }
    setVariables((prev) => ({ ...prev, [name]: newAddr }));
    setHistory((prev) => [...prev, { memory, variables: { ...variables, [name]: newAddr }, pointerVars, output }]);
    onAction?.("pointer_increment", { name, oldAddress: addr, newAddress: newAddr });
  }, [pointerVars, variables, memory, output, elementSize, validateAddress, onAction]);

  const pointerDecrement = useCallback((name: string) => {
    if (!pointerVars.has(name)) {
      setError(`Variable '${name}' is not a pointer`);
      return;
    }
    const addr = variables[name];
    if (addr === null || addr === undefined) {
      setError(`Pointer '${name}' is uninitialized (NULL)`);
      return;
    }
    const newAddr = addr - elementSize;
    if (newAddr < baseAddress) {
      setError(`Pointer '${name}' decremented before array start`);
      return;
    }
    setVariables((prev) => ({ ...prev, [name]: newAddr }));
    setHistory((prev) => [...prev, { memory, variables: { ...variables, [name]: newAddr }, pointerVars, output }]);
    onAction?.("pointer_decrement", { name, oldAddress: addr, newAddress: newAddr });
  }, [pointerVars, variables, memory, output, baseAddress, validateAddress, onAction]);

  const printValue = useCallback((name: string) => {
    if (!variables.hasOwnProperty(name)) {
      setError(`Variable '${name}' not declared`);
      return;
    }
    const val = variables[name];
    setOutput((prev) => [...prev, `${name} = ${val}`]);
    onAction?.("print_value", { name, value: val });
  }, [variables, output, onAction]);

  const printAddress = useCallback((name: string) => {
    if (!pointerVars.has(name)) {
      setError(`Variable '${name}' is not a pointer`);
      return;
    }
    const addr = variables[name];
    setOutput((prev) => [...prev, `${name} = ${addr} (0x${addr?.toString(16) || "NULL"})`]);
    onAction?.("print_address", { name, address: addr });
  }, [pointerVars, variables, output, onAction]);

  const reset = useCallback(() => {
    const mem: Record<number, number> = {};
    for (let i = 0; i < arraySize; i++) {
      const addr = baseAddress + i * elementSize;
      mem[addr] = initialValues[i] ?? 0;
    }
    setMemory(mem);
    setVariables({});
    setPointerVars(new Set());
    setOutput([]);
    setError(null);
    setHistory([]);
    onAction?.("reset", {});
  }, [arraySize, elementSize, baseAddress, initialValues, onAction]);

  const sortedMemory = useMemo(() => {
    return Object.entries(memory).sort(([a], [b]) => Number(a) - Number(b));
  }, [memory]);

  const pointerStates = useMemo(() => {
    const result: Record<string, { address: number | null; value: number | null; isNull: boolean }> = {};
    for (const name of pointerVars) {
      const addr = variables[name];
      result[name] = {
        address: addr ?? null,
        value: addr !== null && addr !== undefined && memory.hasOwnProperty(addr) ? memory[addr] : null,
        isNull: addr === null || addr === undefined,
      };
    }
    return result;
  }, [pointerVars, variables, memory]);

  return (
    <Card tone="coding" interactive className={["max-w-4xl mx-auto", className].filter(Boolean).join(" ")}>
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="font-bold text-text-primary text-sm">C Memory & Pointers Laboratory</h3>
            <p className="text-xs text-text-muted">
              Manipulate memory addresses, pointers, and dereferencing — visualize the C memory model
            </p>
          </div>
          <span className="text-xs font-mono text-text-muted bg-white px-2 py-1 rounded">
            Array: {arraySize} elements × {elementSize} bytes @ 0x{baseAddress.toString(16)}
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
                  const isBase = addr === baseAddress;
                  const index = (addr - baseAddress) / elementSize;
                  return (
                    <MemoryCell
                      key={addr}
                      address={isBase ? `0x${addr.toString(16)} [0]` : `0x${addr.toString(16)} [${index}]`}
                      value={value}
                      highlighted={isBase}
                      completed={false}
                      size="sm"
                    />
                  );
                })}
              </div>
            </div>

            {/* Pointer variables */}
            <div>
              <h4 className="font-bold text-text-primary text-sm mb-2">Pointer Variables</h4>
              <div className="flex flex-wrap gap-2">
                {pointerVars.size === 0 ? (
                  <span className="text-text-muted text-sm">No pointers declared</span>
                ) : (
                  Array.from(pointerVars).map((name) => {
                    const state = pointerStates[name];
                    return (
                      <div key={name} className="flex flex-col gap-1 p-3 rounded-lg border border-border bg-white min-w-[200px]">
                        <div className="flex items-center gap-2">
                          <span className="font-mono font-bold text-text-primary">{name}</span>
                          <span className="text-[10px] text-text-muted px-2 py-0.5 rounded bg-primary/10 text-primary">
                            pointer
                          </span>
                        </div>
                        <VariableBox name="address" value={state.isNull ? "NULL" : `0x${state.address!.toString(16)}`} />
                        {state.value !== null && (
                          <VariableBox name="*value" value={state.value} highlighted />
                        )}
                      </div>
                    );
                  })
                )}
              </div>
            </div>

            {/* Scalar variables */}
            <div>
              <h4 className="font-bold text-text-primary text-sm mb-2">Scalar Variables</h4>
              <div className="flex flex-wrap gap-2">
                {Object.entries(variables)
                  .filter(([name]) => !pointerVars.has(name))
                  .map(([name, value]) => (
                    <VariableBox key={name} name={name} value={value ?? "—"} />
                  ))}
                {Object.keys(variables).filter((n) => !pointerVars.has(n)).length === 0 && (
                  <span className="text-text-muted text-sm">No scalar variables</span>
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

            {/* Controls */}
            <div className="flex flex-wrap gap-2 pt-2">
              <Button variant="outline" size="sm" onClick={() => declarePointer(prompt("Pointer name:") || "")} disabled={sessionError !== null}>
                Declare Pointer
              </Button>
              <Button variant="outline" size="sm" onClick={() => {
                const name = prompt("Pointer name:");
                const addr = prompt("Address (hex or decimal):");
                if (name && addr) assignPointer(name, parseInt(addr.startsWith("0x") ? addr.slice(2) : addr, addr.startsWith("0x") ? 16 : 10));
              }} disabled={sessionError !== null || pointerVars.size === 0}>
                Assign Pointer
              </Button>
              <Button variant="outline" size="sm" onClick={() => {
                const name = prompt("Pointer name:");
                const target = prompt("Target variable name:");
                if (name && target) dereferenceRead(name, target);
              }} disabled={sessionError !== null || pointerVars.size === 0}>
                Read *ptr
              </Button>
              <Button variant="outline" size="sm" onClick={() => {
                const name = prompt("Pointer name:");
                const val = prompt("Value:");
                if (name && val) dereferenceWrite(name, Number(val));
              }} disabled={sessionError !== null || pointerVars.size === 0}>
                Write *ptr
              </Button>
              <Button variant="outline" size="sm" onClick={() => {
                const name = prompt("Pointer name:");
                if (name) pointerIncrement(name);
              }} disabled={sessionError !== null || pointerVars.size === 0}>
                ptr++
              </Button>
              <Button variant="outline" size="sm" onClick={() => {
                const name = prompt("Pointer name:");
                if (name) pointerDecrement(name);
              }} disabled={sessionError !== null || pointerVars.size === 0}>
                ptr--
              </Button>
              <Button variant="outline" size="sm" onClick={() => {
                const name = prompt("Variable name:");
                if (name) printValue(name);
              }} disabled={sessionError !== null}>
                Print Value
              </Button>
              <Button variant="outline" size="sm" onClick={() => {
                const name = prompt("Pointer name:");
                if (name) printAddress(name);
              }} disabled={sessionError !== null || pointerVars.size === 0}>
                Print Address
              </Button>
              <Button variant="ghost" size="sm" onClick={reset}>
                Reset
              </Button>
            </div>
          </div>

          <div className="w-full lg:w-72 space-y-3">
            <OperationCounter label="Memory cells" value={Object.keys(memory).length} tone="neutral" />
            <OperationCounter label="Pointers" value={pointerVars.size} tone="warn" />
            <OperationCounter label="Scalars" value={Object.keys(variables).filter(k => !pointerVars.has(k)).length} tone="success" />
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

export default CMemoryLab;