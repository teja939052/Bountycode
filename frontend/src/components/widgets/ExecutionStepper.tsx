import { useState, useCallback, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  Play, Pause, SkipBack, SkipForward, RotateCcw, Lightbulb, Terminal,
  CheckCircle, XCircle
} from "lucide-react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";
import api from "@/services/api";

/**
 * ExecutionStepper — Programming state & pseudocode execution laboratory.
 *
 * Students step through code line by line, watching variable table and output.
 * Supports: assignment, arithmetic, conditionals, bounded loops, array access.
 *
 * Connects to backend: programming_state_v1 simulation engine.
 */

interface ExecutionStepperProps {
  skillId?: string;
  program?: any[];
  onComplete?: (correct: boolean) => void;
}

const DEFAULT_PROGRAM = [
  { op: "assign", variable: "sum", expression: { kind: "literal", value: 0 } },
  { op: "assign", variable: "i", expression: { kind: "literal", value: 1 } },
  {
    op: "while",
    condition: {
      kind: "binary_op",
      left: { kind: "variable", name: "i" },
      operator: "<",
      right: { kind: "literal", value: 4 },
    },
  },
  {
    op: "assign",
    variable: "sum",
    expression: {
      kind: "binary_op",
      left: { kind: "variable", name: "sum" },
      operator: "+",
      right: { kind: "variable", name: "i" },
    },
  },
  {
    op: "assign",
    variable: "i",
    expression: {
      kind: "binary_op",
      left: { kind: "variable", name: "i" },
      operator: "+",
      right: { kind: "literal", value: 1 },
    },
  },
];

export default function ExecutionStepper({
  skillId = "coding.variables",
  program = DEFAULT_PROGRAM,
  onComplete,
}: ExecutionStepperProps) {
  const [variables, setVariables] = useState<Record<string, any>>({});
  const [output, setOutput] = useState<string[]>([]);
  const [currentLine, setCurrentLine] = useState(0);
  const [completed, setCompleted] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [studentId, setStudentId] = useState<string | null>(null);

  useEffect(() => {
    const init = async () => {
      try {
        const started = await api.lessonRuntime.startSession(skillId);
        setSessionId(started.session_id);
        setStudentId(started.student_id);
        const view = await api.lessonRuntime.getSimulationView(
          started.session_id,
          started.student_id,
          `${skillId}_step_0`
        );
        if (view.view.variables) {
          setVariables(view.view.variables);
        }
        if (Array.isArray(view.view.output) && view.view.output.every(v => typeof v === "string")) {
          setOutput(view.view.output);
        }
        if (typeof view.view.current_line === "number" && Number.isInteger(view.view.current_line)) {
          setCurrentLine(view.view.current_line);
        }
      } catch {
        setVariables({ sum: 0, i: 1 });
        setOutput([]);
        setCurrentLine(0);
      }
    };
    init();
  }, [skillId]);

  const handleExecute = useCallback(async () => {
    if (!sessionId || !studentId) { setError("An authorized lesson session is required."); return; }
    setError(null);

    try {
      const result = await api.lessonRuntime.submitInteraction(
        sessionId,
        studentId,
        "execute_line",
        { submission_id: `es_${Date.now()}` }
      );

      const view = await api.lessonRuntime.getSimulationView(
        sessionId,
        studentId,
        `${skillId}_step_0`
      );

      if (view.view.variables) {
        setVariables(view.view.variables);
      }
      if (Array.isArray(view.view.output) && view.view.output.every(v => typeof v === "string")) {
        setOutput(view.view.output);
      }
      if (typeof view.view.current_line === "number" && Number.isInteger(view.view.current_line)) {
        setCurrentLine(view.view.current_line);
      }
      if (view.view.completed === true) setCompleted(true);
    } catch (err: any) {
      setError(err?.message || "Execution failed");
    }
  }, [sessionId, studentId, skillId, completed, onComplete]);

  const handlePredict = useCallback(
    async (predicted: Record<string, any>) => {
      if (!sessionId || !studentId) { setError("An authorized lesson session is required."); return; }

      try {
        const result = await api.lessonRuntime.submitInteraction(
          sessionId,
          studentId,
          "predict_variable",
          {
            submission_id: `es_pred_${Date.now()}`,
            predicted_variables: predicted,
          }
        );

        if (result.correct === true) {
          setCompleted(true);
          onComplete?.(true);
        }
      } catch (err: any) {
        setError(err?.message || "Prediction failed");
      }
    },
    [sessionId, studentId, skillId, onComplete]
  );

  const isDone = currentLine >= program.length;

  return (
    <Card tone="coding" interactive={false} className="max-w-3xl mx-auto">
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="font-bold text-text-primary text-sm">Execution Laboratory</h3>
            <p className="text-xs text-text-muted">
              Step through code line by line — watch variables change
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
        {/* Code + Variables side by side */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {/* Code panel */}
          <div className="flex flex-col gap-3">
            <p className="text-xs font-bold text-text-muted uppercase tracking-wider">
              Code
            </p>
            <div className="rounded-lg border border-border bg-white overflow-hidden">
              {program.map((line, idx) => {
                const isActive = idx === currentLine;
                const isExecuted = idx < currentLine;
                return (
                  <div
                    key={idx}
                    className={`flex items-center gap-3 px-3 py-2 border-b border-slate-50/50 last:border-0 transition-colors ${
                      isActive
                        ? "bg-amber-500/20 border-amber-400"
                        : isExecuted
                        ? "bg-emerald-500/10 border-emerald-500/30"
                        : "hover:bg-slate-50"
                    }`}
                  >
                    <span className="w-6 text-[10px] font-mono text-text-muted">
                      {idx + 1}
                    </span>
                    <span className="flex-1 font-mono text-xs text-text-primary">
                      {formatCodeLine(line)}
                    </span>
                    {isActive && (
                      <span className="text-[10px] font-bold text-amber-600">
                        ▶
                      </span>
                    )}
                  </div>
                );
              })}
            </div>
          </div>

          {/* Variables panel */}
          <div className="flex flex-col gap-3">
            <p className="text-xs font-bold text-text-muted uppercase tracking-wider">
              Variable Table
            </p>
            <div className="rounded-lg border border-border bg-white overflow-hidden">
              {Object.entries(variables).map(([name, val]) => (
                <div key={name} className="flex items-center justify-between px-3 py-2 border-b border-slate-50/50 last:border-0">
                  <span className="font-mono text-xs text-text-muted">{name}</span>
                  <span className="font-mono text-xs font-bold text-text-primary">
                    {JSON.stringify(val)}
                  </span>
                </div>
              ))}
              {Object.keys(variables).length === 0 && (
                <div className="px-3 py-4 text-center">
                  <span className="text-xs text-text-muted">No variables yet</span>
                </div>
              )}
            </div>
          </div>
        </div>

        {/* Output */}
        <div className="mt-4 flex flex-col gap-2">
          <p className="text-xs font-bold text-text-muted uppercase tracking-wider">
            Output
          </p>
          <div className="rounded-lg border border-border p-3 bg-white font-mono text-xs">
            {output.length > 0 ? (
              output.map((line, i) => (
                <div key={i} className="text-text-primary">{line}</div>
              ))
            ) : (
              <span className="text-text-muted">(empty)</span>
            )}
          </div>
        </div>

        {/* Error */}
        {error && (
          <div className="mt-3 rounded-lg border border-rose-400/30 p-3 bg-rose-500/5">
            <span className="text-xs text-rose-600">{error}</span>
          </div>
        )}

        {/* Controls */}
        <div className="mt-6 grid grid-cols-2 md:grid-cols-4 gap-3">
          <Button
            variant="outline"
            size="sm"
            onClick={() => handleExecute()}
            disabled={isDone || !sessionId}
          >
            <Play size={14} /> Execute Line
          </Button>
          <Button
            variant="outline"
            size="sm"
            onClick={() => setCurrentLine(Math.max(0, currentLine - 1))}
            disabled={currentLine === 0 || !sessionId}
          >
            <SkipBack size={14} /> Prev
          </Button>
          <Button
            variant="outline"
            size="sm"
            onClick={() => {
              const pred: Record<string, any> = {};
              Object.entries(variables).forEach(([name]) => {
                pred[name] = "";
              });
              handlePredict(pred);
            }}
            disabled={isDone || !sessionId}
          >
            <Lightbulb size={14} /> Predict Values
          </Button>
          <Button
            variant="ghost"
            size="sm"
            onClick={() => {
              setVariables({ sum: 0, i: 1 });
              setOutput([]);
              setCurrentLine(0);
              setCompleted(false);
              setError(null);
            }}
          >
            <RotateCcw size={14} /> Reset
          </Button>
        </div>
      </div>
    </Card>
  );
}

function formatCodeLine(line: any): string {
  if (line.op === "assign") {
    return `${line.variable} = ${formatExpr(line.expression)}`;
  }
  if (line.op === "print") {
    return `print(${formatExpr(line.expression)})`;
  }
  if (line.op === "if") {
    return `if ${formatExpr(line.condition)}:`;
  }
  if (line.op === "while") {
    return `while ${formatExpr(line.condition)}:`;
  }
  if (line.op === "array_access") {
    return `${line.variable} = ${line.array}[${formatExpr(line.index)}]`;
  }
  if (line.op === "array_assign") {
    return `${line.array}[${formatExpr(line.index)}] = ${formatExpr(line.expression)}`;
  }
  return line.op;
}

function formatExpr(expr: any): string {
  if (!expr) return "";
  if (expr.kind === "literal") return String(expr.value);
  if (expr.kind === "variable") return expr.name;
  if (expr.kind === "binary_op") {
    return `(${formatExpr(expr.left)} ${expr.operator} ${formatExpr(expr.right)})`;
  }
  return "?";
}
