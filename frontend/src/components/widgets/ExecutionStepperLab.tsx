import React, { useState, useCallback } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  Play,
  Pause,
  SkipBack,
  SkipForward,
  CheckCircle,
  XCircle,
  RotateCw,
  Lightbulb,
} from "lucide-react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";
import { VariableBox, ValueBadge } from "./visual-primitives";
import api from "@/services/api";

/**
 * ExecutionStepperLab - Programming state & execution laboratory
 *
 * Students step through code line by line, watching variable state,
 * call stack, and output change in real time.
 * Connects to backend: programming_state_v1 simulation engine
 */

interface ExecutionStepperLabProps {
  skillId?: string;
  onComplete?: (correct: boolean) => void;
}

const DEFAULT_PROGRAM = [
  { id: 1, code: "sum = 0", type: "assign" },
  { id: 2, code: "i = 1", type: "assign" },
  { id: 3, code: "while i < 4:", type: "conditional" },
  { id: 4, code: "  sum = sum + i", type: "assign" },
  { id: 5, code: "  i = i + 1", type: "assign" },
  { id: 6, code: "print(sum)", type: "output" },
];

const INITIAL_VARS: Record<string, any> = {};
const INITIAL_OUTPUT: string[] = [];

export function ExecutionStepperLab({
  skillId = "coding.variables",
  onComplete,
}: ExecutionStepperLabProps) {
  const [currentLine, setCurrentLine] = useState(0);
  const [variables, setVariables] = useState<Record<string, any>>({});
  const [output, setOutput] = useState<string[]>([]);
  const [callStack, setCallStack] = useState<Array<{ func: string; line: number }>>([]);
  const [completed, setCompleted] = useState(false);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [sessionStudentId, setSessionStudentId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Initialize backend session
  React.useEffect(() => {
    const init = async () => {
      try {
        const started = await api.lessonRuntime.startSession(skillId);
        setSessionId(started.session_id);
        setSessionStudentId(started.student_id);
      } catch {
        // Local fallback
      }
    };
    init();
  }, [skillId]);

  const handleStep = useCallback(async () => {
    if (!sessionId) {
      // Local simulation
      handleLocalStep();
      return;
    }

    setError(null);
    try {
      const result = await api.lessonRuntime.submitInteraction(
        sessionId,
        sessionStudentId,
        "execute_line",
        { submission_id: `es_${Date.now()}` }
      );

      const view = await api.lessonRuntime.getSimulationView(
        sessionId,
        sessionStudentId,
        `${skillId}_step_0`
      );

      if (view.view.variables) {
        setVariables(view.view.variables as Record<string, any>);
      }
      if (view.view.output) {
        setOutput(view.view.output as string[]);
      }
      if (view.view.current_line !== undefined) {
        setCurrentLine(view.view.current_line as number);
      }
      if (view.view.completed) {
        setCompleted(true);
        onComplete?.(true);
      }
    } catch (err: any) {
      setError(err?.message || "Execution failed");
    }
  }, [sessionId, sessionStudentId, skillId, variables, output, currentLine]);

  const handleLocalStep = useCallback(() => {
    const nextLine = currentLine + 1;
    setCurrentLine(nextLine);

    // Simulate execution
    const newVars = { ...variables };
    const newOutput = [...output];

    if (nextLine === 1) newVars.sum = 0;
    if (nextLine === 2) newVars.i = 1;
    if (nextLine === 5) newVars.sum = newVars.sum + newVars.i;
    if (nextLine === 6) newVars.i = newVars.i + 1;
    if (nextLine === 7) newOutput.push(`print: ${newVars.sum}`);

    setVariables(newVars);
    setOutput(newOutput);

    if (nextLine >= DEFAULT_PROGRAM.length) {
      setCompleted(true);
      onComplete?.(true);
    }
  }, [currentLine, variables, output]);

  const handleReset = useCallback(() => {
    setCurrentLine(0);
    setVariables({});
    setOutput([]);
    setCallStack([]);
    setCompleted(false);
    setError(null);
  }, []);

  const currentStep = DEFAULT_PROGRAM[currentLine - 1];
  const hasNextStep = currentLine < DEFAULT_PROGRAM.length;

  return (
    <Card tone="coding" interactive={false} className="max-w-3xl mx-auto">
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="font-bold text-text-primary text-sm">Execution Laboratory</h3>
            <p className="text-xs text-text-muted">
              Step through code line by line — watch variables and call stack change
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
        {/* Code panel */}
        <div className="mb-6 rounded-lg border border-slate-200 overflow-hidden">
          <div className="flex items-center justify-between px-3 py-2 border-b border-slate-200 bg-surface text-xs font-mono text-text-primary">
            <span>Code</span>
            <span className="text-[10px] opacity-50">{currentLine} / {DEFAULT_PROGRAM.length}</span>
          </div>
          <div className="overflow-x-auto">
            <div className="flex flex-col font-mono text-sm">
              {DEFAULT_PROGRAM.map((step) => {
                const isActive = currentLine === step.id;
                const isExecuted = currentLine > step.id;
                return (
                  <div
                    key={step.id}
                    className={`flex items-center gap-3 px-3 py-2 border-b border-slate-50/50 last:border-0 transition-colors ${
                      isActive
                        ? "bg-amber-500/20 border-amber-400"
                        : isExecuted
                        ? "bg-emerald-500/10 border-emerald-500/30"
                        : "hover:bg-slate-50"
                    }`}
                  >
                    <span className="w-6 text-[10px] font-mono text-text-muted">
                      {step.id}
                    </span>
                    <span className="flex-1 font-mono text-xs text-text-primary">
                      {step.code}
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
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {/* Variables panel */}
          <div className="flex flex-col gap-3">
            <div className="flex items-center justify-between mb-2">
              <span className="text-xs font-bold text-text-muted uppercase tracking-wider">
                Variable State
              </span>
              <span className="text-[10px] text-text-muted">
                {Object.keys(variables).length} vars
              </span>
            </div>
            <div className="rounded-lg border border-slate-200 p-3 bg-white">
              {Object.entries(variables).length > 0 ? (
                <div className="space-y-1">
                  {Object.entries(variables).map(([name, val]) => (
                    <div key={name} className="flex items-center justify-between px-2 py-1 border-b border-slate-50/50 last:border-0">
                      <span className="font-mono text-xs text-text-muted">{name}</span>
                      <span className="ml-1 font-mono text-xs text-text-primary">
                        {JSON.stringify(val)}
                      </span>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="px-3 py-4 text-center">
                  <span className="text-xs text-text-muted">No variables yet</span>
                </div>
              )}
            </div>
          </div>

          {/* Output panel */}
          <div className="flex flex-col gap-2">
            <div className="flex items-center justify-between mb-2">
              <span className="text-xs font-bold text-text-muted uppercase tracking-wider">
                Output
              </span>
            </div>
            <div className="rounded-lg border border-slate-200 p-3 bg-white font-mono text-xs overflow-auto min-h-[100px]">
              {output.length > 0 ? (
                output.map((line, i) => (
                  <div key={i} className="text-text-primary">
                    {line}
                  </div>
                ))
              ) : (
                <span className="text-xs text-text-muted">(empty)</span>
              )}
            </div>
          </div>
        </div>

        {/* Error */}
        {error && (
          <div className="mt-3 rounded-lg border border-rose-400/30 p-3 bg-rose-500/5">
            <span className="text-xs text-rose-600">{error}</span>
          </div>
        )}

        {/* Controls */}
        <div className="mt-6 flex gap-3">
          <Button
            variant="outline"
            size="sm"
            onClick={() => handleStep()}
            disabled={!hasNextStep || !sessionId && false}
          >
            <Play size={14} /> Step
          </Button>
          <Button variant="outline" size="sm" onClick={handleReset}>
            <RotateCw size={14} /> Reset
          </Button>
        </div>
      </div>
    </Card>
  );
}
