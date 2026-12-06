import React, { useState, useCallback, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { CheckCircle, Play, Terminal, RefreshCw } from "lucide-react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";
import api from "@/services/api";

/**
 * CMemoryLab - C Memory & Pointer Visualization Laboratory
 *
 * Students manipulate a pointer over memory cells, dereference values,
 * and observe the distinction between pointer address and referenced value.
 * Teaches: addresses, dereferencing, pointer arithmetic, p++ vs (*p)++,
 * NULL pointers, bounds checking.
 *
 * Connects to backend: c_memory_v1 simulation engine
 */

interface CMemoryLabProps {
  skillId?: string;
  sessionId?: string;
  sessionStudentId?: string;
  onAction?: (action: string, payload: Record<string, unknown>) => void;
}

const DEFAULT_ARRAY = [10, 20, 30, 40, 50];
const BASE_ADDRESS = 1000;
const ELEMENT_SIZE = 4;

export function CMemoryLab({
  skillId = "coding.variables",
  sessionId,
  sessionStudentId,
  onAction,
}: CMemoryLabProps) {
  const [memory, setMemory] = useState<{ address: number; value: number }[]>(
    DEFAULT_ARRAY.map((v, i) => ({
      address: BASE_ADDRESS + i * ELEMENT_SIZE,
      value: v,
    }))
  );
  const [pointers, setPointers] = useState<{
    p: { address: number | null; value: number | null };
    q: { address: number | null; value: number | null };
  }>({
    p: { address: BASE_ADDRESS, value: DEFAULT_ARRAY[0] },
    q: { address: null, value: null },
  });
  const [output, setOutput] = useState<string[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [completed, setCompleted] = useState(false);
  const [localSessionId, setLocalSessionId] = useState<string | null>(null);
  const [localSessionStudentId, setLocalSessionStudentId] = useState<string | null>(null);

  const effectiveSessionId = sessionId || localSessionId;
  const effectiveStudentId = sessionStudentId || localSessionStudentId;

  useEffect(() => {
    const init = async () => {
      try {
        if (effectiveSessionId && effectiveStudentId) return; // Use parent session
        const started = await api.lessonRuntime.startSession(skillId);
        setLocalSessionId(started.session_id);
        setLocalSessionStudentId(started.student_id);
      } catch {
        // Local fallback works fine
      }
    };
    init();
  }, [skillId, effectiveSessionId, effectiveStudentId]);

  const addressToIndex = (addr: number) => (addr - BASE_ADDRESS) / ELEMENT_SIZE;
  const indexToAddress = (idx: number) => BASE_ADDRESS + idx * ELEMENT_SIZE;

  const handleAction = useCallback(
    async (action: string, payload: Record<string, unknown> = {}) => {
      setError(null);

      const sid = effectiveSessionId;
      const sStudentId = effectiveStudentId;

      if (sid && sStudentId) {
        try {
          await api.lessonRuntime.submitInteraction(
            sid,
            sStudentId,
            action,
            { ...payload, submission_id: `cm_${Date.now()}` }
          );

          const view = await api.lessonRuntime.getSimulationView(
            sid,
            sStudentId,
            `${skillId}_step_0`
          );

          if (Array.isArray(view.view.memory)) {
            setMemory(
              view.view.memory.map(([addr, val]: [number, number]) => ({
                address: addr,
                value: val,
              }))
            );
          }
          if (view.view.pointers) {
            setPointers(view.view.pointers as any);
          }
          if (view.view.output) {
            setOutput(view.view.output as string[]);
          }
          if (view.view.error) {
            setError(String(view.view.error));
          }

          checkCompletion();
        } catch (err: any) {
          setError(err?.message || "Action failed");
        }
      } else {
        // Local-only simulation
        handleLocalAction(action, payload);
      }

      // Notify parent of submission
      onAction?.(action, payload);
    },
    [effectiveSessionId, effectiveStudentId, skillId, memory, pointers, onAction]
  );

  const handleLocalAction = useCallback(
    (action: string, payload: Record<string, unknown>) => {
      setError(null);
      const newMemory = memory.map((m) => ({ ...m }));
      const newPointers = { p: {...pointers.p}, q: {...pointers.q} };

      if (action === "pointer_increment") {
        const name = payload.name as string;
        const ptr = newPointers[name as keyof typeof newPointers];
        if (ptr && ptr.address !== null) {
          const newAddr = ptr.address + ELEMENT_SIZE;
          if (newAddr >= BASE_ADDRESS + DEFAULT_ARRAY.length * ELEMENT_SIZE) {
            setError("Pointer incremented past array bounds");
          } else {
            ptr.address = newAddr;
            ptr.value = newMemory.find((m) => m.address === newAddr)?.value ?? null;
          }
        }
      } else if (action === "pointer_decrement") {
        const name = payload.name as string;
        const ptr = newPointers[name as keyof typeof newPointers];
        if (ptr && ptr.address !== null) {
          const newAddr = ptr.address - ELEMENT_SIZE;
          if (newAddr < BASE_ADDRESS) {
            setError("Pointer decremented before array start");
          } else {
            ptr.address = newAddr;
            ptr.value = newMemory.find((m) => m.address === newAddr)?.value ?? null;
          }
        }
      } else if (action === "dereference_write") {
        const name = payload.name as string;
        const val = payload.value as number;
        const ptr = newPointers[name as keyof typeof newPointers];
        if (ptr && ptr.address !== null) {
          const cell = newMemory.find((m) => m.address === ptr.address);
          if (cell) {
            cell.value = val;
            ptr.value = val;
          }
        }
      } else if (action === "assign_pointer") {
        const name = payload.name as string;
        const addr = payload.address as number;
        const ptr = newPointers[name as keyof typeof newPointers];
        if (ptr) {
          ptr.address = addr;
          const cell = newMemory.find((m) => m.address === addr);
          ptr.value = cell ? cell.value : null;
        }
      }

      setMemory(newMemory);
      setPointers(newPointers);
      // Local exploration is not verified completion.
    },
    [memory, pointers]
  );

  const checkCompletion = () => {
    if (!sessionId) {
      const targetCell = memory.find((c) => c.address === indexToAddress(2));
      const ptr = pointers.p;
      if (
        targetCell?.value === 35 &&
        ptr?.address === BASE_ADDRESS
      ) {
        setCompleted(true);
        onAction?.("complete", {});
      }
    }
  };

  const reset = () => {
    setMemory(
      DEFAULT_ARRAY.map((v, i) => ({
        address: BASE_ADDRESS + i * ELEMENT_SIZE,
        value: v,
      }))
    );
    setPointers({
      p: { address: BASE_ADDRESS, value: DEFAULT_ARRAY[0] },
      q: { address: null, value: null },
    });
    setOutput([]);
    setError(null);
    setCompleted(false);
  };

  const isComplete = completed || (() => {
    const targetCell = memory.find((c) => c.address === indexToAddress(2));
    return targetCell?.value === 35 && pointers.p?.address === BASE_ADDRESS;
  })();

  const getCellColor = (addr: number) => {
    const targetAddr = indexToAddress(2);
    if (addr === targetAddr) return "bg-amber-50 border-amber-400 text-amber-700";
    const ptrAt = [pointers.p, pointers.q].some((p) => p.address === addr);
    if (ptrAt) return "bg-blue-50 border-blue-300 text-blue-700";
    return "bg-white border-slate-200 text-text-primary";
  };

  return (
    <Card tone="coding" interactive={false} className="max-w-3xl mx-auto">
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="font-bold text-text-primary text-sm">Memory Laboratory</h3>
            <p className="text-xs text-text-muted">
              Manipulate pointer <span className="font-mono text-primary">p</span> over memory addresses
            </p>
          </div>
          {completed && (
            <span className="text-xs font-bold text-emerald-600 flex items-center gap-1">
              <CheckCircle size={12} /> Complete
            </span>
          )}
        </div>
      </div>

      <div className="p-6">
        {/* Challenge */}
        <div className="mb-6 rounded-xl border border-amber-200 bg-amber-50 p-4">
          <div className="flex items-start gap-3">
            <span className="text-amber-600">🎯</span>
            <div className="flex-1">
              <h4 className="font-bold text-text-primary text-sm mb-1">Pointer Challenge</h4>
              <p className="text-xs text-text-muted">
                Change element at index{" "}
                <span className="font-mono">[2]</span> (address{" "}
                <span className="font-mono">1008</span>) to{" "}
                <span className="font-mono">35</span>, then return pointer to address{" "}
                <span className="font-mono">1000</span>.
              </p>
              <p className="text-xs text-text-muted mt-1">
                Constraints: do not change any other element. Pointer must end at original address.
              </p>
            </div>
          </div>
          {isComplete && (
            <div className="mt-3 p-3 rounded-lg bg-emerald-50/10 border border-emerald-500/20">
              <CheckCircle size={16} className="text-emerald-600 mr-2" />
              <span className="text-sm font-bold text-emerald-600">
                Challenge complete!
              </span>
            </div>
          )}
        </div>
      </div>

      {/* Memory visualization */}
      <div className="mb-6">
        <p className="text-xs font-bold text-text-muted mb-2 uppercase tracking-wider">
          Memory Cells
        </p>
        <div className="flex items-center justify-center gap-2 min-h-[120px]">
          {memory.map((cell) => {
            const isTarget = cell.address === indexToAddress(2);
            const ptrAt = [pointers.p, pointers.q].some((p) => p.address === cell.address);
            return (
              <div
                key={cell.address}
                className={`flex flex-col items-center gap-1 cursor-pointer transition-all duration-200 ${
                  isTarget
                    ? "bg-amber-500/25 border-amber-400 text-amber-700"
                    : ptrAt
                    ? "bg-blue-50 border-blue-300 text-blue-700"
                    : "bg-white border border-slate-200"
                }`}
                onClick={() => handleAction("dereference_write", { name: "p", value: 35 })}
              >
                <div
                  className={`w-14 h-14 rounded-lg border flex items-center justify-center font-mono font-bold text-xs transition-all duration-200 ${
                    isTarget ? "bg-amber-500/25 border-amber-400" : ""
                  }`}
                  style={{ height: "64px", width: "64px" }}
                >
                  {cell.value}
                </div>
                <span className="text-[10px] text-text-muted font-mono">
                  [{addressToIndex(cell.address)}]
                </span>
                <span className="text-[10px] text-text-muted font-mono">
                  0x{cell.address.toString(16).toUpperCase()}
                </span>
              </div>
            );
          })}
        </div>
      </div>

      {/* Pointer state */}
      <div className="mb-6">
        <p className="text-xs font-bold text-text-muted mb-2 uppercase tracking-wider">
          Pointer State
        </p>
        <div className="flex items-center gap-4">
          <div className="rounded-xl border p-4 bg-surface">
            <div className="flex items-center gap-2 mb-2">
              <span className="text-[10px] text-text-muted">Pointer p</span>
              <div className="flex items-center gap-2">
                <span className="text-[10px] text-text-muted">Address:</span>{" "}
                <span className="font-mono font-bold text-text-primary">
                  {pointers.p?.address ?? "NULL"}
                </span>
              </div>
              <div className="flex items-center gap-2">
                <span className="text-[10px] text-text-muted">*p:</span>{" "}
                <span className="font-mono font-bold text-text-primary">
                  {pointers.p?.value ?? "—"}
                </span>
              </div>
              {pointers.p?.address === null && (
                <span className="text-[10px] text-rose-600 font-mono">NULL pointer</span>
              )}
            </div>
            <div className="rounded-xl border p-4 bg-surface">
              <p className="text-xs font-bold text-text-muted mb-1">Pointer q</p>
              <div className="flex items-center gap-2">
                <span className="text-[10px] text-text-muted">Address:</span>{" "}
                <span className="font-mono font-bold text-text-primary">
                  {pointers.q?.address ?? "NULL"}
                </span>
              </div>
              <div className="flex items-center gap-2">
                <span className="text-[10px] text-text-muted">*q:</span>{" "}
                <span className="font-mono font-bold text-text-primary">
                  {pointers.q?.value ?? "—"}
                </span>
              </div>
              {pointers.q?.address === null && (
                <span className="text-[10px] text-rose-600 font-mono">NULL pointer</span>
              )}
            </div>
            {error && (
              <div className="mt-3 rounded-lg border border-rose-400/30 p-3 bg-rose-500/5">
                <span className="text-xs text-rose-600">{error}</span>
              </div>
            )}
          </div>
        </div>

        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          <Button
            variant="outline"
            size="sm"
            onClick={() => handleAction("pointer_decrement", { name: "p" })}
            disabled={!pointers.p || pointers.p.address === BASE_ADDRESS}
          >
            p--
          </Button>
          <Button
            variant="outline"
            size="sm"
            onClick={() => handleAction("pointer_increment", { name: "p" })}
            disabled={
              !pointers.p ||
              pointers.p.address >= BASE_ADDRESS + (memory.length - 1) * ELEMENT_SIZE
            }
          >
            p++
          </Button>
          <Button
            variant="outline"
            size="sm"
            onClick={() =>
              handleAction("dereference_write", {
                name: "p",
                value: 35,
              })}
          disabled={!pointers.p || pointers.p.address === null}
        >
          *p = 35
        </Button>
        <Button
          variant="outline"
          size="sm"
          onClick={() =>
            handleAction("assign_pointer", {
              name: "p",
              address: BASE_ADDRESS,
            })}
          disabled={!pointers.p}
        >
          p = &arr[0]
        </Button>
        <Button
          variant="ghost"
          size="sm"
          onClick={() => handleAction("print_address", { name: "p" })}
        >
          Print p addr
        </Button>
        <Button
          variant="ghost"
          size="sm"
          onClick={() => handleAction("print_value", { name: "p" })}
        >
          Print *p
        </Button>
      </div>

      <div className="flex justify-end mt-4">
        <Button variant="ghost" size="sm" onClick={reset}>
          Reset
        </Button>
      </div>
    </div>
  </Card>
  );
}

export default CMemoryLab;
