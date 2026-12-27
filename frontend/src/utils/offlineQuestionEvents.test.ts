import { describe, expect, it } from "vitest";
import {
  createOfflineQuestionEventQueue,
  MAX_OFFLINE_QUESTION_EVENTS,
  type QuestionEventStore,
  type QueuedQuestionEvent,
} from "./offlineQuestionEvents";

function memoryStore(): QuestionEventStore {
  const rows = new Map<string, QueuedQuestionEvent>();
  return {
    list: async (owner) => [...rows.values()].filter((row) => row.owner === owner).sort((a, b) => a.createdAt - b.createdAt),
    put: async (row) => { rows.set(row.id, row); },
    remove: async (id) => { rows.delete(id); },
  };
}

const consented = (payload: Record<string, unknown> = {}) => ({
  kind: "learning" as const,
  eventType: "question_attempt",
  questionId: "q-1",
  payload,
  analyticsConsent: "granted" as const,
});

function deferred<T>() {
  let resolve!: (value: T | PromiseLike<T>) => void;
  const promise = new Promise<T>((resolvePromise) => { resolve = resolvePromise; });
  return { promise, resolve };
}

async function settlesWithin<T>(promise: Promise<T>, timeoutMs = 250) {
  const timedOut = Symbol("timed out");
  let timer: ReturnType<typeof setTimeout> | undefined;
  try {
    const timeout = new Promise<typeof timedOut>((resolve) => {
      timer = setTimeout(() => resolve(timedOut), timeoutMs);
    });
    const result = await Promise.race([promise, timeout]);
    return result === timedOut
      ? { settled: false as const }
      : { settled: true as const, value: result as T };
  } finally {
    if (timer) clearTimeout(timer);
  }
}

describe("offline question event durability", () => {
  it("keeps an idempotent event until the server acknowledges it", async () => {
    const store = memoryStore();
    const queue = createOfflineQuestionEventQueue({ store, now: () => 1000, makeId: () => "evt-1" });
    await queue.enqueue("student-a", { ...consented({ answer: "B" }), idempotencyKey: "student-a:q-1:1" });

    const sent: unknown[] = [];
    const first = await queue.flush("student-a", async (event) => {
      sent.push(event);
      return { deduplicated: true };
    });

    expect(first).toEqual({ acknowledged: 1, retried: 0, quarantined: 0, skipped: 0, remaining: 0 });
    expect(sent[0]).toMatchObject({ idempotency_key: "student-a:q-1:1", question_id: "q-1" });
    expect((await queue.getState("student-a")).total).toBe(0);
  });

  it("creates one event-instance key and reuses it across retries", async () => {
    let now = 0;
    const queue = createOfflineQuestionEventQueue({
      store: memoryStore(),
      now: () => now,
      makeId: () => "evt-instance-1",
    });

    const queued = await queue.enqueue("student-a", consented({ surface: "mistake_notebook" }));
    expect(queued.idempotencyKey).toBe("offline-question:evt-instance-1");

    const first = await queue.flush("student-a", async (event) => {
      expect(event.idempotency_key).toBe("offline-question:evt-instance-1");
      return { status: 503, message: "retry" };
    });
    expect(first.retried).toBe(1);

    now = 1000;
    const second = await queue.flush("student-a", async (event) => {
      expect(event.idempotency_key).toBe("offline-question:evt-instance-1");
      return { accepted: true };
    });
    expect(second.acknowledged).toBe(1);
  });

  it("backs off retryable failures without losing the envelope", async () => {
    let now = 0;
    const queue = createOfflineQuestionEventQueue({ store: memoryStore(), now: () => now, makeId: () => "evt-retry" });
    await queue.enqueue("student-a", consented({ answer: "A" }));

    const failed = await queue.flush("student-a", async () => ({ status: 503, message: "upstream unavailable" }));
    expect(failed.retried).toBe(1);
    expect((await queue.list("student-a"))[0]).toMatchObject({ status: "retrying", attempts: 1, nextAttemptAt: 1000 });

    now = 999;
    expect((await queue.flush("student-a", async () => ({ accepted: true }))).skipped).toBe(1);
    now = 1000;
    expect((await queue.flush("student-a", async () => ({ accepted: true }))).acknowledged).toBe(1);
  });

  it("quarantines conflicts and keeps them visible for an explicit retry", async () => {
    const queue = createOfflineQuestionEventQueue({ store: memoryStore(), makeId: () => "evt-conflict" });
    await queue.enqueue("student-a", consented());
    expect((await queue.flush("student-a", async () => ({ status: 409, conflict: { reason: "fingerprint" } }))).quarantined).toBe(1);
    expect((await queue.getState("student-a")).quarantined).toBe(1);

    await queue.retry("student-a", "evt-conflict");
    expect((await queue.flush("student-a", async () => ({ recorded: true }))).acknowledged).toBe(1);
  });

  it("does not share an active flush when the current account switches", async () => {
    let id = 0;
    const queue = createOfflineQuestionEventQueue({
      store: memoryStore(),
      makeId: () => `evt-${++id}`,
    });
    await queue.enqueue("student-a", { ...consented({ answer: "A" }), idempotencyKey: "student-a:1" });
    await queue.enqueue("student-a", { ...consented({ answer: "A-2" }), idempotencyKey: "student-a:2" });
    await queue.enqueue("student-b", { ...consented({ answer: "B" }), idempotencyKey: "student-b:1" });

    const accountAStarted = deferred<void>();
    const releaseAccountA = deferred<void>();
    const sentByA: string[] = [];
    const sentByB: string[] = [];
    const flushA = queue.flush("student-a", async (event) => {
      sentByA.push(event.idempotency_key);
      if (sentByA.length === 1) {
        accountAStarted.resolve();
        await releaseAccountA.promise;
      }
      return { accepted: true };
    });

    await accountAStarted.promise;
    const flushB = queue.flush("student-b", async (event) => {
      sentByB.push(event.idempotency_key);
      return { accepted: true };
    });

    try {
      const accountBResult = await settlesWithin(flushB);
      expect(accountBResult).toEqual({
        settled: true,
        value: { acknowledged: 1, retried: 0, quarantined: 0, skipped: 0, remaining: 0 },
      });
      expect(sentByA).toEqual(["student-a:1"]);
      expect(sentByB).toEqual(["student-b:1"]);
      expect((await queue.list("student-a")).map((event) => event.idempotencyKey)).toEqual(["student-a:1", "student-a:2"]);
      expect(await queue.list("student-b")).toEqual([]);
    } finally {
      releaseAccountA.resolve();
      expect(await flushA).toEqual({ acknowledged: 2, retried: 0, quarantined: 0, skipped: 0, remaining: 0 });
      await flushB;
    }
    expect(sentByA).toEqual(["student-a:1", "student-a:2"]);
  });

  it("keeps account event storage and acknowledgement isolated", async () => {
    let id = 0;
    const queue = createOfflineQuestionEventQueue({
      store: memoryStore(),
      makeId: () => `evt-${++id}`,
    });
    await queue.enqueue("student-a", { ...consented({ answer: "A" }), idempotencyKey: "student-a:1" });
    await queue.enqueue("student-b", { ...consented({ answer: "B" }), idempotencyKey: "student-b:1" });

    const sent: string[] = [];
    const first = await queue.flush("student-a", async (event) => {
      sent.push(event.idempotency_key);
      return { recorded: true };
    });

    expect(first).toEqual({ acknowledged: 1, retried: 0, quarantined: 0, skipped: 0, remaining: 0 });
    expect(sent).toEqual(["student-a:1"]);
    expect((await queue.list("student-a")).length).toBe(0);
    expect((await queue.list("student-b")).map((event) => event.idempotencyKey)).toEqual(["student-b:1"]);

    await queue.flush("student-b", async (event) => {
      sent.push(event.idempotency_key);
      return { accepted: true };
    });
    expect(sent).toEqual(["student-a:1", "student-b:1"]);
  });

  it("rejects local claims about server authority and does not silently evict a full queue", async () => {
    const queue = createOfflineQuestionEventQueue({ store: memoryStore(), maxEvents: 1, makeId: (() => {
      let count = 0;
      return () => `evt-${++count}`;
    })() });
    await expect(queue.enqueue("student-a", consented({ progress: { completed: true } }))).rejects.toThrow("Server-authoritative");
    await queue.enqueue("student-a", consented({ answer: "C" }));
    await expect(queue.enqueue("student-a", consented({ answer: "D" }))).rejects.toThrow("queue is full");
    expect((await queue.getState("student-a")).capacity).toBe(1);
    expect(MAX_OFFLINE_QUESTION_EVENTS).toBeGreaterThan(1);
  });

  it("does not persist or replay a consent-revoked event", async () => {
    const queue = createOfflineQuestionEventQueue({ store: memoryStore() });
    await expect(queue.enqueue("student-a", { ...consented(), analyticsConsent: "denied" })).rejects.toThrow("consent");
    expect((await queue.getState("student-a")).total).toBe(0);

    const sent: unknown[] = [];
    expect(await queue.flush("student-a", async (event) => {
      sent.push(event);
      return { accepted: true };
    })).toEqual({ acknowledged: 0, retried: 0, quarantined: 0, skipped: 0, remaining: 0 });
    expect(sent).toEqual([]);
  });
});
