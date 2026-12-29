import {
  ArrowRight,
  Calculator,
  Clock3,
  Database,
  GitBranch,
  Network,
  Table2,
} from "lucide-react";
import { AnimatePresence, motion } from "framer-motion";
import { useState } from "react";
import useReducedMotion from "../../hooks/useReducedMotion";
import type { QuestionVisualizationResponse } from "../../services/api/questionVisualization";

type RecordValue = Record<string, unknown>;

export interface QuestionExperienceStageProps {
  visualization: QuestionVisualizationResponse;
  step: RecordValue;
  stepIndex: number;
  questionContext?: string;
}

export type VisualizationEvidenceMode = "runtime" | "conceptual" | "static";

const asRecord = (value: unknown): RecordValue =>
  value && typeof value === "object" && !Array.isArray(value) ? (value as RecordValue) : {};

const asArray = (value: unknown): unknown[] => (Array.isArray(value) ? value : []);

const text = (value: unknown, fallback = "") =>
  typeof value === "string" && value.trim() ? value.trim() : fallback;

const renderValue = (value: unknown): string => {
  if (value === null) return "NULL";
  if (typeof value === "string") return value;
  if (typeof value === "number" || typeof value === "boolean") return String(value);
  try {
    return JSON.stringify(value);
  } catch {
    return "Unavailable";
  }
};

const isSensitiveKey = (value: unknown) =>
  /^(answer|expected|solution|hidden|private|test(?:_case)?|correct_answer)$/i.test(String(value));

const safeEntries = (value: unknown) =>
  Object.entries(asRecord(value)).filter(([key]) => !isSensitiveKey(key));

const humanize = (value: string) =>
  value
    .replace(/^deterministic[_-]?/i, "")
    .replace(/[_.-]+/g, " ")
    .replace(/\b\w/g, (character) => character.toUpperCase());

export function getVisualizationEvidenceMode(
  visualization: QuestionVisualizationResponse,
): VisualizationEvidenceMode {
  const traceKind = text(visualization.provenance.trace_kind, "conceptual_model").toLowerCase();
  if (visualization.provenance.execution_verified || traceKind.includes("runtime")) return "runtime";
  if (traceKind.includes("concept") || traceKind.includes("model") || traceKind.includes("teaching")) return "conceptual";
  return "static";
}

function StepNarrative({ step, stepIndex }: { step: RecordValue; stepIndex: number }) {
  const label = text(step.action, text(step.event, text(step.phase, `Step ${stepIndex + 1}`)));
  const message = text(step.message, text(step.explanation));

  return (
    <div className="mb-4">
      <div className="text-[10px] font-mono uppercase tracking-[0.16em] text-primary">{label}</div>
      {message && <p className="mt-1 max-w-3xl text-sm leading-6 text-text">{message}</p>}
    </div>
  );
}

function EvidenceBoundary({ visualization }: { visualization: QuestionVisualizationResponse }) {
  const traceKind = text(visualization.provenance.trace_kind, "conceptual trace");
  const evidenceMode = getVisualizationEvidenceMode(visualization);
  const modeLabel = evidenceMode === "runtime"
    ? "Runtime-verified evidence"
    : evidenceMode === "conceptual"
      ? "Conceptual teaching model"
      : "Static deterministic trace";

  return (
    <div className={`question-visual-evidence question-visual-evidence-${evidenceMode} mt-4 flex items-start gap-2 rounded-xl px-3 py-2.5 text-xs leading-5`} role="note">
      <span className="question-visual-evidence-dot mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full" aria-hidden="true" />
      <span>
        <strong className="text-text">{modeLabel}.</strong>{" "}
        {evidenceMode === "runtime"
          ? `Recorded by the server · ${humanize(traceKind)}.`
          : `Server-provided teaching evidence · ${humanize(traceKind)}. This is not execution of your code.`}
      </span>
    </div>
  );
}

function Cell({ value, active, markers }: { value: unknown; active: boolean; markers: string[] }) {
  return (
    <div className={`relative min-w-[4.2rem] rounded-xl border px-3 pb-2 pt-4 text-center transition-colors ${active ? "border-primary bg-primary/10 shadow-sm" : "border-border bg-surface"}`}>
      {markers.length > 0 && (
        <div className="absolute -top-2 left-1/2 flex -translate-x-1/2 gap-1">
          {markers.map((marker) => (
            <span key={marker} className="rounded-full bg-primary px-1.5 py-0.5 text-[9px] font-bold uppercase tracking-wide text-primary-text">
              {marker}
            </span>
          ))}
        </div>
      )}
      <div className="text-[10px] font-mono text-text-muted">{value === null ? "NULL" : "value"}</div>
      <div className="mt-1 break-words font-mono text-sm font-semibold text-text">{renderValue(value)}</div>
    </div>
  );
}

function ArrayPointerView({ step }: { step: RecordValue }) {
  const source = ["array", "values", "items", "sequence", "aux", "cells"]
    .map((key) => asArray(step[key]))
    .find((values) => values.length > 0) || [];
  const values = source.map((value) => {
    const record = asRecord(value);
    return Object.keys(record).length > 0 && "value" in record ? record.value : value;
  });
  const pointerNames = ["left", "right", "low", "high", "mid", "index", "i", "j", "slow", "fast", "window_start", "window_end"];
  const pointers = pointerNames.flatMap((name) => {
    const value = step[name];
    return typeof value === "number" && Number.isInteger(value) ? [[name, value] as const] : [];
  });

  return (
    <div aria-label="Array and pointer visualization">
      {values.length > 0 ? (
        <div className="overflow-x-auto pb-2">
          <div className="flex min-w-max gap-2 px-1 pt-3">
            {values.map((value, index) => {
              const markers = pointers.filter(([, position]) => position === index).map(([name]) => name.replace("window_", ""));
              return (
                <div key={`${index}-${renderValue(value)}`}>
                  <Cell value={value} active={markers.length > 0} markers={markers} />
                  <div className="mt-1 text-center text-[10px] font-mono text-text-muted">[{index}]</div>
                </div>
              );
            })}
          </div>
        </div>
      ) : (
        <StructuredData value={step} title="Server-provided state" />
      )}
      {pointers.length > 0 && (
        <div className="mt-3 flex flex-wrap gap-2 text-xs text-text-muted">
          {pointers.map(([name, value]) => <span key={name} className="rounded-lg border border-border bg-surface px-2 py-1 font-mono">{name} = {value}</span>)}
        </div>
      )}
    </div>
  );
}

type TableData = { headers: string[]; rows: unknown[][] };

function toTableData(value: unknown, headers: unknown[] = []): TableData | null {
  const rows = asArray(value).filter((row) => Array.isArray(row) || (row && typeof row === "object"));
  if (rows.length === 0) return null;
  const headerNames = headers.map((header) => text(header, "Column"));
  if (rows.every((row) => !Array.isArray(row))) {
    const keys = Array.from(new Set(rows.flatMap((row) => Object.keys(asRecord(row))))).filter((key) => !isSensitiveKey(key));
    return { headers: keys, rows: rows.map((row) => keys.map((key) => asRecord(row)[key])) };
  }
  const width = Math.max(...rows.map((row) => asArray(row).length));
  return {
    headers: headerNames.length === width ? headerNames : Array.from({ length: width }, (_, index) => `Column ${index + 1}`),
    rows: rows.map((row) => asArray(row)),
  };
}

function DataTable({ data, title }: { data: TableData; title: string }) {
  const visible = data.rows
    .filter((row) => !isSensitiveKey(row[0]))
    .map((row) => row.map((value, index) => (isSensitiveKey(data.headers[index]) ? "[withheld]" : value)));
  return (
    <div className="overflow-hidden rounded-xl border border-border bg-surface">
      <div className="border-b border-border bg-surface-hover px-3 py-2 text-[10px] font-bold uppercase tracking-[0.14em] text-text-muted">{title}</div>
      <div className="overflow-x-auto">
        <table className="min-w-full border-collapse text-left text-xs">
          <thead><tr>{data.headers.map((header) => <th key={header} className="border-b border-border px-3 py-2 font-semibold text-text-muted">{header}</th>)}</tr></thead>
          <tbody>{visible.map((row, rowIndex) => <tr key={rowIndex} className="border-b border-border last:border-0">{row.map((value, index) => <td key={`${rowIndex}-${index}`} className="px-3 py-2 font-mono text-text">{renderValue(value)}</td>)}</tr>)}</tbody>
        </table>
      </div>
    </div>
  );
}

function FormulaView({ step }: { step: RecordValue }) {
  const rows = toTableData(step.rows, asArray(step.headers));
  const formula = text(step.formula, text(step.equation, text(step.expression, text(step.calculation))));
  return (
    <div aria-label="Formula and math visualization" className="space-y-3">
      {formula && <div className="rounded-xl border border-primary/20 bg-primary/5 px-4 py-3 font-mono text-sm text-text">{formula}</div>}
      {rows ? <DataTable data={rows} title="Values used in this step" /> : <StructuredData value={step} title="Values used in this step" />}
    </div>
  );
}

function SqlView({ step }: { step: RecordValue }) {
  const sources: Array<[string, unknown]> = [
    ["Left relation", step.left],
    ["Right relation", step.right],
    ["Rows at this stage", step.rows],
    ["Joined result", step.result],
    ["Matched pairs", step.pairs],
  ];
  const tables = sources.flatMap(([title, value]) => {
    const table = toTableData(value, title === "Rows at this stage" ? asArray(step.headers) : []);
    return table ? [{ title, table }] : [];
  });
  const match = typeof step.match === "boolean" ? step.match : null;
  return (
    <div aria-label="SQL table and join visualization" className="space-y-3">
      {match !== null && <div className={`rounded-xl border px-3 py-2 text-sm font-semibold ${match ? "border-subject-verbal/20 bg-subject-verbal/10 text-subject-verbal" : "border-border bg-surface text-text-muted"}`}>{match ? "Join keys match" : "Join keys do not match"}{typeof step.left_index === "number" && ` · left row ${step.left_index}`}{typeof step.right_index === "number" && ` · right row ${step.right_index}`}</div>}
      {tables.length > 0 ? tables.map(({ title, table }) => <DataTable key={title} data={table} title={title} />) : <StructuredData value={step} title="SQL step data" />}
    </div>
  );
}

type TimelineSegment = { label: string; start?: number; end?: number };

function timelineSegments(step: RecordValue): TimelineSegment[] {
  const direct = [step.timeline, step.schedule, step.segments, step.gantt].find((value) => asArray(value).length > 0);
  const directSegments = asArray(direct).flatMap((value) => {
    const record = asRecord(value);
    if (Object.keys(record).length > 0) {
      return [{ label: text(record.process, text(record.id, text(record.name, "Segment"))), start: typeof record.start === "number" ? record.start : undefined, end: typeof record.end === "number" ? record.end : undefined }];
    }
    const row = asArray(value);
    return row.length >= 3 ? [{ label: renderValue(row[0]), start: Number(row[1]), end: Number(row[2]) }] : [];
  });
  if (directSegments.length > 0) return directSegments;
  const headers = asArray(step.headers).map((header) => text(header).toLowerCase());
  const rows = asArray(step.rows);
  const processIndex = headers.findIndex((header) => /process|page|task/.test(header));
  const startIndex = headers.findIndex((header) => header === "start");
  const endIndex = headers.findIndex((header) => header === "end");
  if (processIndex >= 0 && startIndex >= 0 && endIndex >= 0) {
    return rows.flatMap((row) => {
      const values = asArray(row);
      return [{ label: renderValue(values[processIndex]), start: Number(values[startIndex]), end: Number(values[endIndex]) }];
    });
  }
  if (typeof step.start === "number" && typeof step.end === "number") {
    return [{ label: text(step.process, text(step.event, "CPU")), start: step.start, end: step.end }];
  }
  return [];
}

function OsView({ step }: { step: RecordValue }) {
  const segments = timelineSegments(step);
  const queue = asArray(step.queue);
  const remaining = safeEntries(step.remaining);
  return (
    <div aria-label="Operating system scheduling visualization" className="space-y-3">
      {segments.length > 0 && <div className="overflow-x-auto rounded-xl border border-border bg-surface p-3"><div className="flex min-w-[28rem] gap-1">{segments.map((segment, index) => { const duration = typeof segment.start === "number" && typeof segment.end === "number" ? Math.max(1, segment.end - segment.start) : 1; return <div key={`${segment.label}-${index}`} style={{ flexGrow: duration }} className="min-w-[4rem] rounded-lg border border-primary/15 bg-primary/10 px-2 py-2 text-center"><div className="truncate text-xs font-semibold text-text">{segment.label}</div><div className="mt-1 text-[10px] font-mono text-text-muted">{segment.start ?? "?"} → {segment.end ?? "?"}</div></div>; })}</div></div>}
      {queue.length > 0 && <div><div className="mb-2 text-[10px] font-bold uppercase tracking-[0.14em] text-text-muted">Ready queue</div><div className="flex flex-wrap gap-2">{queue.map((item, index) => <span key={`${renderValue(item)}-${index}`} className="rounded-lg border border-border bg-surface px-2.5 py-1.5 font-mono text-xs text-text">{renderValue(item)}</span>)}</div></div>}
      {remaining.length > 0 && <KeyValueGrid entries={remaining} title="Remaining work" />}
      {segments.length === 0 && queue.length === 0 && remaining.length === 0 && <StructuredData value={step} title="Scheduler state" />}
    </div>
  );
}

function NetworkView({ step }: { step: RecordValue }) {
  const path = [step.path, step.hops, step.route, step.flow].map(asArray).find((values) => values.length > 0) || [];
  const packetEntries = safeEntries(step).filter(([key]) => /source|destination|from|to|packet|payload|protocol|latency|hop|route|status/i.test(key));
  return (
    <div aria-label="Networking packet flow visualization" className="space-y-3">
      {path.length > 0 && <div className="flex min-w-max items-center gap-2 overflow-x-auto rounded-xl border border-border bg-surface p-4">{path.map((hop, index) => <span key={`${renderValue(hop)}-${index}`} className="flex items-center gap-2">{index > 0 && <ArrowRight size={15} className="text-primary" />}<span className="rounded-xl border border-primary/20 bg-primary/10 px-3 py-2 font-mono text-xs font-semibold text-text">{renderValue(hop)}</span></span>)}</div>}
      {packetEntries.length > 0 ? <KeyValueGrid entries={packetEntries} title="Packet state" /> : <StructuredData value={step} title="Network step data" />}
    </div>
  );
}

function GraphView({ step }: { step: RecordValue }) {
  const adjacency = asRecord(step.graph || step.adjacency);
  const visited = asArray(step.visited || step.discovered);
  const stack = asArray(step.stack || step.queue);
  const edges = Object.entries(adjacency).filter(([, value]) => Array.isArray(value));
  return (
    <div aria-label="Tree and graph traversal visualization" className="space-y-3">
      {typeof step.node !== "undefined" && <div className="rounded-xl border border-primary/20 bg-primary/5 px-3 py-2 text-sm text-text">Current node: <span className="font-mono font-semibold">{renderValue(step.node)}</span></div>}
      {edges.length > 0 && <div className="space-y-2 rounded-xl border border-border bg-surface p-3">{edges.map(([node, children]) => <div key={node} className="flex flex-wrap items-center gap-2 text-xs"><span className="min-w-10 rounded-lg bg-primary/10 px-2 py-1 text-center font-mono font-semibold text-text">{node}</span><ArrowRight size={14} className="text-primary" /><span className="flex flex-wrap gap-1.5">{asArray(children).map((child, index) => <span key={`${renderValue(child)}-${index}`} className="rounded-lg border border-border bg-surface-hover px-2 py-1 font-mono text-text">{renderValue(child)}</span>)}</span></div>)}</div>}
      {visited.length > 0 && <ChipGroup title="Visited / discovered" values={visited} tone="primary" />}
      {stack.length > 0 && <ChipGroup title="Active stack / queue" values={stack} />}
      {edges.length === 0 && visited.length === 0 && stack.length === 0 && <StructuredData value={step} title="Traversal state" />}
    </div>
  );
}

function ReasoningView({ step }: { step: RecordValue }) {
  const starKeys = ["situation", "task", "action", "result", "claim", "evidence", "support", "counterexample", "conclusion"];
  const starEntries = starKeys.flatMap((key) => step[key] === undefined || isSensitiveKey(key) ? [] : [[key, step[key]] as [string, unknown]]);
  const rows = toTableData(step.rows, asArray(step.headers));
  return (
    <div aria-label="Reasoning and verbal evidence map" className="space-y-3">
      {starEntries.length > 0 && <div className="grid gap-2 sm:grid-cols-2">{starEntries.map(([key, value]) => <div key={key} className="rounded-xl border border-border bg-surface p-3"><div className="text-[10px] font-bold uppercase tracking-[0.14em] text-text-muted">{key}</div><div className="mt-1 text-sm leading-6 text-text">{renderValue(value)}</div></div>)}</div>}
      {rows ? <DataTable data={rows} title="Evidence map" /> : starEntries.length === 0 && <StructuredData value={step} title="Reasoning evidence" />}
    </div>
  );
}

function KeyValueGrid({ entries, title }: { entries: Array<[string, unknown]>; title: string }) {
  return <div><div className="mb-2 text-[10px] font-bold uppercase tracking-[0.14em] text-text-muted">{title}</div><div className="grid gap-2 sm:grid-cols-2">{entries.map(([key, value]) => <div key={key} className="rounded-xl border border-border bg-surface p-3"><div className="text-[10px] font-mono uppercase tracking-[0.14em] text-text-muted">{key}</div><div className="mt-1 break-words font-mono text-sm text-text">{renderValue(value)}</div></div>)}</div></div>;
}

function ChipGroup({ title, values, tone = "default" }: { title: string; values: unknown[]; tone?: "default" | "primary" }) {
  return <div><div className="mb-2 text-[10px] font-bold uppercase tracking-[0.14em] text-text-muted">{title}</div><div className="flex flex-wrap gap-2">{values.map((value, index) => <span key={`${renderValue(value)}-${index}`} className={`rounded-lg border px-2.5 py-1.5 font-mono text-xs ${tone === "primary" ? "border-primary/20 bg-primary/10 text-text" : "border-border bg-surface text-text"}`}>{renderValue(value)}</span>)}</div></div>;
}

function StructuredData({ value, title }: { value: unknown; title: string }) {
  const entries = safeEntries(value).filter(([key, entry]) => entry !== undefined && typeof entry !== "function");
  return entries.length > 0 ? <KeyValueGrid entries={entries} title={title} /> : <div className="rounded-xl border border-dashed border-border bg-surface p-4 text-sm text-text-muted">No additional state was released for this step.</div>;
}

function ConceptualCheckpoint({
  checkpoint,
  checkpointKey,
}: {
  checkpoint: RecordValue;
  checkpointKey: string;
}) {
  const prompt = text(checkpoint.prompt);
  const choices = asArray(checkpoint.choices)
    .map((choice) => text(choice))
    .filter(Boolean)
    .slice(0, 6);
  const [draft, setDraft] = useState("");
  const [saved, setSaved] = useState("");

  if (!prompt) return null;

  const savePrediction = () => {
    const prediction = draft.trim();
    if (prediction) setSaved(prediction);
  };

  const clearPrediction = () => {
    setDraft("");
    setSaved("");
  };

  return (
    <div className="relative z-10 mt-3 rounded-xl border border-primary/20 bg-primary/5 px-3 py-3" role="group" aria-labelledby={`${checkpointKey}-title`}>
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <div id={`${checkpointKey}-title`} className="text-[10px] font-bold uppercase tracking-[0.14em] text-primary">Predict before advancing</div>
          <p className="mt-1 text-sm leading-5 text-text">{prompt}</p>
        </div>
        <span className="rounded-full border border-primary/20 bg-surface/70 px-2 py-1 text-[10px] font-semibold uppercase tracking-[0.12em] text-primary">Private learning prompt</span>
      </div>
      {choices.length > 0 && (
        <div className="mt-3" role="radiogroup" aria-label="Prediction choices">
          <div className="mb-2 text-[11px] font-medium text-text-muted">Choose a direction, then save it privately.</div>
          <div className="grid gap-2 sm:grid-cols-2">
            {choices.map((choice) => (
              <label key={choice} className={`flex cursor-pointer items-start gap-2 rounded-lg border px-3 py-2 text-sm transition-colors ${draft === choice ? "border-primary bg-primary/10 text-text" : "border-border bg-surface text-text-muted hover:border-primary/40"}`}>
                <input
                  type="radio"
                  name={`${checkpointKey}-choice`}
                  value={choice}
                  checked={draft === choice}
                  onChange={() => setDraft(choice)}
                  className="mt-0.5 accent-primary"
                />
                <span>{choice}</span>
              </label>
            ))}
          </div>
        </div>
      )}
      <label className="mt-3 block text-[11px] font-medium text-text-muted" htmlFor={`${checkpointKey}-input`}>
        {choices.length > 0 ? "Or write your own prediction" : "Write your prediction"}
      </label>
      <textarea
        id={`${checkpointKey}-input`}
        value={draft}
        onChange={(event) => setDraft(event.target.value)}
        rows={2}
        maxLength={500}
        placeholder="What do you expect to happen, and why?"
        className="mt-1 w-full resize-y rounded-lg border border-border bg-surface px-3 py-2 text-sm leading-5 text-text outline-none transition focus:border-primary focus:ring-2 focus:ring-primary/20"
        aria-describedby={`${checkpointKey}-boundary`}
      />
      <div className="mt-2 flex flex-wrap items-center gap-2">
        <button
          type="button"
          onClick={savePrediction}
          disabled={!draft.trim()}
          className="rounded-lg bg-primary px-3 py-2 text-xs font-semibold text-primary-text transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-45"
        >
          Save prediction
        </button>
        <button
          type="button"
          onClick={clearPrediction}
          disabled={!draft && !saved}
          className="rounded-lg border border-border bg-surface px-3 py-2 text-xs font-semibold text-text-muted transition hover:border-primary/40 hover:text-text disabled:cursor-not-allowed disabled:opacity-45"
        >
          Clear
        </button>
        {saved && <span className="text-xs font-medium text-primary" role="status">Saved privately in this visual step.</span>}
      </div>
      <p id={`${checkpointKey}-boundary`} className="mt-2 text-[11px] leading-4 text-text-muted">
        This checkpoint is a learning prompt, not an answer check or runtime execution. Your note stays in this component only: it is not answer validation, not sent to the server, and does not change mastery.
      </p>
    </div>
  );
}

type ExperienceKind = "array" | "formula" | "sql" | "os" | "network" | "graph" | "reasoning";

const SCENE_STATIONS: Record<ExperienceKind, string[]> = {
  array: ["Input region", "Invariant", "Pointer move", "Boundary proof"],
  formula: ["Quantity map", "Formula choice", "Ordered calculation", "Sanity check"],
  sql: ["Relations", "Selection", "Join cardinality", "Projection"],
  os: ["Ready queue", "Dispatch", "Time slice", "Schedule metric"],
  network: ["Payload", "Segmentation", "Route", "Delivery"],
  graph: ["Known nodes", "Frontier", "Visited set", "Termination"],
  reasoning: ["Claim", "Evidence", "Eliminate", "Verify"],
};

const SCENE_GLYPHS: Record<ExperienceKind, string> = {
  array: "▦",
  formula: "∑",
  sql: "⊞",
  os: "◷",
  network: "⇢",
  graph: "●",
  reasoning: "✦",
};

function ConceptScaffold({
  kind,
  step,
  stepIndex,
  stepCount,
  questionContext,
  context,
  storySteps,
}: {
  kind: ExperienceKind;
  step: RecordValue;
  stepIndex: number;
  stepCount: number;
  questionContext?: string;
  context: RecordValue;
  storySteps: RecordValue[];
}) {
  const contextualStations = storySteps
    .map((storyStep) => text(storyStep.focus, text(storyStep.kind)))
    .filter(Boolean)
    .filter((station, index, values) => values.indexOf(station) === index);
  const stations = contextualStations.length >= 2 ? contextualStations : SCENE_STATIONS[kind];
  const activeIndex = Math.min(stepIndex, stations.length - 1);
  const activeLabel = stations[activeIndex] || stations[0];
  const focus = text(step.focus, text(step.kind, activeLabel));
  const contextEntries = safeEntries(context).filter(([key]) => key !== "source").slice(0, 2);

  return (
    <div
      className={`visual-scene visual-scene-${kind}`}
      aria-label={`${humanize(kind)} concept animation`}
      role="region"
    >
      <div className="visual-scene-glow" aria-hidden="true" />
      <div className="relative z-10 flex items-center justify-between gap-3">
        <div>
          <div className="text-[10px] font-bold uppercase tracking-[0.18em] text-primary">Concept storyboard</div>
          <p className="mt-1 text-sm font-semibold text-text">Follow the {humanize(kind)} lens</p>
        </div>
        <span className="visual-scene-glyph" aria-hidden="true">{SCENE_GLYPHS[kind]}</span>
      </div>
      <div className="relative z-10 mt-6 grid grid-cols-2 gap-3 md:grid-cols-4">
        {stations.map((station, index) => {
          const active = index === activeIndex;
          const complete = index < activeIndex;
          return (
            <motion.div
              key={station}
              className={`visual-scene-station ${active ? "visual-scene-station-active" : ""} ${complete ? "visual-scene-station-complete" : ""}`}
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0, scale: active ? 1.02 : 1 }}
              transition={{ delay: index * 0.06, duration: 0.28, ease: "easeOut" }}
            >
              <span className="visual-scene-station-index">{String(index + 1).padStart(2, "0")}</span>
              <span className="mt-3 block text-xs font-semibold leading-5 text-text">{station}</span>
              <span className="mt-1 block text-[10px] uppercase tracking-[0.12em] text-text-muted">{index === activeIndex ? "Now" : complete ? "Passed" : "Next"}</span>
            </motion.div>
          );
        })}
      </div>
      <div className="relative z-10 mt-5 rounded-xl border border-primary/15 bg-surface/70 px-3 py-3">
        <div className="flex items-center justify-between gap-3 text-[10px] font-bold uppercase tracking-[0.14em] text-text-muted">
          <span>Current lens</span>
          <span className="tabular-nums">{stepIndex + 1} / {stepCount}</span>
        </div>
        <div className="mt-2 flex items-center gap-2">
          <span className="h-2 w-2 shrink-0 rounded-full bg-primary shadow-[0_0_12px_rgba(99,102,241,0.8)]" />
          <span className="text-sm font-semibold text-text">{activeLabel}</span>
        </div>
        <p className="mt-2 text-xs leading-5 text-text-muted">{focus}</p>
      </div>
      {(questionContext || contextEntries.length > 0) && (
        <div className="relative z-10 mt-3 grid gap-3 md:grid-cols-[1.35fr_1fr]">
          {questionContext && <div className="rounded-xl border border-border bg-surface/70 px-3 py-3"><div className="text-[10px] font-bold uppercase tracking-[0.14em] text-text-muted">Question anchor</div><p className="mt-1 line-clamp-3 text-xs leading-5 text-text">{questionContext}</p></div>}
          {contextEntries.length > 0 && <div className="rounded-xl border border-border bg-surface/70 px-3 py-3"><div className="text-[10px] font-bold uppercase tracking-[0.14em] text-text-muted">Visible context</div><div className="mt-1 space-y-1">{contextEntries.map(([key, value]) => <div key={key} className="flex items-start justify-between gap-2 text-xs"><span className="font-mono text-text-muted">{key}</span><span className="max-w-[70%] break-words text-right font-mono text-text">{renderValue(value)}</span></div>)}</div></div>}
        </div>
      )}
    </div>
  );
}

function experienceKind(visualization: QuestionVisualizationResponse, step: RecordValue): ExperienceKind {
  const signature = [visualization.canonical_topic, visualization.algorithm, visualization.engine, visualization.provenance.trace_kind, step.event, step.action, step.message].join(" ").toLowerCase();
  if (/sql|query|join|database|dbms|relational/.test(signature)) return "sql";
  if (/os\.|operating|schedule|cpu|process|fifo|round[_ -]?robin|memory|page replacement/.test(signature)) return "os";
  if (/network|packet|ipv4|subnet|latency|tcp|route/.test(signature)) return "network";
  if (/tree|graph|bfs|dfs|trie|mst|node|edge|traversal/.test(signature)) return "graph";
  if (/verbal|reasoning|logic|syllogism|grammar|star|evidence|claim|counterexample|git\./.test(signature)) return "reasoning";
  if (/math|quant|percent|ratio|probability|interest|profit|average|formula|arithmetic|combinatoric/.test(signature)) return "formula";
  return "array";
}

export default function QuestionExperienceStage({ visualization, step, stepIndex, questionContext }: QuestionExperienceStageProps) {
  const reduced = useReducedMotion();
  const kind = experienceKind(visualization, step);
  const title = {
    array: "Array and pointer state",
    formula: "Formula and calculation state",
    sql: "Relations and query state",
    os: "Scheduler timeline",
    network: "Packet flow",
    graph: "Traversal state",
    reasoning: "Evidence map",
  }[kind];
  const Icon = { array: GitBranch, formula: Calculator, sql: Table2, os: Clock3, network: Network, graph: GitBranch, reasoning: Database }[kind];

  const evidenceMode = getVisualizationEvidenceMode(visualization);
  const checkpointPrompts = asArray(visualization.interaction?.checkpoint_prompts);
  const checkpoint = asRecord(checkpointPrompts[Math.min(stepIndex, Math.max(0, checkpointPrompts.length - 1))]);

  return (
    <section className="question-visual-stage rounded-2xl border border-border bg-surface p-4 sm:p-5" aria-label={`${title}, step ${stepIndex + 1}`}>
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-[0.14em] text-text-muted"><Icon size={15} className="text-primary" /> {title}</div>
        <div className="flex flex-wrap items-center justify-end gap-2">
          <span className={`question-visual-mode question-visual-mode-${evidenceMode}`}>
            {evidenceMode === "runtime" ? "Runtime" : evidenceMode === "conceptual" ? "Conceptual" : "Static"}
          </span>
          <span className="rounded-full border border-border bg-surface-hover px-2 py-1 text-[10px] font-mono uppercase tracking-[0.12em] text-text-muted">{humanize(visualization.canonical_topic)}</span>
        </div>
      </div>
      <AnimatePresence mode="wait" initial={false}>
        <motion.div
          key={`${visualization.canonical_topic}-${stepIndex}`}
          initial={reduced ? false : { opacity: 0, x: 18, filter: "blur(3px)" }}
          animate={{ opacity: 1, x: 0, filter: "blur(0px)" }}
          exit={reduced ? undefined : { opacity: 0, x: -12 }}
          transition={{ duration: reduced ? 0 : 0.3, ease: "easeOut" }}
          aria-live="polite"
        >
          <StepNarrative step={step} stepIndex={stepIndex} />
          {evidenceMode === "conceptual" ? <ConceptScaffold kind={kind} step={step} stepIndex={stepIndex} stepCount={visualization.steps.length} questionContext={questionContext} context={asRecord(visualization.inputs)} storySteps={visualization.steps.map(asRecord)} /> : <>
            {kind === "array" && <ArrayPointerView step={step} />}
            {kind === "formula" && <FormulaView step={step} />}
            {kind === "sql" && <SqlView step={step} />}
            {kind === "os" && <OsView step={step} />}
            {kind === "network" && <NetworkView step={step} />}
            {kind === "graph" && <GraphView step={step} />}
            {kind === "reasoning" && <ReasoningView step={step} />}
          </>}
        </motion.div>
      </AnimatePresence>
      <EvidenceBoundary visualization={visualization} />
      {evidenceMode === "conceptual" && text(checkpoint.prompt) && (
        <ConceptualCheckpoint
          key={`${visualization.canonical_topic}-${visualization.algorithm}-${stepIndex}-${text(checkpoint.prompt)}-${questionContext || ""}`}
          checkpoint={checkpoint}
          checkpointKey={`conceptual-${visualization.canonical_topic}-${stepIndex}`}
        />
      )}
    </section>
  );
}

