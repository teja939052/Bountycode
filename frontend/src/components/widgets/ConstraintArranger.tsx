import { useState } from "react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";

type Constraint = { type: string; entity1: string; entity2: string };
type Assignment = Record<string, number>;
type Props = {
  skillId?: string;
  sessionId?: string | null;
  sessionStudentId?: string | null;
  entities?: string[];
  positions?: number[];
  constraints?: Constraint[];
  parameters?: Record<string, unknown>;
  view?: Record<string, unknown> | null;
  busy?: boolean;
  onAction?: (action: string, payload: Record<string, unknown>) => void;
};
const DEFAULT_CONSTRAINTS = [{ type: "before", entity1: "A", entity2: "B" }];
export function constraintStatus(clue: Constraint, assignment: Assignment): "satisfied" | "violated" | "pending" | "unsupported" {
  if (!["before", "adjacent", "not_adjacent"].includes(clue.type)) return "unsupported";
  if (!Object.hasOwn(assignment, clue.entity1) || !Object.hasOwn(assignment, clue.entity2)) return "pending";
  const a = assignment[clue.entity1], b = assignment[clue.entity2];
  const valid = clue.type === "before" ? a < b : clue.type === "adjacent" ? Math.abs(a - b) === 1 : Math.abs(a - b) !== 1;
  return valid ? "satisfied" : "violated";
}

export default function ConstraintArranger({ entities: suppliedEntities, positions: suppliedPositions, constraints: suppliedConstraints, parameters = {}, view, busy = false, onAction }: Props) {
  const entities = suppliedEntities ?? parameters.entities ?? ["A", "B", "C"];
  const positions = suppliedPositions ?? parameters.positions ?? [0, 1, 2];
  const clues = suppliedConstraints ?? parameters.constraints ?? DEFAULT_CONSTRAINTS;
  const [history, setHistory] = useState<Assignment[]>([{}]);
  const [selected, setSelected] = useState<string | null>(null);
  const connected = !!onAction;
  const assignment: Assignment = connected ? (view?.assignment as Assignment ?? {}) : history.at(-1) ?? {};
  if (!Array.isArray(entities) || !entities.length || entities.length > 20 || !entities.every(e => typeof e === "string" && e && !["__proto__", "constructor", "prototype"].includes(e)) ||
      new Set(entities).size !== entities.length || !Array.isArray(positions) || positions.length < entities.length || positions.length > 20 ||
      !positions.every(Number.isInteger) || new Set(positions).size !== positions.length || !Array.isArray(clues) || !clues.length ||
      !clues.every(c => c && entities.includes(c.entity1) && entities.includes(c.entity2) && c.entity1 !== c.entity2 && constraintStatus(c, {}) !== "unsupported")) {
    return <p role="status" className="rounded-xl border border-border p-4">This arrangement has unsupported or invalid model parameters.</p>;
  }
  const statuses = clues.map(clue => constraintStatus(clue, assignment));
  const complete = entities.every(e => Object.hasOwn(assignment, e)) && statuses.every(status => status === "satisfied");
  const change = (next: Assignment) => setHistory(h => [...h.slice(-99), next]);
  const place = (position: number) => {
    if (!selected || Object.values(assignment).includes(position)) return;
    if (connected) onAction?.("assign_entity", { entity: selected, position }); else change({ ...assignment, [selected]: position }); setSelected(null);
  };
  return (
    <Card hover={false} aria-busy={busy} className="space-y-5 !p-4 sm:!p-6">
      <div>
        <h3 className="text-lg font-semibold">Arrangement board</h3>
        <p className="text-sm text-text-secondary">Select an entity, then an empty position. Remove an entity to move it. {connected ? "Your board is saved in the current teaching session." : "Clue feedback is local teaching feedback, not an independent grade."}</p>
      </div>
      <section aria-label="Clues" className="space-y-2">
        <h4 className="font-semibold">Clues</h4>
        {clues.map((c, index) => <div key={index} className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-border p-3 text-sm">
          <span>{c.entity1} {c.type === "before" ? "is before" : c.type === "adjacent" ? "is next to" : "is not next to"} {c.entity2}</span>
          <strong className={statuses[index] === "violated" ? "text-rose-700" : statuses[index] === "satisfied" ? "text-emerald-700" : "text-text-secondary"}>{statuses[index]}</strong>
        </div>)}
      </section>
      <section aria-label="Entities" className="space-y-2">
        <h4 className="font-semibold">Choose an entity</h4>
        <div className="flex flex-wrap gap-2">
          {entities.map(e => <Button key={e} variant={selected === e ? "primary" : "outline"} aria-pressed={selected === e} disabled={busy || (connected && !view) || Object.hasOwn(assignment, e)} onClick={() => setSelected(e)}>{e}{Object.hasOwn(assignment, e) ? " (placed)" : ""}</Button>)}
        </div>
        <p role="status" className="text-sm">{selected ? `Selected ${selected}. Choose an empty position.` : "Choose an unplaced entity."}</p>
      </section>
      <section aria-label="Positions" className="space-y-2">
        <h4 className="font-semibold">Positions</h4>
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
          {[...positions].sort((a, b) => a - b).map(pos => {
            const entity = Object.entries(assignment).find(([, p]) => p === pos)?.[0];
            return <div key={pos} className="min-w-0 rounded-xl border border-border p-3 text-center">
              <div className="text-sm text-text-secondary">Position {pos}</div>
              {entity ? <><strong className="block break-words text-lg">{entity}</strong><Button variant="ghost" size="sm" disabled={busy} onClick={() => { if (connected) onAction?.("unassign_entity", { entity }); else { const next = { ...assignment }; delete next[entity]; change(next); } setSelected(entity); }} aria-label={`Remove ${entity} from position ${pos}`}>Remove</Button></> :
                <Button fullWidth variant="outline" disabled={busy || !selected || (connected && !view)} onClick={() => place(pos)} aria-label={`Place ${selected ?? "entity"} in position ${pos}`}>Place here</Button>}
            </div>;
          })}
        </div>
      </section>
      <div className="flex gap-2 flex-wrap">
        <Button variant="outline" disabled={busy || (connected ? view?.can_undo !== true : history.length <= 1)} onClick={() => { if (connected) onAction?.("undo", {}); else setHistory(h => h.slice(0, -1)); setSelected(null); }}>Undo</Button>
        <Button disabled={busy || (connected && !view)} variant="ghost" onClick={() => { if (connected) onAction?.("reset", {}); else setHistory([{}]); setSelected(null); }}>Reset board</Button>
      </div>
      <p role="status" className="text-sm font-medium">{complete ? "All clues are satisfied in this arrangement. There may be other valid arrangements." : `${Object.keys(assignment).length} of ${entities.length} entities placed.`}</p>
    </Card>
  );
}
