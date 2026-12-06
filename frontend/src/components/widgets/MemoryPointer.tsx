import { useState, useCallback, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  ChevronRight, ChevronLeft, Plus, Minus, CheckCircle, XCircle, Terminal, Database,
  Play, Pause, RefreshCw
} from "lucide-react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";
import api from "@/services/api";

interface MemoryCell {
  address: number;
  value: number;
}

interface PointerState {
  [name: string]: {
    address: number | null;
    dereferenced_value: number | null;
    is_null: boolean;
  };
}

interface MemoryPointerProps {
  skillId?: string;
  onComplete?: (correct: boolean) => void;
}

const INITIAL_ARRAY = [10, 20, 30, 40, 50];
const BASE_ADDRESS = 1000;
const ELEMENT_SIZE = 4;

export default function MemoryPointer({
  skillId = "c.pointers",
  onComplete,
}: MemoryPointerProps) {
  const [memory, setMemory] = useState<MemoryCell[]>([]);
  const [pointers, setPointers] = useState<PointerState>({});
  const [output, setOutput] = useState<string[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [completed, setCompleted] = useState(false);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [studentId,setStudentId] = useState<string | null>(null);

  const [challenge, setChallenge] = useState<{
    targetIndex: number;
    targetValue: number;
    originalPointerAddress: number;
  } | null>(null);

  const [sessionLoading, setSessionLoading] = useState(true);

  useEffect(() => {
    const init = async () => {
      try {
        const started = await api.lessonRuntime.startSession(skillId);
        setSessionId(started.session_id);
        setStudentId(started.student_id);
        const view = await api.lessonRuntime.getSimulationView(
          started.session_id,
          started.student_id,
          skillId + "_step_0"
        );
        if (Array.isArray(view.view.memory)) {
          setMemory(
            view.view.memory.map(function(item: [number, number]) {
              return { address: item[0], value: item[1] };
            })
          );
        }
        if (view.view.pointers && typeof view.view.pointers === "object" && !Array.isArray(view.view.pointers) && Object.values(view.view.pointers).every(p => p && typeof p === "object" && (p.address === null || typeof p.address === "number") && (p.dereferenced_value === null || typeof p.dereferenced_value === "number") && typeof p.is_null === "boolean")) {
          setPointers(view.view.pointers as PointerState);
        }
        if (Array.isArray(view.view.output) && view.view.output.every(v=>typeof v === "string")) {
          setOutput(view.view.output);
        }
        setChallenge({
          targetIndex: 2,
          targetValue: 35,
          originalPointerAddress: BASE_ADDRESS,
        });
      } catch {
        setMemory(
          INITIAL_ARRAY.map(function(v, i) {
            return {
              address: BASE_ADDRESS + i * ELEMENT_SIZE,
              value: v,
            };
          })
        );
        setPointers({
          p: { address: BASE_ADDRESS, dereferenced_value: 10, is_null: false },
        });
        setChallenge({
          targetIndex: 2,
          targetValue: 35,
          originalPointerAddress: BASE_ADDRESS,
        });
      } finally {
        setSessionLoading(false);
      }
    };
    init();
  }, [skillId]);

  const addressToIndex = (addr: number) => (addr - BASE_ADDRESS) / ELEMENT_SIZE;
  const indexToAddress = (idx: number) => BASE_ADDRESS + idx * ELEMENT_SIZE;

  const handlePointerAction = useCallback(
    async (action: string, payload: Record<string, unknown> = {}) => {
      if (!sessionId || !studentId) {setError("An authorized lesson session is required.");return;}
      setError(null);

      try {
        const result = await api.lessonRuntime.submitInteraction(
          sessionId,
          studentId,
          action,
          Object.assign({}, payload, { submission_id: "mp_" + Date.now() })
        );

        const view = await api.lessonRuntime.getSimulationView(
          sessionId,
          studentId,
          skillId + "_step_0"
        );

        if (Array.isArray(view.view.memory)) {
          setMemory(
            view.view.memory.map(function(item: [number, number]) {
              return { address: item[0], value: item[1] };
            })
          );
        }
        if (view.view.pointers && typeof view.view.pointers === "object" && !Array.isArray(view.view.pointers) && Object.values(view.view.pointers).every(p => p && typeof p === "object" && (p.address === null || typeof p.address === "number") && (p.dereferenced_value === null || typeof p.dereferenced_value === "number") && typeof p.is_null === "boolean")) {
          setPointers(view.view.pointers as PointerState);
        }
        if (Array.isArray(view.view.output) && view.view.output.every(v=>typeof v === "string")) {
          setOutput(view.view.output);
        }
        if (view.view.error) {
          setError(String(view.view.error));
        }

        if (result.correct === true) setCompleted(true);
      } catch (err: any) {
        setError(err?.message || "Action failed");
      }
    },
    [sessionId, studentId, skillId]
  );

  const isComplete = completed || (challenge
    ? memory.find(function(c) {
        return c.address === indexToAddress(challenge.targetIndex);
      })?.value === challenge.targetValue &&
      pointers.p?.address === challenge.originalPointerAddress
    : false);

  const getCellStyle = (cell: MemoryCell): string => {
    const isTarget = challenge
      ? cell.address === indexToAddress(challenge.targetIndex)
      : false;
    const ptrAt = Object.entries(pointers).find(function([, p]) {
      return p.address === cell.address;
    });
    if (isTarget) return "bg-amber-500/25 border-amber-400 text-amber-700";
    if (ptrAt) return "bg-primary/10 border-primary/30 text-primary";
    return "bg-white border-slate-200 text-slate-700";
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
          {sessionLoading ? (
            <span className="text-xs text-text-muted">Loading...</span>
          ) : null}
        </div>
      </div>

      <div className="p-6">
        {challenge && (
          <div className="mb-6 rounded-xl border border-gold/30 bg-gold/5 p-4">
            <div className="flex items-start gap-3">
              <span className="text-gold-600">🎯</span>
              <div className="flex-1">
                <p className="font-bold text-sm text-text-primary mb-1">
                  Pointer Challenge
                </p>
                <p className="text-xs text-text-muted">
                  Change element at index {challenge.targetIndex} (address{" "}
                  <span className="font-mono">{indexToAddress(challenge.targetIndex)}</span>) to{" "}
                  <span className="font-mono">{challenge.targetValue}</span>, then return pointer to address{" "}
                  <span className="font-mono">{challenge.originalPointerAddress}</span>.
                </p>
                <p className="text-xs text-text-muted mt-1">
                  Constraints: do not change any other element. Pointer must end at original address.
                </p>
              </div>
            </div>
            {isComplete && (
              <div className="mt-3 p-3 rounded-lg bg-emerald-500/10 border border-emerald-500/20">
                <CheckCircle size={16} className="text-emerald-600 mr-2" />
                <span className="text-sm font-bold text-emerald-600">
                  Challenge complete! Pointer challenge solved.
                </span>
              </div>
            )}
          </div>
        )}

        <div className="mb-6">
          <p className="text-xs font-bold text-text-muted mb-2 uppercase tracking-wider">
            Memory Cells
          </p>
          <div className="flex items-end justify-center gap-2 min-h-[120px]">
            {memory.map(function(cell) {
              return (
                <div
                  key={cell.address}
                  className={"flex flex-col items-center gap-1 " + getCellStyle(cell)}
                  style={{ height: Math.max(36, (Math.abs(cell.value) / 50) * 80) }}
                >
                  <div
                    className={"w-12 h-[60px] rounded-lg border flex items-center justify-center font-mono font-bold text-xs shadow-lg transition-colors " + getCellStyle(cell)}
                  >
                    {cell.value}
                  </div>
                  <span className="text-[10px] text-text-muted font-mono">
                    [{cell.address - BASE_ADDRESS}]
                  </span>
                  <span className="text-[10px] text-text-muted font-mono">
                    0x{cell.address.toString(16).toUpperCase()}
                  </span>
                </div>
              );
            })}
          </div>
        </div>

        <div className="mb-6">
          <p className="text-xs font-bold text-text-muted mb-2 uppercase tracking-wider">
            Pointer State
          </p>
          <div className="flex items-center gap-4">
            <div className="rounded-xl border border-border p-4 bg-surface">
              <p className="text-xs font-bold text-text-muted mb-1">Pointer p</p>
              <div className="flex items-center gap-2">
                <span className="text-text-muted font-mono">Address:</span>{" "}
                <span className="font-mono font-bold text-text-primary">
                  {pointers.p?.address ?? "—"}
                </span>
              </div>
              <div className="flex items-center gap-2">
                <span className="text-text-muted font-mono">Dereferenced (*p):</span>{" "}
                <span className="font-mono font-bold text-text-primary">
                  {pointers.p?.dereferenced_value ?? "—"}
                </span>
              </div>
              {pointers.p?.is_null && (
                <span className="text-xs text-rose-600 font-mono">NULL pointer</span>
              )}
            </div>
            {error && (
              <div className="rounded-xl border border-rose-400/30 p-4 bg-rose-500/5">
                <span className="text-xs text-rose-600">{error}</span>
              </div>
            )}
          </div>
        </div>

        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          <Button
            variant="outline"
            size="sm"
            onClick={() => handlePointerAction("pointer_decrement")}
            disabled={!pointers.p || pointers.p.address === BASE_ADDRESS}
          >
            <Minus size={14} /> p--
          </Button>
          <Button
            variant="outline"
            size="sm"
            onClick={() => handlePointerAction("pointer_increment")}
            disabled={
              !pointers.p ||
              pointers.p.address >= BASE_ADDRESS + (memory.length - 1) * ELEMENT_SIZE
            }
          >
            p++ <Plus size={14} />
          </Button>
          <Button
            variant="outline"
            size="sm"
            onClick={() =>
              handlePointerAction("dereference_write", {
                name: "p",
                value: 35,
              })
            }
            disabled={!pointers.p || pointers.p.is_null}
          >
            <Terminal size={14} /> *p = 35
          </Button>
          <Button
            variant="ghost"
            size="sm"
            onClick={() => handlePointerAction("print_address", { name: "p" })}
          >
            Print *p addr
          </Button>
          <Button
            variant="ghost"
            size="sm"
            onClick={() => handlePointerAction("print_value", { name: "p" })}
          >
            Print *p val
          </Button>
          <Button
            variant="primary"
            size="sm"
            onClick={() => {
              setMemory(
                INITIAL_ARRAY.map(function(v, i) {
                  return {
                    address: BASE_ADDRESS + i * ELEMENT_SIZE,
                    value: v,
                  };
                })
              );
              setPointers({
                p: { address: BASE_ADDRESS, dereferenced_value: 10, is_null: false },
              });
              setOutput([]);
              setError(null);
              setCompleted(false);
            }}
          >
            <RefreshCw size={14} /> Reset
          </Button>
        </div>

        {output.length > 0 && (
          <div className="mt-4 rounded-lg border border-border p-3 bg-surface text-xs font-mono">
            {output.map(function(line, i) {
              return <div key={i} className="text-text-secondary">{line}</div>;
            })}
          </div>
        )}
      </div>
    </Card>
  );
}
