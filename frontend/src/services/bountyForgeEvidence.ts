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
  cacheHit?: boolean;
  workerFailure?: boolean;
  unsupportedConstruct?: boolean;
};

type PendingEvidence = {
  schema: typeof BOUNTYFORGE_EVIDENCE_SCHEMA;
  key: string;
  properties: Record<string, string | number | boolean>;
  queuedAt: number;
};

const memoryQueue = new Map<string, PendingEvidence>();
let flushPromise: Promise<number> | null = null;

function stableEventId(input: BountyForgeEvidenceInput): string {
  if (input.eventId) return input.eventId;
  // A run id is already unique for a compiler capture. Keeping the derived key
  // stable makes a retry of the same capture idempotent even if the caller
  // reconstructs the input after a navigation.
  const seed = `${input.runId}|${input.language}|${input.engine}|${input.evidence}`;
  let hash = 2166136261;
  for (let index = 0; index < seed.length; index += 1) {
    hash ^= seed.charCodeAt(index);
    hash = Math.imul(hash, 16777619);
  }
  return `bf-${(hash >>> 0).toString(16).padStart(8, "0")}`;
}

function boundedInteger(value: number, maximum: number): number {
  return Math.max(0, Math.min(maximum, Math.round(Number.isFinite(value) ? value : 0)));
}

function toProperties(input: BountyForgeEvidenceInput): Record<string, string | number | boolean> {
  const properties: Record<string, string | number | boolean> = {
    schema: BOUNTYFORGE_EVIDENCE_SCHEMA,
    event_id: stableEventId(input),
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
  if (input.cacheHit !== undefined) properties.cache_hit = Boolean(input.cacheHit);
  if (input.workerFailure !== undefined) properties.worker_failure = Boolean(input.workerFailure);
  if (input.unsupportedConstruct !== undefined) properties.unsupported_construct = Boolean(input.unsupportedConstruct);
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
    const transaction = db.transaction(STORE, "readwrite");
    const store = transaction.objectStore(STORE);
    const request = store.put(item);
    request.onsuccess = () => {
      const all = store.getAll();
      all.onsuccess = () => {
        const records = (all.result as PendingEvidence[]).sort((left, right) => left.queuedAt - right.queuedAt);
        records.slice(0, Math.max(0, records.length - MAX_PENDING)).forEach((record) => store.delete(record.key));
      };
    };
    transaction.oncomplete = () => resolve();
    transaction.onerror = () => resolve();
    transaction.onabort = () => resolve();
  });
}

async function pendingEvidence(): Promise<PendingEvidence[]> {
  const db = await openDatabase();
  if (!db) return [...memoryQueue.values()].sort((left, right) => left.queuedAt - right.queuedAt).slice(0, MAX_PENDING);
  return new Promise((resolve) => {
    const request = db.transaction(STORE, "readonly").objectStore(STORE).getAll();
    request.onsuccess = () => {
      const byKey = new Map<string, PendingEvidence>();
      for (const item of request.result as PendingEvidence[]) byKey.set(item.key, item);
      for (const item of memoryQueue.values()) byKey.set(item.key, item);
      resolve([...byKey.values()].sort((left, right) => left.queuedAt - right.queuedAt).slice(0, MAX_PENDING));
    };
    request.onerror = () => resolve([...memoryQueue.values()].sort((left, right) => left.queuedAt - right.queuedAt));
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

function isOffline(): boolean {
  return typeof navigator !== "undefined" && navigator.onLine === false;
}

function flushQueueOnce(): Promise<number> {
  if (flushPromise) return flushPromise;
  flushPromise = (async () => {
    if (isOffline()) return 0;
    let delivered = 0;
    for (const item of await pendingEvidence()) {
      let response: unknown;
      try {
        response = await analyticsApi.track("compiler_visual_evidence", item.properties);
      } catch {
        response = null;
      }
      if (response === null || response === undefined) break;
      await removePending(item);
      if (!(typeof response === "object" && (response as { accepted?: boolean }).accepted === false)) delivered += 1;
    }
    return delivered;
  })().finally(() => { flushPromise = null; });
  return flushPromise;
}

export function flushBountyForgeEvidenceQueue(): Promise<number> {
  return flushQueueOnce();
}

export async function recordBountyForgeEvidence(input: BountyForgeEvidenceInput): Promise<"delivered" | "queued" | "skipped"> {
  const properties = toProperties(input);
  if (isOffline()) {
    await queueEvidence(properties);
    return "queued";
  }
  let response: unknown;
  try {
    response = await analyticsApi.track("compiler_visual_evidence", properties);
  } catch {
    response = null;
  }
  if (response && typeof response === "object" && (response as { accepted?: boolean }).accepted === false) return "skipped";
  if (response !== null && response !== undefined) return "delivered";
  await queueEvidence(properties);
  return "queued";
}

if (typeof window !== "undefined") {
  window.addEventListener("online", () => { void flushBountyForgeEvidenceQueue(); });
  document.addEventListener("visibilitychange", () => {
    if (!document.hidden) void flushBountyForgeEvidenceQueue();
  });
}
