import { useState, useCallback, useMemo, useRef } from "react";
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
  balanceFactor?: number;
  height?: number;
}

const TreeLab = ({
  skillId,
  sessionId,
  sessionStudentId,
  parameters,
  onAction,
  className,
}: TreeLabProps) => {
  const treeType = (parameters?.tree_type as string) || "bst"; // bst, heap
  const operation = (parameters?.operation as string) || "insert"; // insert, delete, search, traverse, balance
  const initialValues = Array.isArray(parameters?.initial_values)
    ? (parameters.initial_values as number[]).slice()
    : [50, 30, 70, 20, 40, 60, 80];

  const nodeIdCounter = useRef(0);
  const generateId = useCallback((prefix = "node") => {
    nodeIdCounter.current += 1;
    return `${prefix}_${nodeIdCounter.current}`;
  }, []);

  const deepCloneNodes = useCallback((nodes: TreeNode[]): TreeNode[] => {
    return nodes.map(n => ({ ...n }));
  }, []);

  const buildInitialTree = useCallback((values: number[]): { nodes: TreeNode[]; rootId: string | null } => {
    nodeIdCounter.current = 0;
    const result: TreeNode[] = [];
    const buildTree = (vals: number[], parent: string | null, depth: number): string | null => {
      if (vals.length === 0) return null;
      const mid = Math.floor(vals.length / 2);
      const id = generateId();
      const address = 1000 + result.length * 24;
      const node: TreeNode = {
        id,
        value: vals[mid],
        left: null,
        right: null,
        parent,
        address,
        depth,
      };
      result.push(node);
      node.left = buildTree(vals.slice(0, mid), id, depth + 1);
      node.right = buildTree(vals.slice(mid + 1), id, depth + 1);
      return id;
    };
    const rootId = buildTree([...values].sort((a, b) => a - b), null, 0);
    return { nodes: result, rootId };
  }, [generateId]);

  const initialTree = useMemo(() => buildInitialTree(initialValues), [buildInitialTree, initialValues.join(",")]);

  const [nodes, setNodes] = useState<TreeNode[]>(initialTree.nodes);
  const [rootId, setRootId] = useState<string | null>(initialTree.rootId);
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

  const findNode = useCallback((id: string, nodeList: TreeNode[]) => nodeList.find(n => n.id === id), []);

  const computeHeight = useCallback((id: string | null, nodeList: TreeNode[]): number => {
    if (!id) return -1;
    const node = findNode(id, nodeList);
    if (!node) return -1;
    return 1 + Math.max(
      computeHeight(node.left, nodeList),
      computeHeight(node.right, nodeList)
    );
  }, [findNode]);

  const computeBalanceFactor = useCallback((id: string | null, nodeList: TreeNode[]): number => {
    if (!id) return 0;
    const node = findNode(id, nodeList);
    if (!node) return 0;
    return computeHeight(node.left, nodeList) - computeHeight(node.right, nodeList);
  }, [computeHeight, findNode]);

  const updateNodeMetrics = useCallback((nodeList: TreeNode[]): TreeNode[] => {
    return nodeList.map(node => ({
      ...node,
      height: computeHeight(node.id, nodeList),
      balanceFactor: computeBalanceFactor(node.id, nodeList),
    }));
  }, [computeHeight, computeBalanceFactor]);

  const buildFrames = useCallback((op: string) => {
    const newFrames: Array<{
      nodes: TreeNode[];
      root: string | null;
      current: string | null;
      action: string;
      description: string;
      path?: string[];
    }> = [];

    const baseNodes = updateNodeMetrics(deepCloneNodes(nodes));

    if (op === "insert") {
      const insertValue = Number(parameters?.insert_value) || 25;
      let curr = rootId;
      let parent: string | null = null;
      const path: string[] = [];

      // Search for insertion point
      while (curr) {
        const node = findNode(curr, baseNodes);
        if (node) {
          path.push(curr);
          newFrames.push({
            nodes: deepCloneNodes(baseNodes),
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

      // Handle duplicate: don't insert if value already exists
      if (curr) {
        newFrames.push({
          nodes: deepCloneNodes(baseNodes),
          root: rootId,
          current: null,
          action: "duplicate",
          description: `Value ${insertValue} already exists in tree — duplicates not inserted`,
          path,
        });
      } else {
        const newId = generateId();
        const newAddress = 1000 + baseNodes.length * 24;
        const newDepth = (parent ? findNode(parent, baseNodes)?.depth || 0 : -1) + 1;
        const newNode: TreeNode = {
          id: newId,
          value: insertValue,
          left: null,
          right: null,
          parent,
          address: newAddress,
          depth: newDepth,
        };

        const updatedNodes = [...baseNodes, newNode];
        const updatedNodesWithMetrics = updateNodeMetrics(updatedNodes);

        if (parent) {
          const parentNode = updatedNodesWithMetrics.find(n => n.id === parent);
          if (parentNode) {
            if (insertValue < parentNode.value) parentNode.left = newId;
            else parentNode.right = newId;
          }
          newFrames.push({
            nodes: updatedNodesWithMetrics,
            root: rootId,
            current: newId,
            action: "insert",
            description: `Inserted ${insertValue} as ${insertValue < (findNode(parent, updatedNodesWithMetrics)?.value || 0) ? "left" : "right"} child of ${findNode(parent, updatedNodesWithMetrics)?.value}`,
            path: [...path, newId],
          });
        } else {
          newFrames.push({
            nodes: updatedNodesWithMetrics,
            root: newId,
            current: newId,
            action: "insert_root",
            description: `Inserted ${insertValue} as new root`,
            path: [newId],
          });
        }
      }
    }

    if (op === "search") {
      const searchValue = Number(parameters?.search_value) || 40;
      let curr = rootId;
      const path: string[] = [];

      while (curr) {
        const node = findNode(curr, baseNodes);
        if (node) {
          path.push(curr);
          newFrames.push({
            nodes: deepCloneNodes(baseNodes),
            root: rootId,
            current: curr,
            action: "compare",
            description: `Comparing ${searchValue} with ${node.value}`,
            path: [...path],
          });
          if (node.value === searchValue) {
            newFrames.push({
              nodes: deepCloneNodes(baseNodes),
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
          nodes: deepCloneNodes(baseNodes),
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

      const traverseInorder = (id: string | null, nodeList: TreeNode[]) => {
        if (!id) return;
        const node = findNode(id, nodeList);
        if (!node) return;
        traverseInorder(node.left, nodeList);
        result.push(node.value);
        newFrames.push({
          nodes: deepCloneNodes(nodeList),
          root: rootId,
          current: id,
          action: "visit",
          description: `Visiting ${node.value} (inorder)`,
        });
        traverseInorder(node.right, nodeList);
      };

      const traversePreorder = (id: string | null, nodeList: TreeNode[]) => {
        if (!id) return;
        const node = findNode(id, nodeList);
        if (!node) return;
        result.push(node.value);
        newFrames.push({
          nodes: deepCloneNodes(nodeList),
          root: rootId,
          current: id,
          action: "visit",
          description: `Visiting ${node.value} (preorder)`,
        });
        traversePreorder(node.left, nodeList);
        traversePreorder(node.right, nodeList);
      };

      const traversePostorder = (id: string | null, nodeList: TreeNode[]) => {
        if (!id) return;
        const node = findNode(id, nodeList);
        if (!node) return;
        traversePostorder(node.left, nodeList);
        traversePostorder(node.right, nodeList);
        result.push(node.value);
        newFrames.push({
          nodes: deepCloneNodes(nodeList),
          root: rootId,
          current: id,
          action: "visit",
          description: `Visiting ${node.value} (postorder)`,
        });
      };

      if (traversalType === "inorder") traverseInorder(rootId, baseNodes);
      else if (traversalType === "preorder") traversePreorder(rootId, baseNodes);
      else if (traversalType === "postorder") traversePostorder(rootId, baseNodes);

      newFrames.push({
        nodes: deepCloneNodes(baseNodes),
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
        const node = findNode(curr, baseNodes);
        if (node) {
          path.push(curr);
          newFrames.push({
            nodes: deepCloneNodes(baseNodes),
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
          nodes: deepCloneNodes(baseNodes),
          root: rootId,
          current: null,
          action: "not_found",
          description: `${deleteValue} not found for deletion`,
          path,
        });
      } else {
        const node = findNode(curr, baseNodes);
        // Case 1: No children (leaf)
        if (!node?.left && !node?.right) {
          const updatedNodes = baseNodes.filter(n => n.id !== curr).map(n => ({ ...n }));
          if (parent) {
            const parentNode = updatedNodes.find(n => n.id === parent);
            if (parentNode) {
              if (parentNode.left === curr) parentNode.left = null;
              else parentNode.right = null;
            }
            newFrames.push({
              nodes: updateNodeMetrics(updatedNodes),
              root: rootId,
              current: null,
              action: "delete_leaf",
              description: `Deleted leaf node ${deleteValue}`,
              path,
            });
          } else {
            newFrames.push({
              nodes: updateNodeMetrics(updatedNodes),
              root: null,
              current: null,
              action: "delete_leaf",
              description: `Deleted root leaf node ${deleteValue} — tree is now empty`,
              path,
            });
          }
        }
        // Case 2: One child
        else if (!node?.left || !node?.right) {
          const child = node?.left || node?.right!;
          const updatedNodes = baseNodes.filter(n => n.id !== curr).map(n => ({ ...n }));
          const childNode = updatedNodes.find(n => n.id === child);
          if (childNode) childNode.parent = parent;

          if (parent) {
            const parentNode = updatedNodes.find(n => n.id === parent);
            if (parentNode) {
              if (parentNode.left === curr) parentNode.left = child;
              else parentNode.right = child;
            }
            newFrames.push({
              nodes: updateNodeMetrics(updatedNodes),
              root: rootId,
              current: child,
              action: "delete_one_child",
              description: `Deleted ${deleteValue} with one child, promoted ${childNode?.value}`,
              path,
            });
          } else {
            newFrames.push({
              nodes: updateNodeMetrics(updatedNodes),
              root: child,
              current: child,
              action: "delete_one_child",
              description: `Deleted root ${deleteValue} with one child, new root is ${childNode?.value}`,
              path,
            });
          }
        }
        // Case 3: Two children - find inorder successor
        else {
          const updatedNodes = baseNodes.map(n => ({ ...n }));
          let successor = node?.right!;
          let succParent = curr;
          const succPath = [...path, curr];

          while (findNode(successor, updatedNodes)?.left) {
            succParent = successor;
            successor = findNode(successor, updatedNodes)!.left!;
            succPath.push(successor);
          }

          const succNode = findNode(successor, updatedNodes);
          const targetNode = updatedNodes.find(n => n.id === curr);
          if (targetNode && succNode) {
            targetNode.value = succNode.value;
            newFrames.push({
              nodes: updateNodeMetrics(updatedNodes),
              root: rootId,
              current: curr,
              action: "replace",
              description: `Replaced ${deleteValue} with inorder successor ${succNode.value}`,
              path: succPath,
            });
          }

          // Now delete successor (which has at most one child: right child)
          if (succParent === curr) {
            const currNode = updatedNodes.find(n => n.id === curr);
            if (currNode && succNode) currNode.right = succNode.right;
          } else {
            const spNode = updatedNodes.find(n => n.id === succParent);
            if (spNode && succNode) spNode.left = succNode.right;
          }
          if (succNode?.right) {
            const rightNode = updatedNodes.find(n => n.id === succNode.right);
            if (rightNode) rightNode.parent = succParent;
          }

          const finalNodes = updatedNodes.filter(n => n.id !== successor);
          newFrames.push({
            nodes: updateNodeMetrics(finalNodes),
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
      // Show balance factors for all nodes
      const nodesWithMetrics = updateNodeMetrics(deepCloneNodes(baseNodes));
      let isBalanced = true;
      nodesWithMetrics.forEach(n => {
        const bf = Math.abs(n.balanceFactor || 0);
        if (bf > 1) isBalanced = false;
      });

      newFrames.push({
        nodes: nodesWithMetrics,
        root: rootId,
        current: rootId,
        action: "check_balance",
        description: `Checking balance factors: ${nodesWithMetrics.map(n => `${n.value}(bf=${n.balanceFactor})`).join(", ")}`,
      });

      newFrames.push({
        nodes: nodesWithMetrics,
        root: rootId,
        current: rootId,
        action: isBalanced ? "balanced" : "unbalanced",
        description: isBalanced
          ? "Tree is balanced (all balance factors in [-1, 1])"
          : "Tree is unbalanced — some balance factors outside [-1, 1]",
      });
    }

    setFrames(newFrames);
    setStepIndex(0);
    setCompleted(false);
    setCurrentNode(rootId);
  }, [nodes, rootId, findNode, parameters, deepCloneNodes, updateNodeMetrics, generateId]);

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
    const initial = buildInitialTree(initialValues);
    setNodes(initial.nodes);
    setRootId(initial.rootId);
    setStepIndex(0);
    setFrames([]);
    setCompleted(false);
    setError(null);
    setCurrentNode(initial.rootId);
    nodeIdCounter.current = 0;
    onAction?.("reset", {});
  }, [initialValues, buildInitialTree, onAction]);

  const runOperation = useCallback((op: string) => {
    setError(null);
    buildFrames(op);
  }, [buildFrames]);

  const height = useMemo(() => computeHeight(rootId, nodes), [rootId, nodes, computeHeight]);
  const nodeCount = useMemo(() => nodes.length, [nodes]);

  const renderTree = useCallback(() => {
    if (!rootId) return <div className="text-text-muted text-center py-8">Empty tree</div>;

    const levels: Map<number, TreeNode[]> = new Map();
    const assignLevels = (id: string | null, depth: number) => {
      if (!id) return;
      const node = findNode(id, nodes);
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
  }, [rootId, findNode, currentNode, nodes]);

  return (
    <Card tone="coding" interactive className={["max-w-4xl mx-auto", className].filter(Boolean).join(" ")}>
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="font-bold text-text-primary text-sm">Tree Laboratory</h3>
            <p className="text-xs text-text-muted">
              BST, Heap — insertion, deletion, search, traversal, balance factors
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
                  <div><span className="text-text-muted">Value: </span><span className="font-bold text-text-primary">{findNode(currentNode, nodes)?.value}</span></div>
                  <div><span className="text-text-muted">Depth: </span><span className="font-mono text-text-primary">{findNode(currentNode, nodes)?.depth}</span></div>
                  <div><span className="text-text-muted">BF: </span><span className="font-mono text-text-primary">{findNode(currentNode, nodes)?.balanceFactor ?? "—"}</span></div>
                  <div><span className="text-text-muted">Height: </span><span className="font-mono text-text-primary">{findNode(currentNode, nodes)?.height ?? "—"}</span></div>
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
                  <p className="text-xs text-text-muted mt-1">Path: {frames[stepIndex].path!.map(p => findNode(p, nodes)?.value).join(" → ")}</p>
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
                <Button variant="outline" size="sm" className="w-full justify-start" onClick={() => runOperation("insert")} disabled={sessionError !== null}>Insert</Button>
                <Button variant="outline" size="sm" className="w-full justify-start" onClick={() => runOperation("search")} disabled={sessionError !== null}>Search</Button>
                <Button variant="outline" size="sm" className="w-full justify-start" onClick={() => runOperation("delete")} disabled={sessionError !== null}>Delete</Button>
                <Button variant="outline" size="sm" className="w-full justify-start" onClick={() => runOperation("traverse")} disabled={sessionError !== null}>Traverse</Button>
                <Button variant="outline" size="sm" className="w-full justify-start" onClick={() => runOperation("balance")} disabled={sessionError !== null}>Balance Check</Button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </Card>
  );
};

export default TreeLab;