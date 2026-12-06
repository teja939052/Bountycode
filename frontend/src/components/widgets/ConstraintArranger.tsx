import React, { useState, useCallback, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { CheckCircle, XCircle, Plus, Minus, Terminal, Database, Play, RefreshCw } from "lucide-react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";
import api from "@/services/api";

/**
 * ConstraintArranger — Logical reasoning arrangement laboratory.
 *
 * Students assign entities to positions under explicit constraints.
 * Shows which constraints are satisfied or violated.
 *
 * Connects to backend: constraint_v1 simulation engine.
 */

interface ConstraintArrangerProps {
  skillId?: string;
  sessionId?: string;
  sessionStudentId?: string;
  entities?: string[];
  positions?: number[];
  constraints?: Array<{ type: string; entity1: string; entity2: string }>;
  onAction?: (action: string, payload: Record<string, unknown>) => void;
}

export default function ConstraintArranger({
  skillId = "reasoning.constraint_satisfaction",
  sessionId,
  sessionStudentId,
  entities = ["A", "B", "C"],
  positions = [0, 1, 2],
  constraints = [{ type: "before", entity1: "A", entity2: "B" }],
  onAction,
}: ConstraintArrangerProps) {
  const [assignment, setAssignment] = useState<Record<string, number>>({});
  const [usedPositions, setUsedPositions] = useState<Set<number>>(new Set());
  const [completed, setCompleted] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [localSession,setLocalSession] = useState<{id:string;student:string}|null>(null);
  const sid = sessionId || localSession?.id;
  const student = sessionStudentId || localSession?.student;
  useEffect(() => {
    const init = async () => {
      try {
        if (sessionId && sessionStudentId) return;
        const started = await api.lessonRuntime.startSession(skillId);
        setLocalSession({id:started.session_id,student:started.student_id});
        const view = await api.lessonRuntime.getSimulationView(
          started.session_id,
          started.student_id,
          `${skillId}_step_0`
        );
        if (view.view.assignment && typeof view.view.assignment === "object" && !Array.isArray(view.view.assignment) && Object.values(view.view.assignment).every(v => typeof v === "number" && Number.isInteger(v))) {
          setAssignment(view.view.assignment as Record<string, number>);
        }
        if (Array.isArray(view.view.used_positions) && view.view.used_positions.every(v => typeof v === "number")) {
          setUsedPositions(new Set(view.view.used_positions));
        }
        if (view.view.completed) {
          setCompleted(true);
        }
      } catch {
        // Local fallback
      }
    };
    init();
  }, [skillId, sessionId, sessionStudentId]);

  const handleAssign = useCallback(
    async (entity: string, position: number) => {
      if (!sid || !student) {
        // Local handling
        if (usedPositions.has(position) || entity in assignment || !entities.includes(entity) || !positions.includes(position)) return;
        setError(null);
        const newAssignment = { ...assignment, [entity]: position };
        const newUsedPositions = new Set(usedPositions);
        newUsedPositions.add(position);
        setAssignment(newAssignment);
        setUsedPositions(newUsedPositions);
        checkCompletion(newAssignment, newUsedPositions);
        onAction?.("assign_entity", { entity, position });
        return;
      }

      setError(null);
      try {
        const result = await api.lessonRuntime.submitInteraction(
          sid,
          student,
          "assign_entity",
          {
            submission_id: `ca_${Date.now()}`,
            entity,
            position,
          }
        );

        const view = await api.lessonRuntime.getSimulationView(
          sid,
          student,
          `${skillId}_step_0`
        );

        if (view.view.assignment && typeof view.view.assignment === "object" && !Array.isArray(view.view.assignment) && Object.values(view.view.assignment).every(v => typeof v === "number" && Number.isInteger(v))) {
          setAssignment(view.view.assignment as Record<string, number>);
        }
        if (Array.isArray(view.view.used_positions) && view.view.used_positions.every(v => typeof v === "number")) {
          setUsedPositions(new Set(view.view.used_positions));
        }
        if (view.view.completed) {
          setCompleted(true);
          onAction?.("exploration_complete", {});
        }
        if (view.view.valid === false) {
          setError("Constraint violated — adjust your arrangement");
        }
      } catch (err: any) {
        setError(err?.message || "Assignment failed");
      }
    },
    [sid, student, skillId, assignment, usedPositions, onAction]
  );

  const handleUnassign = useCallback(
    async (entity: string) => {
      if (!sid || !student) {
        setError(null);
        const newAssignment = { ...assignment };
        delete newAssignment[entity];
        const newUsedPositions = new Set(usedPositions);
        // Remove the position this entity was assigned to
        // We need to find which position this entity was at
        // Actually, we should just recalculate used positions from newAssignment
        const updatedUsedPositions = new Set(Object.values(newAssignment));
        setAssignment(newAssignment);
        setUsedPositions(updatedUsedPositions);
        onAction?.("unassign_entity", { entity });
        return;
      }

      setError(null);
      try {
        const result = await api.lessonRuntime.submitInteraction(
          sid,
          student,
          "unassign_entity",
          { submission_id: `ca_un_${Date.now()}`, entity }
        );

        const view = await api.lessonRuntime.getSimulationView(
          sid,
          student,
          `${skillId}_step_0`
        );

        if (view.view.assignment && typeof view.view.assignment === "object" && !Array.isArray(view.view.assignment) && Object.values(view.view.assignment).every(v => typeof v === "number" && Number.isInteger(v))) {
          setAssignment(view.view.assignment as Record<string, number>);
        }
        if (Array.isArray(view.view.used_positions) && view.view.used_positions.every(v => typeof v === "number")) {
          setUsedPositions(new Set(view.view.used_positions));
        }
      } catch (err: any) {
        setError(err?.message || "Unassign failed");
      }
    },
    [sid, student, skillId, assignment, usedPositions, onAction]
  );

  const checkCompletion = (
    assignment: Record<string, number>,
    usedPositions: Set<number>
  ) => {
    const allAssigned = Object.keys(assignment).length === entities.length;
    const allConstraintsSatisfied = constraints.every((c) => {
      if (c.type === "before") {
        return assignment[c.entity1] !== undefined && assignment[c.entity2] !== undefined
          ? assignment[c.entity1] < assignment[c.entity2]
          : true;
      }
      if (c.type === "adjacent") {
        return assignment[c.entity1] !== undefined && assignment[c.entity2] !== undefined
          ? Math.abs(assignment[c.entity1] - assignment[c.entity2]) === 1
          : true;
      }
      if (c.type === "not_adjacent") {
        return assignment[c.entity1] !== undefined && assignment[c.entity2] !== undefined
          ? Math.abs(assignment[c.entity1] - assignment[c.entity2]) !== 1
          : true;
      }
      return true;
    });

    if (allAssigned && allConstraintsSatisfied) {
      setCompleted(true);
      onAction?.("exploration_complete", {});
    }
  };

  const allAssigned = Object.keys(assignment).length === entities.length;
  const allConstraintsSatisfied = constraints.every((c) => {
    if (c.type === "before") {
      return assignment[c.entity1] !== undefined && assignment[c.entity2] !== undefined
        ? assignment[c.entity1] < assignment[c.entity2]
        : true;
    }
    if (c.type === "adjacent") {
      return assignment[c.entity1] !== undefined && assignment[c.entity2] !== undefined
        ? Math.abs(assignment[c.entity1] - assignment[c.entity2]) === 1
        : true;
    }
    if (c.type === "not_adjacent") {
      return assignment[c.entity1] !== undefined && assignment[c.entity2] !== undefined
        ? Math.abs(assignment[c.entity1] - assignment[c.entity2]) !== 1
        : true;
    }
    return true;
  });

  const canComplete = allAssigned && allConstraintsSatisfied;

  return (
    <Card tone="reasoning" interactive={false} className="max-w-2xl mx-auto">
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="font-bold text-text-primary text-sm">Constraint Arranger</h3>
            <p className="text-xs text-text-muted">
              Place entities in positions satisfying all constraints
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
        {/* Constraints panel */}
        <div className="mb-6 rounded-xl border border-border p-4 bg-surface">
          <p className="text-xs font-bold text-text-muted mb-2 uppercase tracking-wider">
            Constraints
          </p>
          <div className="space-y-2">
            {constraints.map((c, i) => {
              const satisfied =
                assignment[c.entity1] !== undefined && assignment[c.entity2] !== undefined
                  ? c.type === "before"
                    ? assignment[c.entity1] < assignment[c.entity2]
                    : c.type === "adjacent"
                    ? Math.abs(assignment[c.entity1] - assignment[c.entity2]) === 1
                    : Math.abs(assignment[c.entity1] - assignment[c.entity2]) !== 1
                  : true;
              return (
                <div key={i} className="flex items-center gap-2 text-xs">
                  <span className={`text-text-muted ${satisfied ? "text-emerald-600" : "text-rose-600"}`}>
                    {satisfied ? "✓" : "✗"}
                  </span>
                  <span className="text-text-primary">{c.entity1}</span>{" "}
                  <span className="text-text-muted">
                    {c.type === "before" ? "before" : c.type === "adjacent" ? "adjacent to" : "not adjacent to"}
                  </span>
                  <span className="font-mono text-text-primary">{c.entity2}</span>
                </div>
              );
            })}
          </div>
        </div>

        {/* Arrangement grid */}
        <div className="mb-6">
          <p className="text-xs font-bold text-text-muted mb-2 uppercase tracking-wider">
            Positions
          </p>
          <div className="flex gap-4">
            {positions.map((pos) => {
              const entityAtPos = Object.entries(assignment).find(
                ([, p]) => p === pos
              )?.[0];
              const entity = entityAtPos ? entities.find((e) => e === entityAtPos) : null;
              return (
                <div
                  key={pos}
                  className={`flex flex-col items-center gap-2 cursor-pointer rounded-xl border p-4 transition-colors ${
                    entity
                      ? "bg-primary/10 border-primary/30"
                      : usedPositions.has(pos)
                      ? "bg-rose-500/10 border-rose-400/30"
                      : "bg-white border-slate-200 hover:border-primary/50 hover:bg-primary/5"
                  }`}
                  onClick={() => {
                    if (entity) {
                      handleUnassign(entity);
                    } else {
                      const unassigned = entities.find((e) => !(e in assignment));
                      if (unassigned) {
                        handleAssign(unassigned, pos);
                      }
                    }
                  }}
                >
                  <span className="text-[10px] text-text-muted font-mono">Pos {pos}</span>
                  {entity ? (
                    <span className="text-lg font-bold text-text-primary bg-primary/20 px-2 py-1 rounded-md">
                      {entity}
                    </span>
                  ) : (
                    <span className="text-xs text-text-muted">Empty</span>
                  )}
                </div>
              );
            })}
          </div>
        </div>

        {/* Entity selection */}
        <div className="mb-6">
          <p className="text-xs font-bold text-text-muted mb-2 uppercase tracking-wider">
            Entities
          </p>
          <div className="flex gap-2">
            {entities.map((entity) => {
              const isAssigned = entity in assignment;
              return (
                <Button
                  key={entity}
                  variant={isAssigned ? "outline" : "primary"}
                  size="sm"
                  disabled={isAssigned}
                  onClick={() => {
                    if (!isAssigned) {
                      const emptyPos = positions.find((p) => !usedPositions.has(p));
                      if (emptyPos !== undefined) {
                        handleAssign(entity, emptyPos);
                      }
                    }
                  }}
                >
                  {entity}
                </Button>
              );
            })}
          </div>
        </div>

        {error && (
          <div className="mt-3 rounded-lg border border-rose-400/30 p-3 bg-rose-500/5">
            <span className="text-xs text-rose-600">{error}</span>
          </div>
        )}

        <div className="flex justify-between">
          <Button
            variant="outline"
            size="sm"
            onClick={() => {
              setAssignment({});
              setUsedPositions(new Set());
              setError(null);
              setCompleted(false);
            }}
          >
            <RefreshCw size={14} /> Reset
          </Button>
          <Button
            variant="primary"
            size="sm"
            disabled={!canComplete || completed}
            onClick={() => {
              setCompleted(true);
              onAction?.("exploration_complete", {});
            }}
          >
            <Play size={14} /> Submit Arrangement
          </Button>
        </div>

        {canComplete && !completed && (
          <div className="mt-3 p-3 rounded-lg bg-emerald-50/10 border border-emerald-500/20">
            <span className="text-xs font-bold text-emerald-600">
              All constraints satisfied — submit to complete
            </span>
          </div>
        )}
      </div>
    </Card>
  );
}
