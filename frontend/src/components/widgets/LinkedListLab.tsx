import { useState, useCallback, useMemo } from "react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";
import {
  MemoryCell,
  PointerArrow,
  OperationCounter,
} from "@/components/visual-primitives";

export interface LinkedListLabProps {
  skillId?: string;
  sessionId?: string | null;
  sessionStudentId?: string | null;
  parameters?: Record<string, unknown>;
  onAction?: (action: string, payload: Record<string, unknown>) => void;
  className?: string;
}

interface Node {
  id: string;
  value: number;
  next: string | null;
  address: number;
}

const BASE_ADDRESS = 1000;
const NODE_SIZE = 16;

const LinkedListLab = ({
  skillId,
  sessionId,
  sessionStudentId,
  parameters,
  onAction,
  className,
}: LinkedListLabProps) => {
  const operation = (parameters?.operation as string) || "traverse"; // traverse, insert, delete, reverse, search, cycle_detect
  const initialValues = Array.isArray(parameters?.initial_values)
    ? (parameters.initial_values as number[]).slice()
    : [10, 20, 30, 40, 50];

  const [nodes, setNodes] = useState<Node[]>(() => {
    return initialValues.map((value, index) => ({
      id: `node_${index}`,
      value,
      next: index < initialValues.length - 1 ? `node_${index + 1}` : null,
      address: BASE_ADDRESS + index * NODE_SIZE,
    }));
  });
  const [head, setHead] = useState<string | null>(nodes[0]?.id || null);
  const [stepIndex, setStepIndex] = useState(0);
  const [currentNode, setCurrentNode] = useState<string | null>(head);
  const [frames, setFrames] = useState<Array<{
    nodes: Node[];
    head: string | null;
    current: string | null;
    action: string;
    description: string;
  }>>([]);
  const [error, setError] = useState<string | null>(null);
  const [completed, setCompleted] = useState(false);

  const isScored = parameters?.scored === true;
  const sessionError = isScored && (!sessionId || !sessionStudentId)
    ? "This scored activity requires an authorized server session. Please refresh the lesson."
    : null;

  const findNode = useCallback((id: string) => nodes.find(n => n.id === id), [nodes]);

  const buildFrames = useCallback((op: string) => {
    const newFrames: Array<{
      nodes: Node[];
      head: string | null;
      current: string | null;
      action: string;
      description: string;
    }> = [];

    if (op === "traverse") {
      let curr = head;
      while (curr) {
        const node = findNode(curr);
        if (node) {
          newFrames.push({
            nodes: [...nodes],
            head,
            current: curr,
            action: "visit",
            description: `Visiting node with value ${node.value} at address ${node.address}`,
          });
        }
        curr = node?.next || null;
      }
      newFrames.push({
        nodes: [...nodes],
        head,
        current: null,
        action: "complete",
        description: "Traversal complete — reached end of list (NULL)",
      });
    }

    if (op === "search") {
      const target = Number(parameters?.search_target) || 30;
      let curr = head;
      while (curr) {
        const node = findNode(curr);
        if (node) {
          newFrames.push({
            nodes: [...nodes],
            head,
            current: curr,
            action: "compare",
            description: `Comparing ${node.value} with target ${target}`,
          });
          if (node.value === target) {
            newFrames.push({
              nodes: [...nodes],
              head,
              current: curr,
              action: "found",
              description: `Found target ${target} at address ${node.address}`,
            });
            break;
          }
        }
        curr = node?.next || null;
      }
      if (!curr || !findNode(curr)?.value === target) {
        newFrames.push({
          nodes: [...nodes],
          head,
          current: null,
          action: "not_found",
          description: `Target ${target} not found in list`,
        });
      }
    }

    if (op === "insert") {
      const insertAfter = Number(parameters?.insert_after) || 1;
      const insertValue = Number(parameters?.insert_value) || 99;
      const newId = `node_${Date.now()}`;
      const newAddress = BASE_ADDRESS + nodes.length * NODE_SIZE;

      let curr = head;
      let prev: string | null = null;
      let index = 0;
      while (curr && index < insertAfter) {
        const node = findNode(curr);
        if (node) {
          newFrames.push({
            nodes: [...nodes],
            head,
            current: curr,
            action: "traverse",
            description: `Traversing to position ${insertAfter}: visiting ${node.value}`,
          });
        }
        prev = curr;
        curr = node?.next || null;
        index++;
      }

      const newNode: Node = { id: newId, value: insertValue, next: curr, address: newAddress };
      const updatedNodes = [...nodes, newNode];

      if (prev) {
        const prevNode = updatedNodes.find(n => n.id === prev);
        if (prevNode) prevNode.next = newId;
      } else {
        newFrames.push({
          nodes: updatedNodes,
          head: newId,
          current: newId,
          action: "insert_head",
          description: `Inserting ${insertValue} as new head`,
        });
      }

      if (!prev) {
        newFrames.push({
          nodes: updatedNodes,
          head: newId,
          current: newId,
          action: "insert_head",
          description: `Inserting ${insertValue} as new head`,
        });
      } else {
        newFrames.push({
          nodes: updatedNodes,
          head,
          current: newId,
          action: "insert",
          description: `Inserted ${insertValue} after ${prevNode?.value} (address ${newAddress})`,
        });
      }
    }

    if (op === "delete") {
      const deleteValue = Number(parameters?.delete_value) || 30;
      let curr = head;
      let prev: string | null = null;

      while (curr) {
        const node = findNode(curr);
        if (node) {
          newFrames.push({
            nodes: [...nodes],
            head,
            current: curr,
            action: "search",
            description: `Searching for ${deleteValue}: checking ${node.value}`,
          });
          if (node.value === deleteValue) {
            if (prev) {
              const prevNode = nodes.find(n => n.id === prev);
              if (prevNode) prevNode.next = node.next;
            } else {
              newFrames.push({
                nodes: [...nodes].filter(n => n.id !== curr),
                head: node.next,
                current: node.next,
                action: "delete_head",
                description: `Deleting head node with value ${deleteValue}`,
              });
              break;
            }
            newFrames.push({
              nodes: [...nodes].filter(n => n.id !== curr),
              head,
              current: node.next,
              action: "delete",
              description: `Deleted node with value ${deleteValue}`,
            });
            break;
          }
        }
        prev = curr;
        curr = node?.next || null;
      }
    }

    if (op === "reverse") {
      let curr = head;
      let prev: string | null = null;
      let next: string | null = null;
      const updatedNodes = [...nodes];

      while (curr) {
        const node = updatedNodes.find(n => n.id === curr);
        next = node?.next || null;
        newFrames.push({
          nodes: [...updatedNodes],
          head,
          current: curr,
          action: "reverse_step",
          description: `Reversing pointer: ${node?.value} -> next was ${next || "NULL"}`,
        });
        if (node) node.next = prev;
        prev = curr;
        curr = next;
      }
      newFrames.push({
        nodes: updatedNodes,
        head: prev,
        current: prev,
        action: "reverse_complete",
        description: `List reversed. New head: ${updatedNodes.find(n => n.id === prev)?.value}`,
      });
    }

    if (op === "cycle_detect") {
      let slow = head;
      let fast = head;
      const updatedNodes = [...nodes];

      if (parameters?.create_cycle) {
        const last = updatedNodes[updatedNodes.length - 1];
        const cycleTarget = updatedNodes[Number(parameters?.cycle_at) || 1];
        if (last && cycleTarget) {
          last.next = cycleTarget.id;
        }
      }

      let step = 0;
      while (slow && fast) {
        const slowNode = updatedNodes.find(n => n.id === slow);
        const fastNode = updatedNodes.find(n => n.id === fast);
        const fastNext = fastNode?.next ? updatedNodes.find(n => n.id === fastNode.next)?.next : null;

        newFrames.push({
          nodes: [...updatedNodes],
          head,
          current: slow,
          action: "cycle_check",
          description: `Step ${step + 1}: slow at ${slowNode?.value}, fast at ${fastNode?.value}`,
        });

        if (slow === fast && step > 0) {
          newFrames.push({
            nodes: [...updatedNodes],
            head,
            current: slow,
            action: "cycle_found",
            description: `Cycle detected! Slow and fast met at ${slowNode?.value}`,
          });
          break;
        }

        slow = slowNode?.next || null;
        fast = fastNext || null;
        step++;

        if (!slow || !fast) {
          newFrames.push({
            nodes: [...updatedNodes],
            head,
            current: null,
            action: "no_cycle",
            description: "No cycle detected — reached end of list",
          });
          break;
        }
      }
    }

    setFrames(newFrames);
    setStepIndex(0);
    setCompleted(false);
  }, [head, nodes, findNode, parameters]);

  const stepForward = useCallback(() => {
    if (stepIndex >= frames.length - 1) return;
    const nextFrame = frames[stepIndex + 1];
    setStepIndex(i => i + 1);
    setCurrentNode(nextFrame.current);
    if (nextFrame.action.startsWith("insert") || nextFrame.action.startsWith("delete") || nextFrame.action === "reverse_complete") {
      setNodes(nextFrame.nodes);
      setHead(nextFrame.head);
    }
    onAction?.("step_forward", { step: stepIndex + 1, action: nextFrame.action });
  }, [stepIndex, frames, onAction]);

  const stepBackward = useCallback(() => {
    if (stepIndex <= 0) return;
    const prevFrame = frames[stepIndex - 1];
    setStepIndex(i => i - 1);
    setCurrentNode(prevFrame.current);
    if (prevFrame.action.startsWith("insert") || prevFrame.action.startsWith("delete") || prevFrame.action === "reverse_complete") {
      setNodes(prevFrame.nodes);
      setHead(prevFrame.head);
    }
    onAction?.("step_backward", { step: stepIndex - 1, action: prevFrame.action });
  }, [stepIndex, frames, onAction]);

  const reset = useCallback(() => {
    setNodes(initialValues.map((value, index) => ({
      id: `node_${index}`,
      value,
      next: index < initialValues.length - 1 ? `node_${index + 1}` : null,
      address: BASE_ADDRESS + index * NODE_SIZE,
    })));
    setHead(nodes[0]?.id || null);
    setStepIndex(0);
    setCurrentNode(nodes[0]?.id || null);
    setFrames([]);
    setCompleted(false);
    setError(null);
    onAction?.("reset", {});
  }, [initialValues, nodes, onAction]);

  const runOperation = useCallback((op: string) => {
    setError(null);
    buildFrames(op);
  }, [buildFrames]);

  return (
    <Card tone="coding" interactive className={["max-w-4xl mx-auto", className].filter(Boolean).join(" ")}>
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="font-bold text-text-primary text-sm">Linked List Laboratory</h3>
            <p className="text-xs text-text-muted">
              Node creation, traversal, insertion, deletion, reversal, cycle detection
            </p>
          </div>
          <select
            className="text-xs font-mono text-text-muted bg-white px-2 py-1 rounded border border-border"
            value={operation}
            onChange={(e) => {
              onAction?.("change_operation", { operation: e.target.value });
              runOperation(e.target.value);
            }}
            disabled={sessionError !== null}
          >
            <option value="traverse">Traverse</option>
            <option value="search">Search</option>
            <option value="insert">Insert After Position</option>
            <option value="delete">Delete Value</option>
            <option value="reverse">Reverse List</option>
            <option value="cycle_detect">Cycle Detection (Floyd's)</option>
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
            {/* Linked List Visualization */}
            <div>
              <h4 className="font-bold text-text-primary text-sm mb-2">Linked List Structure</h4>
              <div className="flex items-center gap-1 overflow-x-auto pb-4">
                {head && (
                  <>
                    <div className="flex items-center">
                      <span className="text-[10px] text-text-muted px-2 py-1 bg-primary/10 rounded text-primary">HEAD</span>
                      <PointerArrow
                        fromX={0}
                        fromY={40}
                        toX={60}
                        toY={40}
                        color="#3b82f6"
                        strokeWidth={2}
                      />
                    </div>
                    {(() => {
                      const visited = new Set<string>();
                      let curr = head;
                      const rendered: React.ReactNode[] = [];
                      let safety = 0;
                      while (curr && safety < 20) {
                        if (visited.has(curr)) {
                          rendered.push(
                            <div key={curr} className="flex items-center">
                              <MemoryCell
                                address={`0x${findNode(curr)?.address.toString(16)}`}
                                value={`${findNode(curr)?.value} (cycle)`}
                                highlighted={currentNode === curr}
                                error={true}
                                size="sm"
                              />
                              <span className="text-rose-500 mx-1">↻ CYCLE</span>
                            </div>
                          );
                          break;
                        }
                        visited.add(curr);
                        const node = findNode(curr);
                        if (node) {
                          rendered.push(
                            <div key={curr} className="flex items-center">
                              <MemoryCell
                                address={`0x${node.address.toString(16)}`}
                                value={node.value}
                                highlighted={currentNode === curr}
                                size="sm"
                              />
                              {node.next && (
                                <PointerArrow
                                  fromX={0}
                                  fromY={40}
                                  toX={60}
                                  toY={40}
                                  color="#3b82f6"
                                  strokeWidth={2}
                                />
                              )}
                            </div>
                          );
                        }
                        curr = node?.next || null;
                        safety++;
                      }
                      if (curr === null) {
                        rendered.push(
                          <div key="null" className="flex items-center">
                            <div className="w-20 h-20 rounded-lg border-2 border-dashed border-slate-300 flex items-center justify-center">
                              <span className="text-[10px] text-text-muted">NULL</span>
                            </div>
                          </div>
                        );
                      }
                      return <>{rendered}</>;
                    })()}
                  </>
                )}
                {!head && (
                  <div className="text-text-muted text-center py-8">
                    Empty list
                  </div>
                )}
              </div>
            </div>

            {/* Node Details */}
            {currentNode && (
              <div className="p-4 rounded-lg border border-border bg-white">
                <h4 className="font-bold text-text-primary text-sm mb-2">Current Node Details</h4>
                <div className="grid grid-cols-3 gap-2 text-sm">
                  <div>
                    <span className="text-text-muted">Address: </span>
                    <span className="font-mono text-text-primary">0x{findNode(currentNode)?.address.toString(16)}</span>
                  </div>
                  <div>
                    <span className="text-text-muted">Value: </span>
                    <span className="font-bold text-text-primary">{findNode(currentNode)?.value}</span>
                  </div>
                  <div>
                    <span className="text-text-muted">Next: </span>
                    <span className="font-mono text-text-primary">
                      {findNode(currentNode)?.next ? `0x${findNode(findNode(currentNode)?.next!)?.address.toString(16)}` : "NULL"}
                    </span>
                  </div>
                </div>
              </div>
            )}

            {frames.length > 0 && (
              <div className="p-4 rounded-lg bg-blue-50 border border-blue-200">
                <h4 className="font-bold text-text-primary text-sm mb-1">Step Description</h4>
                <p className="text-sm text-text-secondary">{frames[stepIndex]?.description || "Starting..."}</p>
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
            <OperationCounter label="Steps" value={frames.length} tone="success" />
            <OperationCounter label="Current Step" value={stepIndex + 1} tone="warn" />
            <div className="rounded-lg border border-border bg-surface p-3 text-[11px]">
              <div className="font-bold text-text-primary mb-2">Operations</div>
              <div className="space-y-1">
                <Button variant="outline" size="xs" className="w-full justify-start" onClick={() => runOperation("traverse")} disabled={sessionError !== null}>
                  Traverse
                </Button>
                <Button variant="outline" size="xs" className="w-full justify-start" onClick={() => runOperation("search")} disabled={sessionError !== null}>
                  Search
                </Button>
                <Button variant="outline" size="xs" className="w-full justify-start" onClick={() => runOperation("insert")} disabled={sessionError !== null}>
                  Insert
                </Button>
                <Button variant="outline" size="xs" className="w-full justify-start" onClick={() => runOperation("delete")} disabled={sessionError !== null}>
                  Delete
                </Button>
                <Button variant="outline" size="xs" className="w-full justify-start" onClick={() => runOperation("reverse")} disabled={sessionError !== null}>
                  Reverse
                </Button>
                <Button variant="outline" size="xs" className="w-full justify-start" onClick={() => runOperation("cycle_detect")} disabled={sessionError !== null}>
                  Detect Cycle
                </Button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </Card>
  );
};

export default LinkedListLab;