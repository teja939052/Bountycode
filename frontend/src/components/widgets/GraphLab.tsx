import { useState, useCallback, useMemo } from "react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";
import { Play, RefreshCw, Plus, Trash2, Search } from "lucide-react";

export interface GraphLabProps {
  skillId?: string;
  sessionId?: string | null;
  sessionStudentId?: string | null;
  parameters?: Record<string, unknown>;
  onAction?: (action: string, payload: Record<string, unknown>) => void;
  className?: string;
}

const DEFAULT_GRAPH: Record<string, string[]> = {
  A: ["B", "C"],
  B: ["A", "D", "E"],
  C: ["A", "F"],
  D: ["B"],
  E: ["B", "F"],
  F: ["C", "E"],
};

const bfs = (graph: Record<string, string[]>, start: string) => {
  const visited: string[] = [];
  const queue: string[] = [start];
  const seen = new Set<string>([start]);
  const steps: Array<{ node: string; visited: string[]; queue: string[] }> = [];
  while (queue.length > 0) {
    const node = queue.shift()!;
    visited.push(node);
    steps.push({ node, visited: [...visited], queue: [...queue] });
    for (const neighbor of graph[node] || []) {
      if (!seen.has(neighbor)) {
        seen.add(neighbor);
        queue.push(neighbor);
      }
    }
  }
  return steps;
};

const dfs = (graph: Record<string, string[]>, start: string) => {
  const visited: string[] = [];
  const seen = new Set<string>();
  const steps: Array<{ node: string; visited: string[] }> = [];
  const visit = (node: string) => {
    seen.add(node);
    visited.push(node);
    steps.push({ node, visited: [...visited] });
    for (const neighbor of graph[node] || []) {
      if (!seen.has(neighbor)) visit(neighbor);
    }
  };
  visit(start);
  return steps;
};

const GraphLab = ({
  skillId,
  sessionId,
  sessionStudentId,
  parameters,
  onAction,
  className,
}: GraphLabProps) => {
  const [graph, setGraph] = useState<Record<string, string[]>>(
    parameters?.graph ? { ...(parameters.graph as Record<string, string[]>) } : { ...DEFAULT_GRAPH }
  );
  const [algorithm, setAlgorithm] = useState<"bfs" | "dfs">("bfs");
  const [startNode, setStartNode] = useState("A");
  const [steps, setSteps] = useState<Array<{ node: string; visited: string[]; queue?: string[] }>>([]);
  const [stepIndex, setStepIndex] = useState(0);
  const [output, setOutput] = useState<string[]>([]);
  const [error, setError] = useState<string | null>(null);

  const nodes = useMemo(() => Object.keys(graph), [graph]);

  const runAlgorithm = useCallback(() => {
    if (!startNode || !graph[startNode]) {
      setError("Start node not in graph");
      return;
    }
    setError(null);
    const result = algorithm === "bfs" ? bfs(graph, startNode) : dfs(graph, startNode);
    setSteps(result);
    setStepIndex(0);
    setOutput([`${algorithm.toUpperCase()} starting from ${startNode}`]);
    onAction?.(algorithm, { startNode, graph, steps: result.length });
  }, [graph, algorithm, startNode, onAction]);

  const stepForward = useCallback(() => {
    if (stepIndex < steps.length - 1) setStepIndex((i) => i + 1);
  }, [steps, stepIndex]);

  const stepBackward = useCallback(() => {
    if (stepIndex > 0) setStepIndex((i) => i - 1);
  }, [stepIndex]);

  const reset = useCallback(() => {
    setSteps([]);
    setStepIndex(0);
    setOutput([]);
    setError(null);
    onAction?.("reset", { graph });
  }, [onAction]);

  const current = steps[stepIndex];
  const visitedSet = new Set(current?.visited || []);

  return (
    <Card tone="coding" interactive className={["max-w-3xl mx-auto", className].filter(Boolean).join(" ")}>
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="font-bold text-text-primary text-sm">Graph Laboratory</h3>
            <p className="text-xs text-text-muted">
              BFS and DFS traversal — discover connectivity and order
            </p>
          </div>
          <span className="text-xs font-mono text-text-muted bg-white px-2 py-1 rounded">
            O(V + E)
          </span>
        </div>
      </div>

      <div className="p-6">
        <div className="flex flex-col lg:flex-row gap-6">
          <div className="flex-1 min-w-0">
            <div className="mb-4">
              <label className="text-[10px] font-bold text-text-muted uppercase tracking-wider mb-2 block">
                Algorithm
              </label>
              <div className="flex gap-2">
                <Button variant={algorithm === "bfs" ? "primary" : "outline"} size="sm" onClick={() => setAlgorithm("bfs")}>
                  BFS
                </Button>
                <Button variant={algorithm === "dfs" ? "primary" : "outline"} size="sm" onClick={() => setAlgorithm("dfs")}>
                  DFS
                </Button>
              </div>
            </div>

            <div className="mb-4 p-4 rounded-lg border border-border bg-white space-y-3">
              <div className="flex gap-2">
                <input
                  placeholder="start node"
                  className="flex-1 px-3 py-2 rounded-lg border border-border bg-white text-sm focus:outline-none focus:ring-2 focus:ring-primary text-uppercase"
                  value={startNode}
                  onChange={(e) => setStartNode(e.target.value.toUpperCase())}
                />
                <Button variant="primary" size="sm" onClick={runAlgorithm}>
                  <Play size={12} className="mr-2" /> Run
                </Button>
              </div>
              <div className="flex gap-2 mt-2">
                <span className="text-[10px] text-text-muted">Nodes:</span>
                {nodes.map((n) => (
                  <span key={n} className={`px-2 py-1 rounded text-[10px] ${visitedSet.has(n) ? "bg-emerald-100 text-emerald-700 border-emerald-200" : "bg-white text-text-muted border border-border"}`}>
                    {n}
                  </span>
                ))}
              </div>
            </div>
          </div>

          <div className="w-full lg:w-72 space-y-3">
            <div className="h-40 flex items-center justify-center gap-2 border-b border-border pb-2">
              {nodes.map((n) => (
                <div key={n} className="flex flex-col items-center gap-1">
                  <div
                    className={`w-10 h-10 rounded-full border flex items-center justify-center font-bold text-xs transition-all ${
                      visitedSet.has(n) ? "bg-emerald-100 border-emerald-500 text-emerald-700" : "border-border bg-white text-text-primary"
                    }`}
                  >
                    {n}
                  </div>
                  <div
                    className={`w-[2px] h-4 bg-current ${
                      current?.node === n ? "bg-primary" : "text-text-muted"
                    }`}
                  />
                </div>
              ))}
            </div>
            <div className="space-y-2">
              <div className="flex justify-between text-[10px]">
                <span className="text-text-muted">Algorithm</span>
                <span className="font-mono text-text-primary">{algorithm.toUpperCase()}</span>
              </div>
              <div className="flex justify-between text-[10px]">
                <span className="text-text-muted">Visited</span>
                <span className="font-mono text-text-primary">{current?.visited.length || 0}</span>
              </div>
              <div className="flex justify-between text-[10px]">
                <span className="text-text-muted">Step</span>
                <span className="font-mono text-text-primary">{stepIndex + 1} / {steps.length}</span>
              </div>
            </div>
            <div className="rounded-lg border border-border bg-surface p-3 text-[11px]">
              <div className="font-bold text-text-primary mb-2">Visit Order</div>
              <div className="font-mono text-sm text-text-primary bg-slate-50 p-2 rounded overflow-auto">
                {current?.visited.join(" → ") || "—"}
              </div>
            </div>
            <div className="flex gap-2 mt-4">
              <Button variant="outline" size="sm" onClick={stepBackward} disabled={stepIndex <= 0}>
                Previous
              </Button>
              <Button variant="outline" size="sm" onClick={stepForward} disabled={stepIndex >= steps.length - 1 || steps.length === 0}>
                Next
              </Button>
              <Button variant="outline" size="sm" onClick={reset}>
                <RefreshCw size={12} />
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

export default GraphLab;
