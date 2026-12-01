import { useState, useCallback, useMemo } from "react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";
import {
  MemoryCell,
  PointerArrow,
  OperationCounter,
} from "@/components/visual-primitives";

export interface GraphLabProps {
  skillId?: string;
  sessionId?: string | null;
  sessionStudentId?: string | null;
  parameters?: Record<string, unknown>;
  onAction?: (action: string, payload: Record<string, unknown>) => void;
  className?: string;
}

interface GraphNode {
  id: string;
  value: string | number;
  x: number;
  y: number;
  visited: boolean;
  distance: number | null;
  color: string;
}

interface GraphEdge {
  from: string;
  to: string;
  weight: number;
  directed: boolean;
}

const GraphLab = ({
  skillId,
  sessionId,
  sessionStudentId,
  parameters,
  onAction,
  className,
}: GraphLabProps) => {
  const algorithm = (parameters?.algorithm as string) || "bfs"; // bfs, dfs, dijkstra, topological, mst_prim, mst_kruskal
  const isDirected = Boolean(parameters?.directed);

  const initialNodes = Array.isArray(parameters?.nodes)
    ? (parameters.nodes as any[]).slice()
    : [
        { id: "A", value: "A", x: 100, y: 100, visited: false, distance: null, color: "#3b82f6" },
        { id: "B", value: "B", x: 250, y: 50, visited: false, distance: null, color: "#3b82f6" },
        { id: "C", value: "C", x: 250, y: 150, visited: false, distance: null, color: "#3b82f6" },
        { id: "D", value: "D", x: 400, y: 50, visited: false, distance: null, color: "#3b82f6" },
        { id: "E", value: "E", x: 400, y: 150, visited: false, distance: null, color: "#3b82f6" },
        { id: "F", value: "F", x: 550, y: 100, visited: false, distance: null, color: "#3b82f6" },
      ];

  const initialEdges = Array.isArray(parameters?.edges)
    ? (parameters.edges as any[]).slice()
    : [
        { from: "A", to: "B", weight: 4, directed: false },
        { from: "A", to: "C", weight: 2, directed: false },
        { from: "B", to: "D", weight: 5, directed: false },
        { from: "C", to: "D", weight: 1, directed: false },
        { from: "C", to: "E", weight: 3, directed: false },
        { from: "D", to: "F", weight: 2, directed: false },
        { from: "E", to: "F", weight: 6, directed: false },
      ];

  const [nodes, setNodes] = useState<GraphNode[]>(() => initialNodes.map(n => ({ ...n })));
  const [edges, setEdges] = useState<GraphEdge[]>(() => initialEdges.map(e => ({ ...e })));
  const [stepIndex, setStepIndex] = useState(0);
  const [frames, setFrames] = useState<Array<{
    nodes: GraphNode[];
    edges: GraphEdge[];
    queue: string[];
    stack: string[];
    visited: Set<string>;
    action: string;
    description: string;
    current?: string;
    frontier?: string[];
  }>>([]);
  const [currentNodeId, setCurrentNodeId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [completed, setCompleted] = useState(false);

  const isScored = parameters?.scored === true;
  const sessionError = isScored && (!sessionId || !sessionStudentId)
    ? "This scored activity requires an authorized server session. Please refresh the lesson."
    : null;

  const findNode = useCallback((id: string) => nodes.find(n => n.id === id), [nodes]);
  const getNeighbors = useCallback((id: string) => {
    return edges
      .filter(e => e.from === id || (!e.directed && e.to === id))
      .map(e => e.from === id ? e.to : e.from);
  }, [edges]);

  const getEdge = useCallback((from: string, to: string) => {
    return edges.find(e => (e.from === from && e.to === to) || (!e.directed && e.from === to && e.to === from));
  }, [edges]);

  const buildFrames = useCallback((algo: string) => {
    const newFrames: Array<{
      nodes: GraphNode[];
      edges: GraphEdge[];
      queue: string[];
      stack: string[];
      visited: Set<string>;
      action: string;
      description: string;
      current?: string;
      frontier?: string[];
    }> = [];

    const resetVisited = (nodes: GraphNode[]) => nodes.map(n => ({ ...n, visited: false, distance: null, color: "#3b82f6" }));

    if (algo === "bfs") {
      const startId = parameters?.start_node || "A";
      const queue = [startId];
      const visited = new Set<string>([startId]);
      const updatedNodes = resetVisited(nodes);
      const startNode = updatedNodes.find(n => n.id === startId);
      if (startNode) { startNode.visited = true; startNode.distance = 0; startNode.color = "#10b981"; }

      newFrames.push({
        nodes: updatedNodes,
        edges: [...edges],
        queue: [...queue],
        stack: [],
        visited: new Set(visited),
        action: "start",
        description: `BFS starting from ${startId}`,
        current: startId,
        frontier: [...queue],
      });

      while (queue.length > 0) {
        const current = queue.shift()!;
        const currentNode = updatedNodes.find(n => n.id === current);
        if (currentNode) currentNode.color = "#f59e0b";

        newFrames.push({
          nodes: updatedNodes.map(n => ({ ...n })),
          edges: [...edges],
          queue: [...queue],
          stack: [],
          visited: new Set(visited),
          action: "dequeue",
          description: `Dequeue ${current}, exploring neighbors`,
          current,
          frontier: [...queue],
        });

        const neighbors = getNeighbors(current);
        for (const neighborId of neighbors) {
          if (!visited.has(neighborId)) {
            visited.add(neighborId);
            queue.push(neighborId);
            const neighbor = updatedNodes.find(n => n.id === neighborId);
            if (neighbor) {
              neighbor.visited = true;
              neighbor.distance = (currentNode?.distance || 0) + 1;
              neighbor.color = "#10b981";
            }
            const edge = getEdge(current, neighborId);
            newFrames.push({
              nodes: updatedNodes.map(n => ({ ...n })),
              edges: [...edges],
              queue: [...queue],
              stack: [],
              visited: new Set(visited),
              action: "enqueue",
              description: `Enqueue neighbor ${neighborId} (distance ${neighbor?.distance})`,
              current,
              frontier: [...queue],
            });
          }
        }
      }

      newFrames.push({
        nodes: updatedNodes.map(n => ({ ...n })),
        edges: [...edges],
        queue: [],
        stack: [],
        visited,
        action: "complete",
        description: `BFS complete. All reachable nodes visited.`,
        frontier: [],
      });
    }

    if (algo === "dfs") {
      const startId = parameters?.start_node || "A";
      const stack = [startId];
      const visited = new Set<string>();
      const updatedNodes = resetVisited(nodes);

      newFrames.push({
        nodes: updatedNodes,
        edges: [...edges],
        queue: [],
        stack: [...stack],
        visited: new Set(visited),
        action: "start",
        description: `DFS starting from ${startId}`,
        current: startId,
        frontier: [...stack],
      });

      while (stack.length > 0) {
        const current = stack.pop()!;
        if (visited.has(current)) continue;
        visited.add(current);
        const currentNode = updatedNodes.find(n => n.id === current);
        if (currentNode) { currentNode.visited = true; currentNode.color = "#10b981"; }

        newFrames.push({
          nodes: updatedNodes.map(n => ({ ...n })),
          edges: [...edges],
          queue: [],
          stack: [...stack],
          visited: new Set(visited),
          action: "visit",
          description: `Visit ${current}`,
          current,
          frontier: [...stack],
        });

        const neighbors = getNeighbors(current).reverse();
        for (const neighborId of neighbors) {
          if (!visited.has(neighborId)) {
            stack.push(neighborId);
          }
        }
      }

      newFrames.push({
        nodes: updatedNodes.map(n => ({ ...n })),
        edges: [...edges],
        queue: [],
        stack: [],
        visited,
        action: "complete",
        description: `DFS complete. All reachable nodes visited.`,
        frontier: [],
      });
    }

    if (algo === "dijkstra") {
      const startId = parameters?.start_node || "A";
      const updatedNodes = resetVisited(nodes);
      const startNode = updatedNodes.find(n => n.id === startId);
      if (startNode) { startNode.distance = 0; startNode.color = "#10b981"; }

      const distances = new Map<string, number>();
      distances.set(startId, 0);
      const pq: Array<{ id: string; dist: number }> = [{ id: startId, dist: 0 }];
      const visited = new Set<string>();

      newFrames.push({
        nodes: updatedNodes.map(n => ({ ...n })),
        edges: [...edges],
        queue: [],
        stack: [],
        visited: new Set(visited),
        action: "start",
        description: `Dijkstra starting from ${startId}`,
        current: startId,
        frontier: [startId],
      });

      while (pq.length > 0) {
        pq.sort((a, b) => a.dist - b.dist);
        const { id: current, dist } = pq.shift()!;
        if (visited.has(current)) continue;
        visited.add(current);
        const currentNode = updatedNodes.find(n => n.id === current);
        if (currentNode) { currentNode.visited = true; currentNode.color = "#f59e0b"; }

        newFrames.push({
          nodes: updatedNodes.map(n => ({ ...n })),
          edges: [...edges],
          queue: [],
          stack: [],
          visited: new Set(visited),
          action: "extract_min",
          description: `Extract min: ${current} (dist=${dist})`,
          current,
          frontier: pq.map(x => x.id),
        });

        const neighbors = getNeighbors(current);
        for (const neighborId of neighbors) {
          if (visited.has(neighborId)) continue;
          const edge = getEdge(current, neighborId);
          const weight = edge?.weight || 1;
          const newDist = dist + weight;
          const oldDist = distances.get(neighborId) || Infinity;
          if (newDist < oldDist) {
            distances.set(neighborId, newDist);
            pq.push({ id: neighborId, dist: newDist });
            const neighbor = updatedNodes.find(n => n.id === neighborId);
            if (neighbor) {
              neighbor.distance = newDist;
              neighbor.color = "#f59e0b";
            }
            newFrames.push({
              nodes: updatedNodes.map(n => ({ ...n })),
              edges: [...edges],
              queue: [],
              stack: [],
              visited: new Set(visited),
              action: "relax",
              description: `Relax edge ${current}→${neighborId}: new distance ${newDist}`,
              current,
              frontier: pq.map(x => x.id),
            });
          }
        }
      }

      newFrames.push({
        nodes: updatedNodes.map(n => ({ ...n })),
        edges: [...edges],
        queue: [],
        stack: [],
        visited,
        action: "complete",
        description: `Dijkstra complete. Shortest distances from ${startId}: ${Array.from(distances.entries()).map(([k, v]) => `${k}=${v}`).join(", ")}`,
        frontier: [],
      });
    }

    if (algo === "topological") {
      const updatedNodes = resetVisited(nodes);
      const inDegree = new Map<string, number>();
      nodes.forEach(n => inDegree.set(n.id, 0));
      edges.forEach(e => {
        inDegree.set(e.to, (inDegree.get(e.to) || 0) + 1);
        if (!e.directed) inDegree.set(e.from, (inDegree.get(e.from) || 0) + 1);
      });

      const queue = Array.from(inDegree.entries()).filter(([_, d]) => d === 0).map(([id]) => id);
      const result: string[] = [];

      newFrames.push({
        nodes: updatedNodes,
        edges: [...edges],
        queue: [...queue],
        stack: [],
        visited: new Set(),
        action: "start",
        description: `Topological sort (Kahn's algorithm) — nodes with in-degree 0: ${queue.join(", ")}`,
        frontier: [...queue],
      });

      while (queue.length > 0) {
        const current = queue.shift()!;
        result.push(current);
        const currentNode = updatedNodes.find(n => n.id === current);
        if (currentNode) { currentNode.visited = true; currentNode.color = "#10b981"; }

        newFrames.push({
          nodes: updatedNodes.map(n => ({ ...n })),
          edges: [...edges],
          queue: [...queue],
          stack: [],
          visited: new Set(result),
          action: "process",
          description: `Process ${current}, add to result`,
          current,
          frontier: [...queue],
        });

        const outEdges = edges.filter(e => e.from === current);
        for (const edge of outEdges) {
          const newDeg = (inDegree.get(edge.to) || 0) - 1;
          inDegree.set(edge.to, newDeg);
          if (newDeg === 0) queue.push(edge.to);
        }
      }

      newFrames.push({
        nodes: updatedNodes.map(n => ({ ...n })),
        edges: [...edges],
        queue: [],
        stack: [],
        visited: new Set(result),
        action: "complete",
        description: `Topological order: ${result.join(" → ")}`,
        frontier: [],
      });
    }

    if (algo === "mst_prim") {
      const startId = parameters?.start_node || "A";
      const updatedNodes = resetVisited(nodes);
      const startNode = updatedNodes.find(n => n.id === startId);
      if (startNode) startNode.color = "#10b981";

      const inMST = new Set<string>([startId]);
      const mstEdges: GraphEdge[] = [];
      const candidateEdges = edges.filter(e => e.from === startId || (!e.directed && e.to === startId));

      newFrames.push({
        nodes: updatedNodes,
        edges: [...edges],
        queue: [],
        stack: [],
        visited: new Set(inMST),
        action: "start",
        description: `Prim's MST starting from ${startId}`,
        current: startId,
        frontier: [],
      });

      while (inMST.size < nodes.length) {
        let minEdge: GraphEdge | null = null;
        for (const edge of edges) {
          const fromIn = inMST.has(edge.from);
          const toIn = inMST.has(edge.to);
          if (fromIn !== toIn) {
            if (!minEdge || edge.weight < minEdge.weight) minEdge = edge;
          }
        }
        if (!minEdge) break;

        const newNode = inMST.has(minEdge.from) ? minEdge.to : minEdge.from;
        inMST.add(newNode);
        mstEdges.push(minEdge);
        const newNodeObj = updatedNodes.find(n => n.id === newNode);
        if (newNodeObj) newNodeObj.color = "#10b981";

        newFrames.push({
          nodes: updatedNodes.map(n => ({ ...n })),
          edges: [...edges],
          queue: [],
          stack: [],
          visited: new Set(inMST),
          action: "add_edge",
          description: `Add edge ${minEdge.from}—${minEdge.to} (weight ${minEdge.weight}) to MST`,
          current: newNode,
          frontier: [],
        });
      }

      const totalWeight = mstEdges.reduce((sum, e) => sum + e.weight, 0);
      newFrames.push({
        nodes: updatedNodes.map(n => ({ ...n })),
        edges: [...edges],
        queue: [],
        stack: [],
        visited: new Set(inMST),
        action: "complete",
        description: `MST complete (Prim's). Total weight: ${totalWeight}`,
        frontier: [],
      });
    }

    if (algo === "mst_kruskal") {
      const updatedNodes = resetVisited(nodes);
      const sortedEdges = [...edges].sort((a, b) => a.weight - b.weight);
      const parent = new Map<string, string>();
      const rank = new Map<string, number>();
      nodes.forEach(n => { parent.set(n.id, n.id); rank.set(n.id, 0); });

      const find = (x: string): string => {
        if (parent.get(x) !== x) parent.set(x, find(parent.get(x)!));
        return parent.get(x)!;
      };
      const union = (x: string, y: string) => {
        const rx = find(x), ry = find(y);
        if (rx === ry) return false;
        if ((rank.get(rx) || 0) < (rank.get(ry) || 0)) parent.set(rx, ry);
        else if ((rank.get(rx) || 0) > (rank.get(ry) || 0)) parent.set(ry, rx);
        else { parent.set(ry, rx); rank.set(rx, (rank.get(rx) || 0) + 1); }
        return true;
      };

      const mstEdges: GraphEdge[] = [];

      newFrames.push({
        nodes: updatedNodes,
        edges: [...edges],
        queue: [],
        stack: [],
        visited: new Set(),
        action: "start",
        description: `Kruskal's MST — edges sorted by weight`,
        frontier: [],
      });

      for (const edge of sortedEdges) {
        if (union(edge.from, edge.to)) {
          mstEdges.push(edge);
          const fromNode = updatedNodes.find(n => n.id === edge.from);
          const toNode = updatedNodes.find(n => n.id === edge.to);
          if (fromNode) fromNode.color = "#10b981";
          if (toNode) toNode.color = "#10b981";

          newFrames.push({
            nodes: updatedNodes.map(n => ({ ...n })),
            edges: [...edges],
            queue: [],
            stack: [],
            visited: new Set(),
            action: "add_edge",
            description: `Add edge ${edge.from}—${edge.to} (weight ${edge.weight}) — no cycle`,
            current: edge.to,
            frontier: [],
          });
        } else {
          newFrames.push({
            nodes: updatedNodes.map(n => ({ ...n })),
            edges: [...edges],
            queue: [],
            stack: [],
            visited: new Set(),
            action: "skip",
            description: `Skip edge ${edge.from}—${edge.to} (weight ${edge.weight}) — would create cycle`,
            current: edge.to,
            frontier: [],
          });
        }
      }

      const totalWeight = mstEdges.reduce((sum, e) => sum + e.weight, 0);
      newFrames.push({
        nodes: updatedNodes.map(n => ({ ...n })),
        edges: [...edges],
        queue: [],
        stack: [],
        visited: new Set(),
        action: "complete",
        description: `MST complete (Kruskal's). Total weight: ${totalWeight}`,
        frontier: [],
      });
    }

    setFrames(newFrames);
    setStepIndex(0);
    setCompleted(false);
    setCurrentNodeId(nodes[0]?.id || null);
  }, [nodes, edges, getNeighbors, getEdge, parameters]);

  const stepForward = useCallback(() => {
    if (stepIndex >= frames.length - 1) return;
    const nextFrame = frames[stepIndex + 1];
    setStepIndex(i => i + 1);
    setCurrentNodeId(nextFrame.current || null);
    if (nextFrame.nodes.length > 0) {
      setNodes(nextFrame.nodes);
      setEdges(nextFrame.edges);
    }
    onAction?.("step_forward", { step: stepIndex + 1, action: nextFrame.action });
  }, [stepIndex, frames, onAction]);

  const stepBackward = useCallback(() => {
    if (stepIndex <= 0) return;
    const prevFrame = frames[stepIndex - 1];
    setStepIndex(i => i - 1);
    setCurrentNodeId(prevFrame.current || null);
    if (prevFrame.nodes.length > 0) {
      setNodes(prevFrame.nodes);
      setEdges(prevFrame.edges);
    }
    onAction?.("step_backward", { step: stepIndex - 1, action: prevFrame.action });
  }, [stepIndex, frames, onAction]);

  const reset = useCallback(() => {
    setNodes(initialNodes.map(n => ({ ...n })));
    setEdges(initialEdges.map(e => ({ ...e })));
    setStepIndex(0);
    setFrames([]);
    setCompleted(false);
    setError(null);
    setCurrentNodeId(null);
    onAction?.("reset", {});
  }, [initialNodes, initialEdges, onAction]);

  const runOperation = useCallback((algo: string) => {
    setError(null);
    buildFrames(algo);
  }, [buildFrames]);

  const visitedCount = nodes.filter(n => n.visited).length;

  return (
    <Card tone="coding" interactive className={["max-w-4xl mx-auto", className].filter(Boolean).join(" ")}>
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="font-bold text-text-primary text-sm">Graph Laboratory</h3>
            <p className="text-xs text-text-muted">
              BFS, DFS, Dijkstra, Topological Sort, MST (Prim/Kruskal)
            </p>
          </div>
          <select
            className="text-xs font-mono text-text-muted bg-white px-2 py-1 rounded border border-border"
            value={algorithm}
            onChange={(e) => {
              onAction?.("change_algorithm", { algorithm: e.target.value });
              runOperation(e.target.value);
            }}
            disabled={sessionError !== null}
          >
            <option value="bfs">BFS (Breadth-First Search)</option>
            <option value="dfs">DFS (Depth-First Search)</option>
            <option value="dijkstra">Dijkstra (Shortest Path)</option>
            <option value="topological">Topological Sort</option>
            <option value="mst_prim">MST - Prim's</option>
            <option value="mst_kruskal">MST - Kruskal's</option>
          </select>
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
            {/* Graph Visualization */}
            <div>
              <h4 className="font-bold text-text-primary text-sm mb-2">Graph</h4>
              <div className="relative w-full h-80 bg-white rounded-lg border border-border overflow-hidden">
                {/* Edges */}
                <svg className="absolute inset-0" style={{ pointerEvents: "none" }}>
                  {edges.map((edge, idx) => {
                    const fromNode = nodes.find(n => n.id === edge.from);
                    const toNode = nodes.find(n => n.id === edge.to);
                    if (!fromNode || !toNode) return null;
                    const isMST = frames[stepIndex]?.action === "add_edge" && 
                      frames[stepIndex]?.current === (edge.from === frames[stepIndex]?.current ? edge.to : edge.from);
                    const isCurrent = frames[stepIndex]?.action === "relax" && 
                      ((frames[stepIndex]?.current === edge.from && frames[stepIndex]?.frontier?.includes(edge.to)) ||
                       (frames[stepIndex]?.current === edge.to && frames[stepIndex]?.frontier?.includes(edge.from)));
                    return (
                      <g key={idx}>
                        <line
                          x1={fromNode.x}
                          y1={fromNode.y}
                          x2={toNode.x}
                          y2={toNode.y}
                          stroke={isMST ? "#10b981" : isCurrent ? "#f59e0b" : "#9ca3af"}
                          strokeWidth={isMST || isCurrent ? 3 : 1.5}
                          strokeDasharray={edge.directed ? "5,5" : "none"}
                          markerEnd={edge.directed ? "url(#arrowhead)" : undefined}
                        />
                        <text
                          x={(fromNode.x + toNode.x) / 2}
                          y={(fromNode.y + toNode.y) / 2}
                          fontSize="10"
                          fill="#6b7280"
                          textAnchor="middle"
                          dominantBaseline="middle"
                        >
                          {edge.weight}
                        </text>
                      </g>
                    );
                  })}
                  <defs>
                    <marker id="arrowhead" markerWidth="10" markerHeight="7" refX="9" refY="3.5" orient="auto">
                      <polygon points="0 0, 10 3.5, 0 7" fill="#9ca3af" />
                    </marker>
                  </defs>
                </svg>

                {/* Nodes */}
                {nodes.map(node => (
                  <div
                    key={node.id}
                    className="absolute w-16 h-16 rounded-full flex items-center justify-center font-bold text-white text-sm select-none transition-all duration-300"
                    style={{
                      left: node.x - 32,
                      top: node.y - 32,
                      backgroundColor: node.visited ? "#10b981" : node.color,
                      border: currentNodeId === node.id ? "3px solid #f59e0b" : "2px solid transparent",
                      boxShadow: node.visited ? "0 0 12px rgba(16, 185, 129, 0.5)" : "none",
                      zIndex: currentNodeId === node.id ? 10 : 1,
                    }}
                  >
                    {node.value}
                    {node.distance !== null && (
                      <div className="absolute -top-5 left-1/2 -translate-x-1/2 text-[9px] font-mono bg-amber-500 text-white px-1 rounded">
                        d={node.distance}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>

            {frames.length > 0 && (
              <div className="p-3 rounded-lg bg-blue-50 border border-blue-200">
                <div className="flex items-center justify-between">
                  <span className="font-bold text-text-primary text-sm">Step {stepIndex + 1} / {frames.length}</span>
                  <span className="text-xs font-mono text-blue-600">{frames[stepIndex]?.action}</span>
                </div>
                <p className="text-sm text-text-secondary mt-1">{frames[stepIndex]?.description}</p>
                {frames[stepIndex]?.frontier && frames[stepIndex].frontier!.length > 0 && (
                  <p className="text-xs text-text-muted mt-1">Frontier: {frames[stepIndex].frontier!.join(", ")}</p>
                )}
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
            <OperationCounter label="Nodes" value={nodes.length} tone="neutral" />
            <OperationCounter label="Edges" value={edges.length} tone="success" />
            <OperationCounter label="Visited" value={visitedCount} tone="warn" />
            <OperationCounter label="Steps" value={frames.length} tone="neutral" />
            <div className="rounded-lg border border-border bg-surface p-3 text-[11px]">
              <div className="font-bold text-text-primary mb-2">Algorithm Controls</div>
              <div className="space-y-1">
                <Button variant="outline" size="xs" className="w-full justify-start" onClick={() => runOperation("bfs")} disabled={sessionError !== null}>BFS</Button>
                <Button variant="outline" size="xs" className="w-full justify-start" onClick={() => runOperation("dfs")} disabled={sessionError !== null}>DFS</Button>
                <Button variant="outline" size="xs" className="w-full justify-start" onClick={() => runOperation("dijkstra")} disabled={sessionError !== null}>Dijkstra</Button>
                <Button variant="outline" size="xs" className="w-full justify-start" onClick={() => runOperation("topological")} disabled={sessionError !== null}>Topological Sort</Button>
                <Button variant="outline" size="xs" className="w-full justify-start" onClick={() => runOperation("mst_prim")} disabled={sessionError !== null}>MST Prim</Button>
                <Button variant="outline" size="xs" className="w-full justify-start" onClick={() => runOperation("mst_kruskal")} disabled={sessionError !== null}>MST Kruskal</Button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </Card>
  );
};

export default GraphLab;