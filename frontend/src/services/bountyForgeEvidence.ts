import analyticsApi from "./api/analytics";
import type { VisualEvidence, VisualLanguage } from "./compilerVisualization";

/**
 * Metrics-only evidence bridge for BountyForge.
 *
 * This module intentionally has no source, stdin or stdout fields. It records
 * what kind of evidence was produced and how large it was, so the learning
 * loop can measure real usage without turning telemetry into a code store.
 */
export const BOUNTYFORGE_EVIDENCE_SCHEMA = "bountyforge-evidence-v1";
const DB_NAME = "bountycode-bountyforge-evidence";
const STORE = "pending-evidence";
const MAX_PENDING = 64;

export type BountyForgeEvidenceInput = {
  eventId?: string;
  runId: string;
  language: VisualLanguage;
  engine: "quick" | "full" | "static";
  evidence: VisualEvidence;
  eventCount: number;
  complete: boolean;
  truncated: boolean;
  analysisMs?: number;
  executionMs?: number;
  assistedCorrection?: boolean;
  independentCorrection?: boolean;
  hintUsed?: boolean;
};

type PendingEvidence = {
  schema: typeof BOUNTYFORGE_EVIDENCE_SCHEMA;
  key: string;
  properties: Record<string, string | number | boolean>;
  queuedAt: number;
};

const memoryQueue = new Map<string, PendingEvidence>();

function eventId(): string {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") return crypto.randomUUID();
  return `bf-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;
}

function boundedInteger(value: number, maximum: number): number {
  return Math.max(0, Math.min(maximum, Math.round(Number.isFinite(value) ? value : 0)));
}

function toProperties(input: BountyForgeEvidenceInput): Record<string, string | number | boolean> {
  const properties: Record<string, string | number | boolean> = {
    schema: BOUNTYFORGE_EVIDENCE_SCHEMA,
    event_id: input.eventId || eventId(),
    run_id: input.runId.slice(0, 120),
    language: input.language,
    engine: input.engine,
    evidence: input.evidence,
    event_count: boundedInteger(input.eventCount, 256),
    complete: Boolean(input.complete),
    truncated: Boolean(input.truncated),
  };
  if (input.analysisMs !== undefined) properties.analysis_ms = boundedInteger(input.analysisMs, 60_000);
  if (input.executionMs !== undefined) properties.execution_ms = boundedInteger(input.executionMs, 60_000);
  if (input.assistedCorrection !== undefined) properties.assisted_correction = Boolean(input.assistedCorrection);
  if (input.independentCorrection !== undefined) properties.independent_correction = Boolean(input.independentCorrection);
  if (input.hintUsed !== undefined) properties.hint_used = Boolean(input.hintUsed);
  return properties;
}

function openDatabase(): Promise<IDBDatabase | null> {
  if (typeof indexedDB === "undefined") return Promise.resolve(null);
  return new Promise((resolve) => {
    const request = indexedDB.open(DB_NAME, 1);
    request.onupgradeneeded = () => {
      if (!request.result.objectStoreNames.contains(STORE)) request.result.createObjectStore(STORE, { keyPath: "key" });
    };
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => resolve(null);
  });
}

async function queueEvidence(properties: Record<string, string | number | boolean>): Promise<void> {
  const key = String(properties.event_id);
  const item: PendingEvidence = { schema: BOUNTYFORGE_EVIDENCE_SCHEMA, key, properties, queuedAt: Date.now() };
  memoryQueue.set(key, item);
  while (memoryQueue.size > MAX_PENDING) memoryQueue.delete(memoryQueue.keys().next().value as string);
  const db = await openDatabase();
  if (!db) return;
  await new Promise<void>((resolve) => {
    const request = db.transaction(STORE, "readwrite").objectStore(STORE).put(item);
    request.onsuccess = () => resolve();
    request.onerror = () => resolve();
  });
}

async function pendingEvidence(): Promise<PendingEvidence[]> {
  const db = await openDatabase();
  if (!db) return [...memoryQueue.values()];
  return new Promise((resolve) => {
    const request = db.transaction(STORE, "readonly").objectStore(STORE).getAll();
    request.onsuccess = () => resolve((request.result as PendingEvidence[]).slice(0, MAX_PENDING));
    request.onerror = () => resolve([...memoryQueue.values()]);
  });
}

async function removePending(item: PendingEvidence): Promise<void> {
  memoryQueue.delete(item.key);
  const db = await openDatabase();
  if (!db) return;
  await new Promise<void>((resolve) => {
    const request = db.transaction(STORE, "readwrite").objectStore(STORE).delete(item.key);
    request.onsuccess = () => resolve();
    request.onerror = () => resolve();
  });
}

export async function flushBountyForgeEvidenceQueue(): Promise<number> {
  let delivered = 0;
  for (const item of await pendingEvidence()) {
    const response = await analyticsApi.track("compiler_visual_evidence", item.properties);
    if (response === null || response === undefined) break;
    await removePending(item);
    delivered += 1;
  }
  return delivered;
}

export async function recordBountyForgeEvidence(input: BountyForgeEvidenceInput): Promise<"delivered" | "queued" | "skipped"> {
  const properties = toProperties(input);
  const response = await analyticsApi.track("compiler_visual_evidence", properties);
  if (response && typeof response === "object" && (response as { accepted?: boolean }).accepted === false) return "skipped";
  if (response !== null && response !== undefined) return "delivered";
  await queueEvidence(properties);
  return "queued";
}

if (typeof window !== "undefined") {
  window.addEventListener("online", () => { void flushBountyForgeEvidenceQueue(); });
}
