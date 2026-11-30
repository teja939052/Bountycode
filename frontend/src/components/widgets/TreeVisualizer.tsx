import { useState, useCallback } from "react";
import { CheckCircle, Play, RefreshCw } from "lucide-react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";

/**
 * TreeVisualizer — Tree traversal laboratory.
 *
 * Students traverse a binary tree using BFS, DFS, or in-order traversal
 * and observe node visitation order.
 */

interface TreeNode {
  id: string;
  value: number;
  left?: string;
  right?: string;
}

interface TreeVisualizerProps {
  skillId?: string;
  onComplete?: (correct: boolean) => void;
}

const DEFAULT_TREE: TreeNode[] = [
  { id: "n1", value: 8, left: "n2", right: "n3" },
  { id: "n2", value: 3, left: "n4", right: "n5" },
  { id: "n3", value: 10, left: null, right: "n6" },
  { id: "n4", value: 1, left: null, right: null },
  { id: "n5", value: 6, left: null, right: null },
  { id: "n6", value: 14, left: null, right: null },
];

export default function TreeVisualizer({
  skillId = "dsa.trees",
  onComplete,
}: TreeVisualizerProps) {
  const [traversal, setTraversal] = useState<string[]>([]);
  const [completed, setCompleted] = useState(false);

  const handleTraverse = (mode: "bfs" | "dfs" | "inorder") => {
      const order: string[] = [];
      const visited: Set<string> = new Set();

      if (mode === "bfs") {
        const queue: string[] = ["n1"];
        while (queue.length > 0) {
          const id = queue.shift()!;
          if (visited.has(id)) continue;
          visited.add(id);
          order.push(id);
          const node = DEFAULT_TREE.find((n) => n.id === id);
          if (node?.left) queue.push(node.left);
          if (node?.right) queue.push(node.right);
        }
      } else if (mode === "dfs") {
        const stack: string[] = ["n1"];
        while (stack.length > 0) {
          const id = stack.pop()!;
          if (visited.has(id)) continue;
          visited.add(id);
          order.push(id);
          const node = DEFAULT_TREE.find((n) => n.id === id);
          if (node?.right) stack.push(node.right);
          if (node?.left) stack.push(node.left);
        }
      } else {
        const visit = (id: string | null) => {
          if (!id || visited.has(id)) return;
          const node = DEFAULT_TREE.find((n) => n.id === id);
          if (!node) return;
          visit(node.left);
          visited.add(id);
          order.push(id);
          visit(node.right);
        };
        visit("n1");
      }

      setTraversal(order);

      if (order.length === DEFAULT_TREE.length) {
        setCompleted(true);
        onComplete?.(true);
      }
    };

  return (
    <Card tone="dsa" interactive={false} className="max-w-2xl mx-auto">
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="font-bold text-text-primary text-sm">Tree Laboratory</h3>
            <p className="text-xs text-text-muted">
              Traverse trees, observe node visits, discover traversal patterns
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
        {/* Tree as indented list */}
        <div className="mb-6">
          <p className="text-xs font-bold text-text-muted mb-2 uppercase tracking-wider">
            Tree Structure
          </p>
          <div className="space-y-2">
            {DEFAULT_TREE.map((node) => {
              const isVisited = traversal.includes(node.id);
              const isCurrent =
                traversal.length > 0 && traversal[traversal.length - 1] === node.id;
              return (
                <div
                  key={node.id}
                  className={`flex items-center gap-2 px-4 py-2 rounded-lg border transition-colors ${
                    isCurrent
                      ? "bg-amber-500/20 border-amber-400"
                      : isVisited
                      ? "bg-emerald-500/20 border-emerald-400"
                      : "bg-surface border-border"
                  }`}
                >
                  <span className="w-8 text-center font-mono text-xs">{node.id}</span>
                  <span className="font-mono text-sm">{node.value}</span>
                  <span className="text-xs text-text-muted ml-auto">
                    L:{node.left ?? "-"} R:{node.right ?? "-"}
                  </span>
                  {isVisited && <CheckCircle size={12} className="text-emerald-600" />}
                </div>
              );
            })}
          </div>
        </div>

        {/* Controls */}
        <div className="mb-6">
          <p className="text-xs font-bold text-text-muted mb-3 uppercase tracking-wider">
            Traversal Method
          </p>
          <div className="grid grid-cols-3 gap-3">
            <Button variant="outline" size="sm" onClick={() => handleTraverse("bfs")}>
              BFS
            </Button>
            <Button variant="primary" size="sm" onClick={() => handleTraverse("dfs")}>
              DFS
            </Button>
            <Button variant="outline" size="sm" onClick={() => handleTraverse("inorder")}>
              In-Order
            </Button>
          </div>
        </div>

        {/* Traversal result */}
        {traversal.length > 0 && (
          <div className="mb-6">
            <p className="text-xs font-bold text-text-muted mb-2 uppercase tracking-wider">
              Visit Order
            </p>
            <div className="flex flex-wrap gap-2">
              {traversal.map((id) => {
                const node = DEFAULT_TREE.find((n) => n.id === id);
                return (
                  <span
                    key={id}
                    className="px-2 py-1 rounded-md text-xs font-mono bg-primary/10 text-primary border border-primary/20"
                  >
                    {node?.value}
                  </span>
                );
              })}
            </div>
          </div>
        )}

        <div className="flex justify-end mt-4">
          <Button variant="ghost" size="sm" onClick={() => {
            setTraversal([]);
            setCompleted(false);
          }}>
            <RefreshCw size={14} /> Reset
          </Button>
        </div>
      </div>
    </Card>
  );
}
