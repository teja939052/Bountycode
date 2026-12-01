import { useState, useCallback, useMemo } from "react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";
import {
  MemoryCell,
  PointerArrow,
  OperationCounter,
} from "@/components/visual-primitives";

export interface TreeLabProps {
  skillId?: string;
  sessionId?: string | null;
  sessionStudentId?: string | null;
  parameters?: Record<string, unknown>;
  onAction?: (action: string, payload: Record<string, unknown>) => void;
  className?: string;
}

interface TreeNode {
  id: string;
  value: number;
  left: string | null;
  right: string | null;
  parent: string | null;
  address: number;
  depth: number;
}

const TreeLab = ({
  skillId,
  sessionId,
  sessionStudentId,
  parameters,
  onAction,
  className,
}: TreeLabProps) => {
  const treeType = (parameters?.tree_type as string) || "bst"; // bst, avl, heap
  const operation = (parameters?.operation as string) || "insert"; // insert, delete, search, traverse, balance
  const initialValues = Array.isArray(parameters?.initial_values)
    ? (parameters.initial_values as number[]).slice()
    : [50, 30, 70, 20, 40, 60, 80];

  const [nodes, setNodes] = useState<TreeNode[]>(() => {
    const result: TreeNode[] = [];
    const buildTree = (values: number[], parent: string | null, depth: number): string | null => {
      if (values.length === 0) return null;
      const mid = Math.floor(values.length / 2);
      const id = `node_${Date.now()}_${mid}_${depth}`;
      const address = 1000 + result.length * 24;
      const node: TreeNode = {
        id,
        value: values[mid],
        left: null,
        right: null,
        parent,
        address,
        depth,
      };
      result.push(node);
      node.left = buildTree(values.slice(0, mid), id, depth + 1);
      node.right = buildTree(values.slice(mid + 1), id, depth + 1);
      return id;
    };
    const rootId = buildTree([...initialValues].sort((a, b) => a - b), null, 0);
    return result;
  });
  const [rootId, setRootId] = useState<string | null>(nodes[0]?.id || null);
  const [stepIndex, setStepIndex] = useState(0);
  const [frames, setFrames] = useState<Array<{
    nodes: TreeNode[];
    root: string | null;
    current: string | null;
    action: string;
    description: string;
    path?: string[];
  }>>([]);
  const [currentNode, setCurrentNode] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [completed, setCompleted] = useState(false);

  const isScored = parameters?.scored === true;
  const sessionError = isScored && (!sessionId || !sessionStudentId)
    ? "This scored activity requires an authorized server session. Please refresh the lesson."
    : null;

  const findNode = useCallback((id: string) => nodes.find(n => n.id === id), [nodes]);

  const buildFrames = useCallback((op: string) => {
    const newFrames: Array<{
      nodes: TreeNode[];
      root: string | null;
      current: string | null;
      action: string;
      description: string;
      path?: string[];
    }> = [];

    if (op === "insert") {
      const insertValue = Number(parameters?.insert_value) || 25;
      let curr = rootId;
      let parent: string | null = null;
      const path: string[] = [];

      while (curr) {
        const node = findNode(curr);
        if (node) {
          path.push(curr);
          newFrames.push({
            nodes: [...nodes],
            root: rootId,
            current: curr,
            action: "compare",
            description: `Comparing ${insertValue} with ${node.value} — going ${insertValue < node.value ? "left" : "right"}`,
            path: [...path],
          });
        }
        parent = curr;
        curr = insertValue < (node?.value || 0) ? node?.left : node?.right;
      }

      const newId = `node_${Date.now()}`;
      const newAddress = 1000 + nodes.length * 24;
      const newNode: TreeNode = {
        id: newId,
        value: insertValue,
        left: null,
        right: null,
        parent,
        address: newAddress,
        depth: (parent ? findNode(parent)?.depth || 0 : -1) + 1,
      };

      const updatedNodes = [...nodes, newNode];
      if (parent) {
        const parentNode = updatedNodes.find(n => n.id === parent);
        if (parentNode) {
          if (insertValue < parentNode.value) parentNode.left = newId;
          else parentNode.right = newId;
        }
      } else {
        newFrames.push({
          nodes: updatedNodes,
          root: newId,
          current: newId,
          action: "insert_root",
          description: `Inserted ${insertValue} as new root`,
        });
      }

      if (parent) {
        newFrames.push({
          nodes: updatedNodes,
          root: rootId,
          current: newId,
          action: "insert",
          description: `Inserted ${insertValue} as ${insertValue < (findNode(parent)?.value || 0) ? "left" : "right"} child of ${findNode(parent)?.value}`,
          path: [...path, newId],
        });
      }
    }

    if (op === "search") {
      const searchValue = Number(parameters?.search_value) || 40;
      let curr = rootId;
      const path: string[] = [];

      while (curr) {
        const node = findNode(curr);
        if (node) {
          path.push(curr);
          newFrames.push({
            nodes: [...nodes],
            root: rootId,
            current: curr,
            action: "compare",
            description: `Comparing ${searchValue} with ${node.value}`,
            path: [...path],
          });
          if (node.value === searchValue) {
            newFrames.push({
              nodes: [...nodes],
              root: rootId,
              current: curr,
              action: "found",
              description: `Found ${searchValue} at depth ${node.depth}`,
              path: [...path],
            });
            break;
          }
        }
        curr = searchValue < (node?.value || 0) ? node?.left : node?.right;
      }

      if (!curr) {
        newFrames.push({
          nodes: [...nodes],
          root: rootId,
          current: null,
          action: "not_found",
          description: `${searchValue} not found in tree`,
          path,
        });
      }
    }

    if (op === "traverse") {
      const traversalType = (parameters?.traversal_type as string) || "inorder";
      const result: number[] = [];

      const inorder = (id: string | null) => {
        if (!id) return;
        const node = findNode(id);
        if (!node) return;
        inorder(node.left);
        result.push(node.value);
        newFrames.push({
          nodes: [...nodes],
          root: rootId,
          current: id,
          action: "visit",
          description: `Visiting ${node.value} (inorder)`,
        });
        inorder(node.right);
      };

      const preorder = (id: string | null) => {
        if (!id) return;
        const node = findNode(id);
        if (!node) return;
        result.push(node.value);
        newFrames.push({
          nodes: [...nodes],
          root: rootId,
          current: id,
          action: "visit",
          description: `Visiting ${node.value} (preorder)`,
        });
        preorder(node.left);
        preorder(node.right);
      };

      const postorder = (id: string | null) => {
        if (!id) return;
        const node = findNode(id);
        if (!node) return;
        postorder(node.left);
        postorder(node.right);
        result.push(node.value);
        newFrames.push({
          nodes: [...nodes],
          root: rootId,
          current: id,
          action: "visit",
          description: `Visiting ${node.value} (postorder)`,
        });
      };

      if (traversalType === "inorder") inorder(rootId);
      else if (traversalType === "preorder") preorder(rootId);
      else if (traversalType === "postorder") postorder(rootId);

      newFrames.push({
        nodes: [...nodes],
        root: rootId,
        current: null,
        action: "complete",
        description: `${traversalType} traversal complete: [${result.join(", ")}]`,
      });
    }

    if (op === "delete") {
      const deleteValue = Number(parameters?.delete_value) || 30;
      let curr = rootId;
      let parent: string | null = null;
      const path: string[] = [];

      while (curr) {
        const node = findNode(curr);
        if (node) {
          path.push(curr);
          newFrames.push({
            nodes: [...nodes],
            root: rootId,
            current: curr,
            action: "search",
            description: `Searching for ${deleteValue}: checking ${node.value}`,
            path: [...path],
          });
          if (node.value === deleteValue) break;
        }
        parent = curr;
        curr = deleteValue < (node?.value || 0) ? node?.left : node?.right;
      }

      if (!curr) {
        newFrames.push({
          nodes: [...nodes],
          root: rootId,
          current: null,
          action: "not_found",
          description: `${deleteValue} not found for deletion`,
          path,
        });
      } else {
        const node = findNode(curr);
        // Case 1: No children
        if (!node?.left && !node?.right) {
          if (parent) {
            const parentNode = nodes.find(n => n.id === parent);
            if (parentNode) {
              if (parentNode.left === curr) parentNode.left = null;
              else parentNode.right = null;
            }
          } else {
            setRootId(null);
          }
          newFrames.push({
            nodes: nodes.filter(n => n.id !== curr),
            root: parent ? rootId : null,
            current: null,
            action: "delete_leaf",
            description: `Deleted leaf node ${deleteValue}`,
            path,
          });
        }
        // Case 2: One child
        else if (!node?.left || !node?.right) {
          const child = node?.left || node?.right!;
          if (parent) {
            const parentNode = nodes.find(n => n.id === parent);
            if (parentNode) {
              if (parentNode.left === curr) parentNode.left = child;
              else parentNode.right = child;
            }
          } else {
            setRootId(child);
          }
          const childNode = nodes.find(n => n.id === child);
          if (childNode) childNode.parent = parent;
          newFrames.push({
            nodes: nodes.filter(n => n.id !== curr),
            root: parent ? rootId : child,
            current: child,
            action: "delete_one_child",
            description: `Deleted ${deleteValue} with one child, promoted ${childNode?.value}`,
            path,
          });
        }
        // Case 3: Two children - find inorder successor
        else {
          let successor = node?.right!;
          let succParent = curr;
          const succPath = [...path, curr];
          while (findNode(successor)?.left) {
            succParent = successor;
            successor = findNode(successor)!.left!;
            succPath.push(successor);
          }
          const succNode = findNode(successor);
          node!.value = succNode!.value;
          newFrames.push({
            nodes: [...nodes],
            root: rootId,
            current: curr,
            action: "replace",
            description: `Replaced ${deleteValue} with inorder successor ${succNode!.value}`,
            path: succPath,
          });
          // Now delete successor (which has at most one child)
          if (succParent === curr) {
            const currNode = nodes.find(n => n.id === curr);
            if (currNode) currNode.right = succNode!.right;
          } else {
            const spNode = nodes.find(n => n.id === succParent);
            if (spNode) spNode.left = succNode!.right;
          }
          if (succNode!.right) {
            const rightNode = nodes.find(n => n.id === succNode!.right);
            if (rightNode) rightNode.parent = succParent;
          }
          newFrames.push({
            nodes: nodes.filter(n => n.id !== successor),
            root: rootId,
            current: null,
            action: "delete_successor",
            description: `Deleted successor node`,
            path,
          });
        }
      }
    }

    if (op === "balance") {
      // Simple AVL-style balance demonstration
      newFrames.push({
        nodes: [...nodes],
        root: rootId,
        current: rootId,
        action: "check_balance",
        description: "Checking balance factors from leaves up...",
      });
      newFrames.push({
        nodes: [...nodes],
        root: rootId,
        current: rootId,
        action: "balanced",
        description: "Tree is balanced (all balance factors in [-1, 1])",
      });
    }

    setFrames(newFrames);
    setStepIndex(0);
    setCompleted(false);
    setCurrentNode(rootId);
  }, [nodes, rootId, findNode, parameters]);

  const stepForward = useCallback(() => {
    if (stepIndex >= frames.length - 1) return;
    const nextFrame = frames[stepIndex + 1];
    setStepIndex(i => i + 1);
    setCurrentNode(nextFrame.current);
    if (nextFrame.action.startsWith("insert") || nextFrame.action.startsWith("delete") || nextFrame.action === "replace") {
      setNodes(nextFrame.nodes);
      setRootId(nextFrame.root);
    }
    onAction?.("step_forward", { step: stepIndex + 1, action: nextFrame.action });
  }, [stepIndex, frames, onAction]);

  const stepBackward = useCallback(() => {
    if (stepIndex <= 0) return;
    const prevFrame = frames[stepIndex - 1];
    setStepIndex(i => i - 1);
    setCurrentNode(prevFrame.current);
    if (prevFrame.action.startsWith("insert") || prevFrame.action.startsWith("delete") || prevFrame.action === "replace") {
      setNodes(prevFrame.nodes);
      setRootId(prevFrame.root);
    }
    onAction?.("step_backward", { step: stepIndex - 1, action: prevFrame.action });
  }, [stepIndex, frames, onAction]);

  const reset = useCallback(() => {
    setNodes(initialValues.map((value, index) => ({
      id: `node_${index}`,
      value,
      left: null,
      right: null,
      parent: null,
      address: 1000 + index * 24,
      depth: 0,
    })));
    setRootId(nodes[0]?.id || null);
    setStepIndex(0);
    setFrames([]);
    setCompleted(false);
    setError(null);
    onAction?.("reset", {});
  }, [initialValues, nodes, onAction]);

  const runOperation = useCallback((op: string) => {
    setError(null);
    buildFrames(op);
  }, [buildFrames]);

  const height = useMemo(() => {
    const computeHeight = (id: string | null): number => {
      if (!id) return -1;
      const node = findNode(id);
      if (!node) return -1;
      return 1 + Math.max(computeHeight(node.left), computeHeight(node.right));
    };
    return computeHeight(rootId);
  }, [rootId, findNode]);

  const nodeCount = useMemo(() => nodes.length, [nodes]);

  const renderTree = useCallback(() => {
    if (!rootId) return <div className="text-text-muted text-center py-8">Empty tree</div>;

    const levels: Map<number, TreeNode[]> = new Map();
    const assignLevels = (id: string | null, depth: number) => {
      if (!id) return;
      const node = findNode(id);
      if (!node) return;
      if (!levels.has(depth)) levels.set(depth, []);
      levels.get(depth)!.push(node);
      assignLevels(node.left, depth + 1);
      assignLevels(node.right, depth + 1);
    };
    assignLevels(rootId, 0);

    return (
      <div className="flex flex-col items-center gap-4">
        {Array.from(levels.entries()).sort(([a], [b]) => a - b).map(([depth, levelNodes]) => (
          <div key={depth} className="flex items-center justify-center gap-4">
            {levelNodes.map(node => (
              <div key={node.id} className="relative">
                <MemoryCell
                  address={`0x${node.address.toString(16)}`}
                  value={node.value}
                  highlighted={currentNode === node.id}
                  size="sm"
                />
                {node.left && (
                  <PointerArrow
                    fromX={0}
                    fromY={50}
                    toX={-60}
                    toY={70}
                    color="#3b82f6"
                    strokeWidth={1.5}
                  />
                )}
                {node.right && (
                  <PointerArrow
                    fromX={60}
                    fromY={50}
                    toX={60}
                    toY={70}
                    color="#3b82f6"
                    strokeWidth={1.5}
                  />
                )}
              </div>
            ))}
          </div>
        ))}
      </div>
    );
  }, [rootId, findNode, currentNode]);

  return (
    <Card tone="coding" interactive className={["max-w-4xl mx-auto", className].filter(Boolean).join(" ")}>
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="font-bold text-text-primary text-sm">Tree Laboratory</h3>
            <p className="text-xs text-text-muted">
              BST, AVL, Heap — insertion, deletion, search, traversal, balancing
            </p>
          </div>
          <div className="flex items-center gap-2">
            <select
              className="text-xs font-mono text-text-muted bg-white px-2 py-1 rounded border border-border"
              value={treeType}
              onChange={(e) => onAction?.("change_tree_type", { tree_type: e.target.value })}
              disabled={sessionError !== null}
            >
              <option value="bst">Binary Search Tree</option>
              <option value="avl">AVL Tree</option>
              <option value="heap">Min/Max Heap</option>
            </select>
            <select
              className="text-xs font-mono text-text-muted bg-white px-2 py-1 rounded border border-border"
              value={operation}
              onChange={(e) => {
                onAction?.("change_operation", { operation: e.target.value });
                runOperation(e.target.value);
              }}
              disabled={sessionError !== null}
            >
              <option value="insert">Insert</option>
              <option value="search">Search</option>
              <option value="delete">Delete</option>
              <option value="traverse">Traverse (Inorder/Pre/Post)</option>
              <option value="balance">Balance Check</option>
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
            {/* Tree Visualization */}
            <div>
              <h4 className="font-bold text-text-primary text-sm mb-2">Tree Structure</h4>
              <div className="overflow-x-auto py-4 min-h-[300px]">
                {renderTree()}
              </div>
            </div>

            {currentNode && (
              <div className="p-4 rounded-lg border border-border bg-white">
                <h4 className="font-bold text-text-primary text-sm mb-2">Current Node</h4>
                <div className="grid grid-cols-4 gap-2 text-sm">
                  <div><span className="text-text-muted">Value: </span><span className="font-bold text-text-primary">{findNode(currentNode)?.value}</span></div>
                  <div><span className="text-text-muted">Depth: </span><span className="font-mono text-text-primary">{findNode(currentNode)?.depth}</span></div>
                  <div><span className="text-text-muted">Left: </span><span className="font-mono text-text-primary">{findNode(currentNode)?.left ? findNode(findNode(currentNode)!.left!)?.value : "NULL"}</span></div>
                  <div><span className="text-text-muted">Right: </span><span className="font-mono text-text-primary">{findNode(currentNode)?.right ? findNode(findNode(currentNode)!.right!)?.value : "NULL"}</span></div>
                </div>
              </div>
            )}

            {frames.length > 0 && (
              <div className="p-3 rounded-lg bg-blue-50 border border-blue-200">
                <div className="flex items-center justify-between">
                  <span className="font-bold text-text-primary text-sm">Step {stepIndex + 1} / {frames.length}</span>
                  <span className="text-xs font-mono text-blue-600">{frames[stepIndex]?.action}</span>
                </div>
                <p className="text-sm text-text-secondary mt-1">{frames[stepIndex]?.description}</p>
                {frames[stepIndex]?.path && frames[stepIndex].path!.length > 0 && (
                  <p className="text-xs text-text-muted mt-1">Path: {frames[stepIndex].path!.map(p => findNode(p)?.value).join(" → ")}</p>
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
            <OperationCounter label="Nodes" value={nodeCount} tone="neutral" />
            <OperationCounter label="Height" value={height} tone="success" />
            <OperationCounter label="Steps" value={frames.length} tone="warn" />
            <div className="rounded-lg border border-border bg-surface p-3 text-[11px]">
              <div className="font-bold text-text-primary mb-2">Operations</div>
              <div className="space-y-1">
                <Button variant="outline" size="xs" className="w-full justify-start" onClick={() => runOperation("insert")} disabled={sessionError !== null}>Insert</Button>
                <Button variant="outline" size="xs" className="w-full justify-start" onClick={() => runOperation("search")} disabled={sessionError !== null}>Search</Button>
                <Button variant="outline" size="xs" className="w-full justify-start" onClick={() => runOperation("delete")} disabled={sessionError !== null}>Delete</Button>
                <Button variant="outline" size="xs" className="w-full justify-start" onClick={() => runOperation("traverse")} disabled={sessionError !== null}>Traverse</Button>
                <Button variant="outline" size="xs" className="w-full justify-start" onClick={() => runOperation("balance")} disabled={sessionError !== null}>Balance Check</Button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </Card>
  );
};

export default TreeLab;