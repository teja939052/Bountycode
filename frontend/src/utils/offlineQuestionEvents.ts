/**
 * Durable queue for consented question/learning events.
 *
 * This is an event transport adapter, not a progress store.  It never writes
 * solved state, scores, mastery, XP, streaks, or server results to the
 * browser.  The server grades and persists the event; an acknowledgement (or
 * an idempotent replay acknowledgement) is the only thing that removes it.
 */

export const QUESTION_EVENT_DB_NAME = "bountycode-question-events";
export const QUESTION_EVENT_DB_VERSION = 1;
export const QUESTION_EVENT_STORE_NAME = "events";
export const MAX_OFFLINE_QUESTION_EVENTS = 200;
export const MAX_OFFLINE_QUESTION_EVENT_BYTES = 32 * 1024;
export const MAX_OFFLINE_EVENT_ATTEMPTS = 8;
export const MAX_BACKOFF_MS = 5 * 60 * 1000;

type EventKind = "question" | "learning";
type QueueStatus = "pending" | "retrying" | "quarantined";

export interface OfflineQuestionEventInput {
  kind: EventKind;
  eventType: string;
  questionId?: string;
  occurredAt?: string;
  payload?: Record<string, unknown>;
  idempotencyKey?: string;
  analyticsConsent: "granted" | "denied";
}

export interface QueuedQuestionEvent {
  id: string;
  owner: string;
  kind: EventKind;
  eventType: string;
  questionId?: string;
  occurredAt: string;
  payload: Record<string, unknown>;
  idempotencyKey: string;
  analyticsConsent: "granted";
  createdAt: number;
  updatedAt: number;
  attempts: number;
  nextAttemptAt: number;
  status: QueueStatus;
  lastError?: { status?: number; message: string };
}

export interface QuestionEventServerEnvelope {
  event_type: string;
  kind: EventKind;
  question_id?: string;
  occurred_at: string;
  payload: Record<string, unknown>;
  idempotency_key: string;
  analytics_consent: "granted";
}

export interface QuestionEventSendResponse {
  accepted?: boolean;
  recorded?: boolean;
  deduplicated?: boolean;
  retryable?: boolean;
  status?: number;
  conflict?: unknown;
  message?: string;
}

export interface QuestionEventStore {
  list(owner: string): Promise<QueuedQuestionEvent[]>;
  put(item: QueuedQuestionEvent): Promise<void>;
  remove(id: string): Promise<void>;
}

export interface QuestionEventQueueState {
  total: number;
  pending: number;
  retrying: number;
  quarantined: number;
  nextRetryAt: number | null;
  capacity: number;
  capacityRemaining: number;
}

export interface QuestionEventFlushReport {
  acknowledged: number;
  retried: number;
  quarantined: number;
  skipped: number;
  remaining: number;
}

const AUTHORITY_FIELDS = new Set([
  "passed",
  "score",
  "mastery",
  "mastery_before",
  "mastery_after",
  "xp",
  "coins",
  "stars",
  "streak",
  "level",
  "result",
  "server_result",
  "serverResult",
  "correct",
  "attempt_outcome",
  "attemptOutcome",
  "progress",
]);

const validOwner = (owner: string) => typeof owner === "string" && owner.trim().length > 0 && owner.length <= 200;
const validEventType = (eventType: string) => /^[a-z0-9][a-z0-9_.:-]{0,99}$/i.test(eventType);
const makeDefaultId = () => globalThis.crypto?.randomUUID?.() || `${Date.now()}-${Math.random().toString(16).slice(2)}`;

function containsAuthorityField(value: unknown): string | null {
  if (!value || typeof value !== "object") return null;
  if (Array.isArray(value)) {
    for (const item of value) {
      const found = containsAuthorityField(item);
      if (found) return found;
    }
    return null;
  }
  for (const [key, nested] of Object.entries(value)) {
    if (AUTHORITY_FIELDS.has(key)) return key;
    const found = containsAuthorityField(nested);
    if (found) return found;
  }
  return null;
}

function assertSafeInput(owner: string, input: OfflineQuestionEventInput) {
  if (!validOwner(owner)) throw new Error("An account owner is required for offline question events");
  if (input.analyticsConsent !== "granted") {
    throw new Error("Analytics consent is required before queueing a question event");
  }
  if (input.kind !== "question" && input.kind !== "learning") throw new Error("Unsupported offline event kind");
  if (!validEventType(input.eventType)) throw new Error("Invalid offline question event type");
  if (input.questionId !== undefined && (!input.questionId.trim() || input.questionId.length > 255)) {
    throw new Error("Invalid offline question identity");
  }
  if (input.idempotencyKey !== undefined && (!input.idempotencyKey.trim() || input.idempotencyKey.length > 255)) {
    throw new Error("Invalid offline idempotency key");
  }
  const payload = input.payload || {};
  const authorityField = containsAuthorityField(payload);
  if (authorityField) {
    throw new Error(`Server-authoritative field is not allowed in offline events: ${authorityField}`);
  }
  const bytes = new TextEncoder().encode(JSON.stringify(payload)).byteLength;
  if (bytes > MAX_OFFLINE_QUESTION_EVENT_BYTES) throw new Error("Offline question event is too large");
}

function browserQuestionEventStore(): QuestionEventStore | null {
  if (typeof indexedDB === "undefined") return null;
  let opening: Promise<IDBDatabase> | null = null;
  const open = () => {
    if (opening) return opening;
    opening = new Promise<IDBDatabase>((resolve, reject) => {
      const request = indexedDB.open(QUESTION_EVENT_DB_NAME, QUESTION_EVENT_DB_VERSION);
      request.onupgradeneeded = () => {
        const db = request.result;
        if (!db.objectStoreNames.contains(QUESTION_EVENT_STORE_NAME)) {
          const store = db.createObjectStore(QUESTION_EVENT_STORE_NAME, { keyPath: "id" });
          store.createIndex("owner", "owner", { unique: false });
          store.createIndex("ownerCreatedAt", ["owner", "createdAt"], { unique: false });
        }
      };
      request.onsuccess = () => {
        request.result.onversionchange = () => request.result.close();
        resolve(request.result);
      };
      request.onerror = () => reject(request.error || new Error("Offline question queue unavailable"));
    }).catch((error) => {
      opening = null;
      throw error;
    });
    return opening;
  };
  const run = <T>(mode: IDBTransactionMode, operation: (store: IDBObjectStore) => IDBRequest<T>) =>
    open().then(
      (db) =>
        new Promise<T>((resolve, reject) => {
          const transaction = db.transaction(QUESTION_EVENT_STORE_NAME, mode);
          let result: T;
          const request = operation(transaction.objectStore(QUESTION_EVENT_STORE_NAME));
          request.onsuccess = () => { result = request.result; };
          request.onerror = () => reject(request.error || new Error("Offline question queue operation failed"));
          transaction.onabort = () => reject(transaction.error || new Error("Offline question queue transaction aborted"));
          transaction.onerror = () => reject(transaction.error || new Error("Offline question queue transaction failed"));
          transaction.oncomplete = () => resolve(result);
        }),
    );
  return {
    list: async (owner) => {
      const rows = await run<QueuedQuestionEvent[]>("readonly", (store) => store.index("owner").getAll(owner));
      return rows.sort((a, b) => a.createdAt - b.createdAt);
    },
    put: async (item) => { await run("readwrite", (store) => store.put(item)); },
    remove: async (id) => { await run("readwrite", (store) => store.delete(id)); },
  };
}

function memoryQuestionEventStore(): QuestionEventStore {
  const rows = new Map<string, QueuedQuestionEvent>();
  return {
    list: async (owner) => [...rows.values()].filter((row) => row.owner === owner).sort((a, b) => a.createdAt - b.createdAt),
    put: async (item) => { rows.set(item.id, item); },
    remove: async (id) => { rows.delete(id); },
  };
}

function backoff(attempts: number) {
  return Math.min(MAX_BACKOFF_MS, 1000 * 2 ** Math.max(0, attempts - 1));
}

function responseStatus(errorOrResponse: unknown): number | undefined {
  if (!errorOrResponse || typeof errorOrResponse !== "object") return undefined;
  const value = (errorOrResponse as { status?: unknown }).status;
  return typeof value === "number" ? value : undefined;
}

function responseMessage(errorOrResponse: unknown) {
  if (errorOrResponse instanceof Error) return errorOrResponse.message;
  if (errorOrResponse && typeof errorOrResponse === "object" && typeof (errorOrResponse as { message?: unknown }).message === "string") {
    return (errorOrResponse as { message: string }).message;
  }
  return "Offline question event delivery failed";
}

function isRetryable(status: number | undefined, response?: QuestionEventSendResponse) {
  if (response?.retryable !== undefined) return response.retryable;
  return status === undefined || status === 408 || status === 425 || status === 429 || status >= 500;
}

function acknowledged(response: QuestionEventSendResponse) {
  return response.accepted === true || response.recorded === true || response.deduplicated === true;
}

export function createOfflineQuestionEventQueue({
  store = browserQuestionEventStore(),
  now = () => Date.now(),
  makeId = makeDefaultId,
  maxEvents = MAX_OFFLINE_QUESTION_EVENTS,
  maxAttempts = MAX_OFFLINE_EVENT_ATTEMPTS,
}: {
  store?: QuestionEventStore | null;
  now?: () => number;
  makeId?: () => string;
  maxEvents?: number;
  maxAttempts?: number;
} = {}) {
  const storage = store || memoryQuestionEventStore();
  const activeFlushes = new Map<string, Promise<QuestionEventFlushReport>>();

  const list = async (owner: string) => {
    if (!validOwner(owner)) return [] as QueuedQuestionEvent[];
    return storage.list(owner);
  };

  const getState = async (owner: string): Promise<QuestionEventQueueState> => {
    const rows = await list(owner);
    const pending = rows.filter((row) => row.status === "pending").length;
    const retrying = rows.filter((row) => row.status === "retrying").length;
    const quarantined = rows.filter((row) => row.status === "quarantined").length;
    const nextRetryAt = rows
      .filter((row) => row.status !== "quarantined" && row.nextAttemptAt > now())
      .map((row) => row.nextAttemptAt)
      .sort((a, b) => a - b)[0] || null;
    return {
      total: rows.length,
      pending,
      retrying,
      quarantined,
      nextRetryAt,
      capacity: maxEvents,
      capacityRemaining: Math.max(0, maxEvents - rows.length),
    };
  };

  const enqueue = async (owner: string, input: OfflineQuestionEventInput) => {
    assertSafeInput(owner, input);
    const rows = await list(owner);
    if (rows.length >= maxEvents) throw new Error("Offline question event queue is full; no pending event was discarded");
    const id = makeId();
    const timestamp = now();
    const item: QueuedQuestionEvent = {
      id,
      owner: owner.trim(),
      kind: input.kind,
      eventType: input.eventType,
      ...(input.questionId ? { questionId: input.questionId.trim() } : {}),
      occurredAt: input.occurredAt || new Date(timestamp).toISOString(),
      payload: { ...(input.payload || {}) },
      idempotencyKey: input.idempotencyKey?.trim() || `offline-question:${id}`,
      analyticsConsent: "granted",
      createdAt: timestamp,
      updatedAt: timestamp,
      attempts: 0,
      nextAttemptAt: timestamp,
      status: "pending",
    };
    await storage.put(item);
    return item;
  };

  const remove = async (owner: string, id: string) => {
    const item = (await list(owner)).find((row) => row.id === id);
    if (!item) throw new Error("Offline question event not found for this owner");
    await storage.remove(id);
  };

  const retry = async (owner: string, id: string) => {
    const item = (await list(owner)).find((row) => row.id === id);
    if (!item) throw new Error("Offline question event not found for this owner");
    item.status = "pending";
    item.nextAttemptAt = now();
    item.updatedAt = now();
    delete item.lastError;
    await storage.put(item);
    return item;
  };

  const flushNow = async (owner: string, send: (event: QuestionEventServerEnvelope, queued: QueuedQuestionEvent) => Promise<QuestionEventSendResponse>) => {
    const report: QuestionEventFlushReport = { acknowledged: 0, retried: 0, quarantined: 0, skipped: 0, remaining: 0 };
    const current = now();
    const rows = (await list(owner)).filter((row) => row.status !== "quarantined");
    for (const item of rows) {
      if (item.nextAttemptAt > current) {
        report.skipped += 1;
        continue;
      }
      const envelope: QuestionEventServerEnvelope = {
        event_type: item.eventType,
        kind: item.kind,
        ...(item.questionId ? { question_id: item.questionId } : {}),
        occurred_at: item.occurredAt,
        payload: { ...item.payload },
        idempotency_key: item.idempotencyKey,
        analytics_consent: "granted",
      };
      try {
        const response = await send(envelope, item);
        if (acknowledged(response)) {
          await storage.remove(item.id);
          report.acknowledged += 1;
          continue;
        }
        const status = responseStatus(response);
        if (response.conflict || !isRetryable(status, response) || item.attempts + 1 >= maxAttempts) {
          item.status = "quarantined";
          item.attempts += 1;
          item.updatedAt = now();
          item.lastError = { ...(status ? { status } : {}), message: response.message || "Server rejected the offline event" };
          await storage.put(item);
          report.quarantined += 1;
        } else {
          item.status = "retrying";
          item.attempts += 1;
          item.updatedAt = now();
          item.nextAttemptAt = item.updatedAt + backoff(item.attempts);
          item.lastError = { ...(status ? { status } : {}), message: response.message || "Server did not acknowledge the event" };
          await storage.put(item);
          report.retried += 1;
        }
      } catch (error) {
        const status = responseStatus(error);
        if (!isRetryable(status) || item.attempts + 1 >= maxAttempts) {
          item.status = "quarantined";
          item.attempts += 1;
          item.updatedAt = now();
          item.lastError = { ...(status ? { status } : {}), message: responseMessage(error) };
          await storage.put(item);
          report.quarantined += 1;
        } else {
          item.status = "retrying";
          item.attempts += 1;
          item.updatedAt = now();
          item.nextAttemptAt = item.updatedAt + backoff(item.attempts);
          item.lastError = { ...(status ? { status } : {}), message: responseMessage(error) };
          await storage.put(item);
          report.retried += 1;
        }
      }
    }
    report.remaining = (await list(owner)).length;
    return report;
  };

  const flush = async (owner: string, send: (event: QuestionEventServerEnvelope, queued: QueuedQuestionEvent) => Promise<QuestionEventSendResponse>) => {
    const activeFlush = activeFlushes.get(owner);
    if (activeFlush) return activeFlush;
    const currentFlush = flushNow(owner, send);
    activeFlushes.set(owner, currentFlush);
    try {
      return await currentFlush;
    } finally {
      if (activeFlushes.get(owner) === currentFlush) activeFlushes.delete(owner);
    }
  };

  return { enqueue, list, getState, flush, retry, remove };
}

export const offlineQuestionEvents = createOfflineQuestionEventQueue();

export const enqueueOfflineQuestionEvent = (owner: string, input: OfflineQuestionEventInput) =>
  offlineQuestionEvents.enqueue(owner, input);
export const flushOfflineQuestionEvents = (
  owner: string,
  send: (event: QuestionEventServerEnvelope, queued: QueuedQuestionEvent) => Promise<QuestionEventSendResponse>,
) => offlineQuestionEvents.flush(owner, send);
export const getOfflineQuestionEventState = (owner: string) => offlineQuestionEvents.getState(owner);
