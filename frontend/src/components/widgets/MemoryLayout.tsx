import { useMemo, useState } from "react";
import { ArrowLeftRight, Copy, RotateCcw } from "lucide-react";
import { Card } from "@/components/design-system/Card";

type StackCell = { name: string; value: unknown; address: string; kind?: "primitive" | "reference"; type?: string; object_id?: string | null };
type HeapCell = { id?: string; name: string; value?: unknown; fields?: Record<string, unknown>; address: string; referencedBy?: string[]; class?: string };
type MemoryView = { stack?: StackCell[]; heap?: HeapCell[]; error?: string | null; last_action?: string | null; can_complete?: boolean; completed?: boolean };
type MemoryLayoutProps = {
  skillId?: string;
  stack?: StackCell[];
  heap?: HeapCell[];
  variables?: Array<{ name: string; type?: string; value?: unknown; object_id?: string }> | Record<string, unknown>;
  objects?: Array<{ id: string; class?: string; type?: string; fields?: Record<string, unknown>; value?: unknown; address?: string }>;
  references?: Record<string, string | null>;
  simulationView?: MemoryView | null;
  sessionId?: string;
  onAction?: (action: string, payload?: Record<string, unknown>) => void | Promise<void>;
  onComplete?: (correct: boolean) => void;
};

function objectId(object: HeapCell): string {
  return object.id || object.address || object.name;
}

function isReference(variable: StackCell, heap: HeapCell[]): boolean {
  return variable.kind === "reference"
    || Boolean(variable.object_id)
    || (typeof variable.value === "string" && variable.value.startsWith("ref → "))
    || heap.some((object) => object.referencedBy?.includes(variable.name));
}

function bindLocalReference(stack: StackCell[], heap: HeapCell[], source: string, target: string) {
  const sourceCell = stack.find((item) => item.name === source);
  if (!sourceCell || !target.trim()) return { stack, heap };
  const targetCell = stack.find((item) => item.name === target);
  const nextValue = sourceCell.value;
  const nextStack = targetCell
    ? stack.map((item) => item.name === target ? { ...item, kind: "reference" as const, value: nextValue, object_id: sourceCell.object_id } : item)
    : [...stack, { name: target, kind: "reference" as const, value: nextValue, object_id: sourceCell.object_id, address: `frame:${target}` }];
  const nextHeap = heap.map((object) => {
    const refs = new Set(object.referencedBy || []);
    if (targetCell) refs.delete(target);
    if (object.referencedBy?.includes(source)) refs.add(target);
    return { ...object, referencedBy: [...refs] };
  });
  return { stack: nextStack, heap: nextHeap };
}

export default function MemoryLayout({
  skillId = "c.memory_layout",
  stack = [],
  heap = [],
  variables,
  objects = [],
  references = {},
  simulationView,
  sessionId,
  onAction,
}: MemoryLayoutProps) {
  const [sourceName, setSourceName] = useState("");
  const [aliasName, setAliasName] = useState("backup");
  const [selectedObject, setSelectedObject] = useState("");
  const [selectedField, setSelectedField] = useState("value");
  const [replacementValue, setReplacementValue] = useState("");
  const normalizedObjects: HeapCell[] = objects.map((object) => ({
    id: object.id,
    name: object.id,
    class: object.class || object.type || "Object",
    fields: object.fields || (object.value === undefined ? {} : { value: object.value }),
    value: object.value,
    address: object.address || object.id,
    referencedBy: Object.entries(references).filter(([, target]) => target === object.id).map(([name]) => name),
  }));
  const normalizedStack: StackCell[] = (() => {
    if (Array.isArray(variables)) return variables.map((variable) => {
      const target = references[variable.name] ?? variable.object_id;
      const targetObject = target ? normalizedObjects.find((item) => item.id === target) : undefined;
      return target
        ? { name: variable.name, kind: "reference", type: variable.type || targetObject?.class, object_id: target, value: `ref → ${targetObject?.address || target}`, address: `frame:${variable.name}` }
        : { name: variable.name, kind: "primitive", type: variable.type || "int", value: variable.value, address: `frame:${variable.name}` };
    });
    if (variables && typeof variables === "object") return Object.entries(variables).map(([name, value]) => {
      const target = references[name];
      const targetObject = target ? normalizedObjects.find((item) => item.id === target) : undefined;
      return target
        ? { name, kind: "reference", type: targetObject?.class, object_id: target, value: `ref → ${targetObject?.address || target}`, address: `frame:${name}` }
        : { name, kind: "primitive", type: typeof value, value, address: `frame:${name}` };
    });
    return Object.entries(references).map(([name, target]) => {
      const targetObject = target ? normalizedObjects.find((item) => item.id === target) : undefined;
      return { name, kind: "reference", type: targetObject?.class, object_id: target || undefined, value: targetObject ? `ref → ${targetObject.address}` : "null", address: `frame:${name}` };
    });
  })();
  const initialStack = stack.length ? stack : normalizedStack;
  const initialHeap = heap.length ? heap : normalizedObjects;
  const sourceKey = useMemo(() => JSON.stringify([initialStack, initialHeap]), [initialStack, initialHeap]);
  const [localSnapshot, setLocalSnapshot] = useState<{ key: string; stack: StackCell[]; heap: HeapCell[]; canComplete: boolean; completed: boolean }>({ key: sourceKey, stack: initialStack, heap: initialHeap, canComplete: false, completed: false });
  const visibleStack = simulationView?.stack ?? (localSnapshot.key === sourceKey ? localSnapshot.stack : initialStack);
  const visibleHeap = simulationView?.heap ?? (localSnapshot.key === sourceKey ? localSnapshot.heap : initialHeap);
  const referenceCells = visibleStack.filter((item) => isReference(item, visibleHeap));
  const source = referenceCells.find((item) => item.name === sourceName) || referenceCells[0];
  const chosenObject = visibleHeap.find((item) => objectId(item) === selectedObject) || visibleHeap[0];
  const serverOwned = Boolean(sessionId && onAction);
  const canEdit = referenceCells.length > 0 && visibleHeap.length > 0;
  const localCanComplete = localSnapshot.key === sourceKey && localSnapshot.canComplete;
  const complete = simulationView?.completed === true || (!serverOwned && localSnapshot.key === sourceKey && localSnapshot.completed);

  function submitAction(action: string, payload: Record<string, unknown>, preview: () => { stack: StackCell[]; heap: HeapCell[] }) {
    if (serverOwned && onAction) {
      void onAction(action, payload);
      return;
    }
    const next = preview();
    setLocalSnapshot({
      key: sourceKey,
      ...next,
      canComplete: action === "reset" || action === "complete" ? false : true,
      completed: action === "complete",
    });
  }

  return (
    <Card tone="programming" interactive={false} className="mx-auto max-w-3xl">
      <div className="border-b border-border bg-surface-elevated px-5 py-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h3 className="text-sm font-bold text-text-primary">Java memory · stack and heap</h3>
          <span className="text-xs text-text-muted">{serverOwned ? "Lesson runtime state" : "Local exploration · not saved"}</span>
        </div>
        <p className="mt-1 text-xs text-text-secondary">Primitive assignment copies a value. Object assignment copies a reference; field mutation changes the shared heap object.</p>
      </div>

      <div className="grid gap-4 p-4 sm:grid-cols-2 sm:p-6">
        <section className="min-h-48 rounded-lg border border-border p-3" aria-label="Stack variables">
          <div className="mb-2 flex items-center justify-between">
            <span className="text-xs font-bold text-text-primary">Stack</span>
            <span className="text-[10px] text-text-muted">{visibleStack.length} variables</span>
          </div>
          <div className="space-y-1 border-t border-border/30 pt-2">
            {visibleStack.map((variable) => (
              <div key={variable.name} className="grid grid-cols-[1fr_auto] gap-2 rounded-md bg-surface-base px-2 py-2 font-mono text-[11px]">
                <span className="text-text-secondary">{variable.name} · {variable.type || (isReference(variable, visibleHeap) ? "reference" : "primitive")}</span>
                <span className={isReference(variable, visibleHeap) ? "text-emerald-700" : "text-text-primary"}>{String(variable.value ?? "null")}</span>
                <span className="col-span-2 text-[10px] text-text-muted">{variable.address}</span>
              </div>
            ))}
          </div>
        </section>

        <section className="min-h-48 rounded-lg border border-border p-3" aria-label="Heap objects">
          <div className="mb-2 flex items-center justify-between">
            <span className="text-xs font-bold text-text-primary">Heap objects</span>
            <span className="text-[10px] text-text-muted">{visibleHeap.length} objects</span>
          </div>
          <div className="space-y-1 border-t border-border/30 pt-2">
            {visibleHeap.map((object) => (
              <div key={objectId(object)} className="rounded-md bg-surface-base px-2 py-2 font-mono text-[11px]">
                <div className="flex justify-between gap-2"><span className="font-semibold text-text-primary">{object.class || object.name}</span><span className="text-text-muted">{object.address}</span></div>
                <pre className="mt-1 whitespace-pre-wrap text-text-secondary">{JSON.stringify(object.fields ?? object.value ?? null)}</pre>
                <p className="mt-1 text-[10px] text-emerald-700">Referenced by: {object.referencedBy?.join(", ") || "none"}</p>
              </div>
            ))}
          </div>
        </section>
      </div>

      {canEdit && (
        <section className="border-t border-border px-4 py-4 sm:px-6" aria-label="Java reference actions">
          <div className="grid gap-3 sm:grid-cols-2" data-skill={skillId}>
            <label className="text-xs text-text-secondary">Reference to act on
              <select aria-label="Reference to act on" className="mt-1 w-full rounded-lg border border-border bg-white px-2 py-2 text-sm text-text-primary" value={source?.name || ""} onChange={(event) => setSourceName(event.target.value)}>
                {referenceCells.map((item) => <option key={item.name} value={item.name}>{item.name}</option>)}
              </select>
            </label>
            <label className="text-xs text-text-secondary">Heap object
              <select aria-label="Heap object" className="mt-1 w-full rounded-lg border border-border bg-white px-2 py-2 text-sm text-text-primary" value={objectId(chosenObject)} onChange={(event) => setSelectedObject(event.target.value)}>
                {visibleHeap.map((item) => <option key={objectId(item)} value={objectId(item)}>{item.class || item.name} · {item.address}</option>)}
              </select>
            </label>
            <label className="text-xs text-text-secondary">New reference variable
              <input aria-label="New reference variable" className="mt-1 w-full rounded-lg border border-border px-2 py-2 text-sm text-text-primary" value={aliasName} onChange={(event) => setAliasName(event.target.value)} />
            </label>
            <label className="text-xs text-text-secondary">Field name
              <input aria-label="Field name" className="mt-1 w-full rounded-lg border border-border px-2 py-2 text-sm text-text-primary" value={selectedField} onChange={(event) => setSelectedField(event.target.value)} />
            </label>
            <label className="text-xs text-text-secondary">Field value
              <input aria-label="Field value" className="mt-1 w-full rounded-lg border border-border px-2 py-2 text-sm text-text-primary" value={replacementValue} onChange={(event) => setReplacementValue(event.target.value)} placeholder="Enter a new field value" />
            </label>
          </div>
          <div className="mt-3 flex flex-wrap gap-2">
            <button type="button" className="inline-flex min-h-9 items-center gap-1 rounded-lg border border-border px-3 text-xs font-semibold text-text-primary disabled:opacity-40" disabled={!source || !aliasName.trim()} onClick={() => submitAction("alias_reference", { source: source?.name, target: aliasName.trim() }, () => bindLocalReference(visibleStack, visibleHeap, source?.name || "", aliasName.trim()))}>
              <ArrowLeftRight size={13} /> Copy reference
            </button>
            <button type="button" className="inline-flex min-h-9 items-center gap-1 rounded-lg border border-border px-3 text-xs font-semibold text-text-primary disabled:opacity-40" disabled={!source} onClick={() => submitAction("reassign_reference", { variable: source?.name, object_id: objectId(chosenObject) }, () => ({ stack: visibleStack.map((item) => item.name === source?.name ? { ...item, object_id: objectId(chosenObject), value: `ref → ${chosenObject.address}` } : item), heap: visibleHeap.map((item) => ({ ...item, referencedBy: item === chosenObject ? [...new Set([...(item.referencedBy || []), source?.name || ""])] : (item.referencedBy || []).filter((name) => name !== source?.name) })) }))}>
              Reassign reference
            </button>
            <button type="button" className="inline-flex min-h-9 items-center gap-1 rounded-lg border border-border px-3 text-xs font-semibold text-text-primary disabled:opacity-40" disabled={!chosenObject || !replacementValue} onClick={() => submitAction("mutate_object", { object_id: objectId(chosenObject), field: selectedField, value: replacementValue }, () => ({ stack: visibleStack, heap: visibleHeap.map((item) => item === chosenObject ? { ...item, fields: { ...(item.fields || { value: item.value }), [selectedField]: replacementValue }, value: selectedField === "value" ? replacementValue : item.value } : item) }))}>
              Mutate shared object
            </button>
            <button type="button" className="inline-flex min-h-9 items-center gap-1 rounded-lg border border-border px-3 text-xs font-semibold text-text-primary disabled:opacity-40" disabled={serverOwned ? simulationView?.can_complete !== true : !localCanComplete} onClick={() => submitAction("complete", {}, () => ({ stack: visibleStack, heap: visibleHeap }))}>
              Complete exploration
            </button>
            <button type="button" className="inline-flex min-h-9 items-center gap-1 rounded-lg border border-border px-3 text-xs font-semibold text-text-primary" onClick={() => submitAction("reset", {}, () => ({ stack: initialStack, heap: initialHeap }))}>
              <RotateCcw size={13} /> Reset
            </button>
          </div>
          {simulationView?.error && <p role="alert" className="mt-3 text-xs text-red-700">{simulationView.error}</p>}
          <p role="status" className="mt-3 text-[10px] text-text-muted">
            {complete
              ? serverOwned ? "Exploration complete in the lesson runtime. Continue to the next beat." : "Local exploration complete. This preview does not save progress."
              : serverOwned ? "Actions go through the saved lesson runtime; Complete becomes available after a state change." : "Try aliasing a reference or changing a field. Complete is local; progress is not saved."}
          </p>
        </section>
      )}
    </Card>
  );
}
