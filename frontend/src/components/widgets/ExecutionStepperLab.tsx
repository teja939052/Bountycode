import { useState, useCallback, useMemo } from "react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";
import {
  VariableBox,
  StackFrame,
  OperationCounter,
} from "@/components/visual-primitives";

export interface ExecutionStepperLabProps {
  skillId?: string;
  sessionId?: string | null;
  sessionStudentId?: string | null;
  parameters?: Record<string, unknown>;
  onAction?: (action: string, payload: Record<string, unknown>) => void;
  className?: string;
}

const DEFAULT_PROGRAM = [
  { op: "assign", variable: "a", expression: { kind: "literal", value: 5 } },
  { op: "assign", variable: "b", expression: { kind: "literal", value: 3 } },
  { op: "assign", variable: "sum", expression: { kind: "binary_op", left: { kind: "variable", name: "a" }, right: { kind: "variable", name: "b" }, operator: "+" } },
  { op: "print", expression: { kind: "variable", name: "sum" } },
];

const MAX_STEPS = 50;

const ExecutionStepperLab = ({
  skillId,
  sessionId,
  sessionStudentId,
  parameters,
  onAction,
  className,
}: ExecutionStepperLabProps) => {
  const initialProgram = Array.isArray(parameters?.program)
    ? (parameters.program as any[]).slice()
    : DEFAULT_PROGRAM;

  const [program, setProgram] = useState<any[]>(initialProgram);
  const [variables, setVariables] = useState<Record<string, number>>({});
  const [output, setOutput] = useState<string[]>([]);
  const [currentLine, setCurrentLine] = useState(0);
  const [completed, setCompleted] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [history, setHistory] = useState<Array<{ line: number; variables: Record<string, number>; output: string[] }>>([]);

  const isScored = parameters?.scored === true;
  const sessionError = isScored && (!sessionId || !sessionStudentId)
    ? "This scored activity requires an authorized server session. Please refresh the lesson."
    : null;

  const evalExpr = useCallback((expr: any, vars: Record<string, number>): number => {
    if (expr.kind === "literal") return expr.value;
    if (expr.kind === "variable") return vars[expr.name] ?? 0;
    if (expr.kind === "binary_op") {
      const left = evalExpr(expr.left, vars);
      const right = evalExpr(expr.right, vars);
      switch (expr.operator) {
        case "+": return left + right;
        case "-": return left - right;
        case "*": return left * right;
        case "/": return right !== 0 ? left / right : Infinity;
        case "%": return right !== 0 ? left % right : 0;
        case "==": return left === right ? 1 : 0;
        case "!=": return left !== right ? 1 : 0;
        case "<": return left < right ? 1 : 0;
        case ">": return left > right ? 1 : 0;
        case "<=": return left <= right ? 1 : 0;
        case ">=": return left >= right ? 1 : 0;
        case "and": return left && right ? 1 : 0;
        case "or": return left || right ? 1 : 0;
        default: return 0;
      }
    }
    return 0;
  }, []);

  const executeLine = useCallback((lineIdx: number) => {
    if (lineIdx < 0 || lineIdx >= program.length) return;
    const line = program[lineIdx];
    const newVars = { ...variables };
    const newOutput = [...output];

    try {
      switch (line.op) {
        case "assign": {
          const val = evalExpr(line.expression, newVars);
          newVars[line.variable] = val;
          break;
        }
        case "print": {
          const val = evalExpr(line.expression, newVars);
          newOutput.push(String(val));
          break;
        }
        case "if": {
          const cond = evalExpr(line.condition, newVars);
          if (cond) {
            setCurrentLine(line.then_line ?? lineIdx + 1);
            return;
          }
          break;
        }
        case "while": {
          const cond = evalExpr(line.condition, newVars);
          if (!cond) {
            setCurrentLine(line.exit_line ?? lineIdx + 1);
            return;
          }
          break;
        }
        default:
          break;
      }
    } catch (e) {
      setError("Execution error: " + (e as Error).message);
      return;
    }

    setHistory((prev) => [...prev, { line: lineIdx, variables: newVars, output: newOutput }]);
    setVariables(newVars);
    setOutput(newOutput);
    setCurrentLine(lineIdx + 1);

    if (lineIdx + 1 >= program.length) {
      setCompleted(true);
    }
  }, [program, variables, output, evalExpr]);

  const stepForward = useCallback(() => {
    if (completed || currentLine >= program.length) return;
    executeLine(currentLine);
    onAction?.("step_forward", { line: currentLine });
  }, [completed, currentLine, program.length, executeLine, onAction]);

  const stepBackward = useCallback(() => {
    if (history.length === 0) return;
    const last = history[history.length - 1];
    setVariables(last.variables);
    setOutput(last.output);
    setCurrentLine(last.line);
    setHistory((prev) => prev.slice(0, -1));
    setCompleted(false);
    onAction?.("step_backward", { line: last.line });
  }, [history, onAction]);

  const reset = useCallback(() => {
    setVariables({});
    setOutput([]);
    setCurrentLine(0);
    setCompleted(false);
    setHistory([]);
    setError(null);
    onAction?.("reset", {});
  }, [onAction]);

  const handleProgramChange = useCallback((value: string) => {
    try {
      const parsed = JSON.parse(value);
      if (Array.isArray(parsed)) {
        setProgram(parsed);
        reset();
      }
    } catch {
      // Invalid JSON, ignore
    }
  }, [reset]);

  const stepsExecuted = history.length;

  return (
    <Card tone="coding" interactive className={["max-w-3xl mx-auto", className].filter(Boolean).join(" ")}>
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="font-bold text-text-primary text-sm">Execution Stepper Laboratory</h3>
            <p className="text-xs text-text-muted">
              Step through program execution — observe variable state and control flow
            </p>
          </div>
          <span className="text-xs font-mono text-text-muted bg-white px-2 py-1 rounded">
            {completed ? "Completed" : `Line ${currentLine + 1}/${program.length}`}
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
          <div className="flex-1 min-w-0">
            <div className="mb-4">
              <label className="text-[10px] font-bold text-text-muted uppercase tracking-wider mb-2 block">
                Program (JSON array of operations)
              </label>
              <textarea
                className="w-full px-3 py-2 rounded-lg border border-border bg-white text-sm text-text-primary focus:outline-none focus:ring-2 focus:ring-primary font-mono"
                value={JSON.stringify(program, null, 2)}
                onChange={(e) => handleProgramChange(e.target.value)}
                rows={6}
                disabled={sessionError !== null}
              />
            </div>

            <div className="mb-4 p-4 rounded-lg border border-border bg-white">
              <h4 className="font-bold text-text-primary text-sm mb-2">Variables</h4>
              <div className="flex flex-wrap gap-2">
                {Object.entries(variables).length === 0 ? (
                  <span className="text-text-muted text-sm">No variables yet</span>
                ) : (
                  Object.entries(variables).map(([name, value]) => (
                    <VariableBox key={name} name={name} value={value} highlighted />
                  ))
                )}
              </div>
            </div>

            <div className="mb-4 p-4 rounded-lg border border-border bg-white">
              <h4 className="font-bold text-text-primary text-sm mb-2">Output</h4>
              <pre className="font-mono text-sm text-text-primary bg-slate-50 p-3 rounded">
                {output.length === 0 ? "(no output)" : output.join("\n")}
              </pre>
            </div>

            <div className="flex gap-3 mt-4">
              <Button variant="outline" size="sm" onClick={stepBackward} disabled={history.length === 0}>
                Previous
              </Button>
              <Button variant="outline" size="sm" onClick={stepForward} disabled={completed || currentLine >= program.length}>
                Next Line
              </Button>
              <Button variant="ghost" size="sm" onClick={reset}>
                Reset
              </Button>
            </div>
          </div>

          <div className="w-full lg:w-72 space-y-3">
            <OperationCounter label="Lines executed" value={stepsExecuted} tone="neutral" />
            <OperationCounter label="Variables" value={Object.keys(variables).length} tone="success" />
            <OperationCounter label="Output lines" value={output.length} tone="warn" />
            <div className="rounded-lg border border-border bg-surface p-3 text-[11px]">
              <div className="font-bold text-text-primary mb-2">Current Line</div>
              {currentLine < program.length ? (
                <pre className="font-mono text-sm text-text-primary bg-slate-50 p-2 rounded overflow-auto max-h-40">
                  {JSON.stringify(program[currentLine], null, 2)}
                </pre>
              ) : (
                <span className="text-text-muted">Program completed</span>
              )}
            </div>
          </div>
        </div>
      </div>
    </Card>
  );
};

export default ExecutionStepperLab;