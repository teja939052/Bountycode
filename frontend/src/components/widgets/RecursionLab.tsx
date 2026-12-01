import { useState, useCallback, useMemo } from "react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";
import {
  StackFrame,
  MemoryCell,
  OperationCounter,
} from "@/components/visual-primitives";

export interface RecursionLabProps {
  skillId?: string;
  sessionId?: string | null;
  sessionStudentId?: string | null;
  parameters?: Record<string, unknown>;
  onAction?: (action: string, payload: Record<string, unknown>) => void;
  className?: string;
}

const RecursionLab = ({
  skillId,
  sessionId,
  sessionStudentId,
  parameters,
  onAction,
  className,
}: RecursionLabProps) => {
  const functionType = (parameters?.function_type as string) || "factorial"; // factorial, fibonacci, sum_array, binary_search, subsets, permutations, towers_of_hanoi
  const inputValue = Number(parameters?.input_value) || 5;
  const maxDepth = Number(parameters?.max_depth) || 10;

  const [callStack, setCallStack] = useState<Array<{
    id: string;
    functionName: string;
    params: Record<string, any>;
    localVars: Record<string, any>;
    returnValue: any;
    status: "active" | "returning" | "completed";
    depth: number;
  }>>([]);
  const [stepIndex, setStepIndex] = useState(0);
  const [frames, setFrames] = useState<Array<{
    callStack: Array<{
      id: string;
      functionName: string;
      params: Record<string, any>;
      localVars: Record<string, any>;
      returnValue: any;
      status: "active" | "returning" | "completed";
      depth: number;
    }>;
    action: string;
    description: string;
    currentDepth: number;
  }>>([]);
  const [result, setResult] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);
  const [completed, setCompleted] = useState(false);

  const isScored = parameters?.scored === true;
  const sessionError = isScored && (!sessionId || !sessionStudentId)
    ? "This scored activity requires an authorized server session. Please refresh the lesson."
    : null;

  const buildFrames = useCallback((fn: string, input: number) => {
    const newFrames: Array<{
      callStack: Array<{
        id: string;
        functionName: string;
        params: Record<string, any>;
        localVars: Record<string, any>;
        returnValue: any;
        status: "active" | "returning" | "completed";
        depth: number;
      }>;
      action: string;
      description: string;
      currentDepth: number;
    }> = [];

    const stack: Array<{
      id: string;
      functionName: string;
      params: Record<string, any>;
      localVars: Record<string, any>;
      returnValue: any;
      status: "active" | "returning" | "completed";
      depth: number;
      returnAddress: number;
    }> = [];

    if (fn === "factorial") {
      let frameId = 0;
      const pushFrame = (n: number, depth: number) => {
        const id = `frame_${frameId++}`;
        stack.push({
          id,
          functionName: "factorial",
          params: { n },
          localVars: {},
          returnValue: undefined,
          status: "active",
          depth,
          returnAddress: stack.length,
        });
        newFrames.push({
          callStack: stack.map(s => ({ ...s })),
          action: "call",
          description: `factorial(${n}) called`,
          currentDepth: depth,
        });
      };

      const popFrame = (returnValue: any, depth: number) => {
        const frame = stack[stack.length - 1];
        if (frame) {
          frame.status = "returning";
          frame.returnValue = returnValue;
          newFrames.push({
            callStack: stack.map(s => ({ ...s })),
            action: "return",
            description: `factorial(${frame.params.n}) returns ${returnValue}`,
            currentDepth: depth,
          });
          frame.status = "completed";
          stack.pop();
          newFrames.push({
            callStack: stack.map(s => ({ ...s })),
            action: "pop",
            description: `Frame for factorial(${frame.params.n}) popped`,
            currentDepth: depth - 1,
          });
        }
      };

      pushFrame(input, 0);

      // Simulate recursion
      const simulate = (n: number, depth: number): number => {
        if (depth > maxDepth) {
          newFrames.push({
            callStack: stack.map(s => ({ ...s })),
            action: "error",
            description: `Maximum recursion depth (${maxDepth}) exceeded`,
            currentDepth: depth,
          });
          return 0;
        }

        if (n <= 1) {
          popFrame(1, depth);
          return 1;
        }

        // Before recursive call
        newFrames.push({
          callStack: stack.map(s => ({ ...s })),
          action: "before_call",
          description: `factorial(${n}) calling factorial(${n - 1})`,
          currentDepth: depth,
        });

        pushFrame(n - 1, depth + 1);
        const recursiveResult = simulate(n - 1, depth + 1);

        // After recursive call returns
        const result = n * recursiveResult;
        newFrames.push({
          callStack: stack.map(s => ({ ...s })),
          action: "compute",
          description: `factorial(${n}) = ${n} × ${recursiveResult} = ${result}`,
          currentDepth: depth,
        });

        popFrame(result, depth);
        return result;
      };

      const finalResult = simulate(input, 0);
      newFrames.push({
        callStack: [],
        action: "complete",
        description: `factorial(${input}) = ${finalResult}`,
        currentDepth: 0,
      });
      setResult(finalResult);
    }

    if (fn === "fibonacci") {
      let frameId = 0;
      const pushFrame = (n: number, depth: number) => {
        const id = `frame_${frameId++}`;
        stack.push({
          id,
          functionName: "fibonacci",
          params: { n },
          localVars: {},
          returnValue: undefined,
          status: "active",
          depth,
          returnAddress: stack.length,
        });
        newFrames.push({
          callStack: stack.map(s => ({ ...s })),
          action: "call",
          description: `fibonacci(${n}) called`,
          currentDepth: depth,
        });
      };

      const popFrame = (returnValue: any, depth: number) => {
        const frame = stack[stack.length - 1];
        if (frame) {
          frame.status = "returning";
          frame.returnValue = returnValue;
          newFrames.push({
            callStack: stack.map(s => ({ ...s })),
            action: "return",
            description: `fibonacci(${frame.params.n}) returns ${returnValue}`,
            currentDepth: depth,
          });
          frame.status = "completed";
          stack.pop();
          newFrames.push({
            callStack: stack.map(s => ({ ...s })),
            action: "pop",
            description: `Frame for fibonacci(${frame.params.n}) popped`,
            currentDepth: depth - 1,
          });
        }
      };

      const simulate = (n: number, depth: number): number => {
        if (depth > maxDepth) {
          newFrames.push({
            callStack: stack.map(s => ({ ...s })),
            action: "error",
            description: `Maximum recursion depth (${maxDepth}) exceeded`,
            currentDepth: depth,
          });
          return 0;
        }

        if (n <= 1) {
          popFrame(n, depth);
          return n;
        }

        newFrames.push({
          callStack: stack.map(s => ({ ...s })),
          action: "before_call",
          description: `fibonacci(${n}) calling fibonacci(${n - 1}) and fibonacci(${n - 2})`,
          currentDepth: depth,
        });

        pushFrame(n - 1, depth + 1);
        const result1 = simulate(n - 1, depth + 1);

        pushFrame(n - 2, depth + 1);
        const result2 = simulate(n - 2, depth + 1);

        const result = result1 + result2;
        newFrames.push({
          callStack: stack.map(s => ({ ...s })),
          action: "compute",
          description: `fibonacci(${n}) = ${result1} + ${result2} = ${result}`,
          currentDepth: depth,
        });

        popFrame(result, depth);
        return result;
      };

      pushFrame(input, 0);
      const finalResult = simulate(input, 0);
      newFrames.push({
        callStack: [],
        action: "complete",
        description: `fibonacci(${input}) = ${finalResult}`,
        currentDepth: 0,
      });
      setResult(finalResult);
    }

    if (fn === "sum_array") {
      const array = Array.from({ length: input }, (_, i) => i + 1);
      let frameId = 0;

      const pushFrame = (index: number, depth: number) => {
        const id = `frame_${frameId++}`;
        stack.push({
          id,
          functionName: "sum_array",
          params: { index, array: array.slice(0, index + 1) },
          localVars: { partialSum: 0 },
          returnValue: undefined,
          status: "active",
          depth,
          returnAddress: stack.length,
        });
        newFrames.push({
          callStack: stack.map(s => ({ ...s })),
          action: "call",
          description: `sum_array called with index ${index} (element ${array[index]})`,
          currentDepth: depth,
        });
      };

      const popFrame = (returnValue: any, depth: number) => {
        const frame = stack[stack.length - 1];
        if (frame) {
          frame.status = "returning";
          frame.returnValue = returnValue;
          newFrames.push({
            callStack: stack.map(s => ({ ...s })),
            action: "return",
            description: `sum_array(index=${frame.params.index}) returns ${returnValue}`,
            currentDepth: depth,
          });
          frame.status = "completed";
          stack.pop();
          newFrames.push({
            callStack: stack.map(s => ({ ...s })),
            action: "pop",
            description: `Frame for sum_array(index=${frame.params.index}) popped`,
            currentDepth: depth - 1,
          });
        }
      };

      const simulate = (index: number, depth: number): number => {
        if (depth > maxDepth) return 0;
        if (index < 0) {
          popFrame(0, depth);
          return 0;
        }

        pushFrame(index, depth);
        const current = simulate(index - 1, depth + 1);
        const result = array[index] + current;

        newFrames.push({
          callStack: stack.map(s => ({ ...s })),
          action: "compute",
          description: `sum_array(${index}) = ${array[index]} + ${current} = ${result}`,
          currentDepth: depth,
        });

        popFrame(result, depth);
        return result;
      };

      pushFrame(input - 1, 0);
      const finalResult = simulate(input - 1, 0);
      newFrames.push({
        callStack: [],
        action: "complete",
        description: `sum of [${array.join(", ")}] = ${finalResult}`,
        currentDepth: 0,
      });
      setResult(finalResult);
    }

    if (fn === "towers_of_hanoi") {
      const n = Math.min(input, 4); // Limit for visualization
      let frameId = 0;

      const pushFrame = (n: number, from: string, to: string, aux: string, depth: number) => {
        const id = `frame_${frameId++}`;
        stack.push({
          id,
          functionName: "hanoi",
          params: { n, from, to, aux },
          localVars: {},
          returnValue: undefined,
          status: "active",
          depth,
          returnAddress: stack.length,
        });
        newFrames.push({
          callStack: stack.map(s => ({ ...s })),
          action: "call",
          description: `hanoi(${n}, ${from}, ${to}, ${aux})`,
          currentDepth: depth,
        });
      };

      const popFrame = (depth: number) => {
        const frame = stack[stack.length - 1];
        if (frame) {
          frame.status = "returning";
          newFrames.push({
            callStack: stack.map(s => ({ ...s })),
            action: "return",
            description: `hanoi(${frame.params.n}, ${frame.params.from}, ${frame.params.to}, ${frame.params.aux}) returns`,
            currentDepth: depth,
          });
          frame.status = "completed";
          stack.pop();
          newFrames.push({
            callStack: stack.map(s => ({ ...s })),
            action: "pop",
            description: `Frame for hanoi(${frame.params.n}) popped`,
            currentDepth: depth - 1,
          });
        }
      };

      const simulate = (n: number, from: string, to: string, aux: string, depth: number) => {
        if (depth > maxDepth || n === 0) return;
        if (n === 1) {
          pushFrame(1, from, to, aux, depth);
          newFrames.push({
            callStack: stack.map(s => ({ ...s })),
            action: "move",
            description: `Move disk 1 from ${from} to ${to}`,
            currentDepth: depth,
          });
          popFrame(depth);
          return;
        }

        pushFrame(n, from, to, aux, depth);

        newFrames.push({
          callStack: stack.map(s => ({ ...s })),
          action: "before_call",
          description: `hanoi(${n}, ${from}, ${to}, ${aux}) — move ${n-1} from ${from} to ${aux}`,
          currentDepth: depth,
        });

        simulate(n - 1, from, aux, to, depth + 1);

        newFrames.push({
          callStack: stack.map(s => ({ ...s })),
          action: "move",
          description: `Move disk ${n} from ${from} to ${to}`,
          currentDepth: depth,
        });

        newFrames.push({
          callStack: stack.map(s => ({ ...s })),
          action: "before_call",
          description: `hanoi(${n}, ${from}, ${to}, ${aux}) — move ${n-1} from ${aux} to ${to}`,
          currentDepth: depth,
        });

        simulate(n - 1, aux, to, from, depth + 1);

        popFrame(depth);
      };

      pushFrame(n, "A", "C", "B", 0);
      simulate(n, "A", "C", "B", 0);
      newFrames.push({
        callStack: [],
        action: "complete",
        description: `Tower of Hanoi (${n} disks) solved in ${Math.pow(2, n) - 1} moves`,
        currentDepth: 0,
      });
      setResult(Math.pow(2, n) - 1);
    }

    setFrames(newFrames);
    setStepIndex(0);
    setCompleted(false);
    setCallStack([]);
  }, [maxDepth]);

  const stepForward = useCallback(() => {
    if (stepIndex >= frames.length - 1) return;
    const nextFrame = frames[stepIndex + 1];
    setStepIndex(i => i + 1);
    setCallStack(nextFrame.callStack);
    onAction?.("step_forward", { step: stepIndex + 1, action: nextFrame.action });
  }, [stepIndex, frames, onAction]);

  const stepBackward = useCallback(() => {
    if (stepIndex <= 0) return;
    const prevFrame = frames[stepIndex - 1];
    setStepIndex(i => i - 1);
    setCallStack(prevFrame.callStack);
    onAction?.("step_backward", { step: stepIndex - 1, action: prevFrame.action });
  }, [stepIndex, frames, onAction]);

  const reset = useCallback(() => {
    setCallStack([]);
    setFrames([]);
    setStepIndex(0);
    setResult(null);
    setError(null);
    setCompleted(false);
    onAction?.("reset", {});
  }, [onAction]);

  const runOperation = useCallback((fn: string) => {
    setError(null);
    buildFrames(fn, inputValue);
  }, [buildFrames, inputValue]);

  const maxStackDepth = useMemo(() => {
    if (callStack.length === 0) return 0;
    return Math.max(...callStack.map(f => f.depth));
  }, [callStack]);

  return (
    <Card tone="coding" interactive className={["max-w-4xl mx-auto", className].filter(Boolean).join(" ")}>
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="font-bold text-text-primary text-sm">Recursion Laboratory</h3>
            <p className="text-xs text-text-muted">
              Call stack visualization, base cases, return values, memoization
            </p>
          </div>
          <div className="flex items-center gap-2">
            <input
              type="number"
              min="0"
              max={maxDepth}
              value={inputValue}
              onChange={(e) => {
                const val = Number(e.target.value);
                if (!Number.isNaN(val)) onAction?.("change_input", { input_value: val });
              }}
              className="w-20 px-2 py-1 rounded border border-border bg-white text-sm text-text-primary focus:outline-none focus:ring-2 focus:ring-primary"
              disabled={sessionError !== null}
            />
            <select
              className="text-xs font-mono text-text-muted bg-white px-2 py-1 rounded border border-border"
              value={functionType}
              onChange={(e) => {
                onAction?.("change_function", { function_type: e.target.value });
                runOperation(e.target.value);
              }}
              disabled={sessionError !== null}
            >
              <option value="factorial">Factorial</option>
              <option value="fibonacci">Fibonacci</option>
              <option value="sum_array">Sum Array</option>
              <option value="towers_of_hanoi">Tower of Hanoi</option>
            </select>
          </div>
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
            {/* Call Stack Visualization */}
            <div>
              <h4 className="font-bold text-text-primary text-sm mb-2">Call Stack</h4>
              <div className="space-y-2 max-h-96 overflow-y-auto">
                {callStack.length === 0 ? (
                  <div className="text-text-muted text-center py-8">
                    {completed ? "Execution complete" : "No active calls — click a function to start"}
                  </div>
                ) : (
                  [...callStack].reverse().map((frame, idx) => (
                    <StackFrame
                      key={frame.id}
                      functionName={frame.functionName}
                      args={frame.params}
                      locals={frame.localVars}
                      active={frame.status === "active" && idx === 0}
                      completed={frame.status === "completed"}
                      returned={frame.returnValue !== undefined && frame.returnValue !== null ? frame.returnValue : undefined}
                    />
                  ))
                )}
              </div>
            </div>

            {frames.length > 0 && (
              <div className="p-3 rounded-lg bg-blue-50 border border-blue-200">
                <div className="flex items-center justify-between">
                  <span className="font-bold text-text-primary text-sm">Step {stepIndex + 1} / {frames.length}</span>
                  <span className="text-xs font-mono text-blue-600">{frames[stepIndex]?.action}</span>
                </div>
                <p className="text-sm text-text-secondary mt-1">{frames[stepIndex]?.description}</p>
                <div className="text-xs text-text-muted mt-1">
                  Depth: {frames[stepIndex]?.currentDepth} / {maxStackDepth}
                </div>
              </div>
            )}

            {result !== null && (
              <div className="p-3 rounded-lg bg-emerald-50 border border-emerald-200">
                <span className="font-bold text-emerald-800">Result: </span>
                <span className="font-mono text-emerald-600">{result}</span>
              </div>
            )}

            {error && (
              <div className="rounded-lg border border-rose-400/30 p-3 bg-rose-500/5">
                <span className="text-xs text-rose-600">{error}</span>
              </div>
            )}

            <div className="flex flex-wrap gap-2">
              <Button variant="outline" size="sm" onClick={stepBackward} disabled={stepIndex <= 0}>
                Previous
              </Button>
              <Button variant="outline" size="sm" onClick={stepForward} disabled={stepIndex >= frames.length - 1}>
                Next Step
              </Button>
              <Button variant="ghost" size="sm" onClick={reset}>
                Reset
              </Button>
            </div>
          </div>

          <div className="w-full lg:w-72 space-y-3">
            <OperationCounter label="Frames" value={callStack.length} tone="neutral" />
            <OperationCounter label="Max Depth" value={maxStackDepth} tone="warn" />
            <OperationCounter label="Steps" value={frames.length} tone="success" />
            <div className="rounded-lg border border-border bg-surface p-3 text-[11px]">
              <div className="font-bold text-text-primary mb-2">Function Controls</div>
              <div className="space-y-1">
                <Button variant="outline" size="xs" className="w-full justify-start" onClick={() => runOperation("factorial")} disabled={sessionError !== null}>Factorial</Button>
                <Button variant="outline" size="xs" className="w-full justify-start" onClick={() => runOperation("fibonacci")} disabled={sessionError !== null}>Fibonacci</Button>
                <Button variant="outline" size="xs" className="w-full justify-start" onClick={() => runOperation("sum_array")} disabled={sessionError !== null}>Sum Array</Button>
                <Button variant="outline" size="xs" className="w-full justify-start" onClick={() => runOperation("towers_of_hanoi")} disabled={sessionError !== null}>Tower of Hanoi</Button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </Card>
  );
};

export default RecursionLab;