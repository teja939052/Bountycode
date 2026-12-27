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

  it("rejects local claims about server authority and does not silently evict a full queue", async () => {
    const queue = createOfflineQuestionEventQueue({ store: memoryStore(), maxEvents: 1, makeId: (() => {
      let count = 0;
      return () => `evt-${++count}`;
    })() });
    await expect(queue.enqueue("student-a", consented({ passed: true }))).rejects.toThrow("Server-authoritative");
    await queue.enqueue("student-a", consented({ answer: "C" }));
    await expect(queue.enqueue("student-a", consented({ answer: "D" }))).rejects.toThrow("queue is full");
    expect((await queue.getState("student-a")).capacity).toBe(1);
    expect(MAX_OFFLINE_QUESTION_EVENTS).toBeGreaterThan(1);
  });

  it("requires explicit consent before durable storage", async () => {
    const queue = createOfflineQuestionEventQueue({ store: memoryStore() });
    await expect(queue.enqueue("student-a", { ...consented(), analyticsConsent: "denied" })).rejects.toThrow("consent");
    expect((await queue.getState("student-a")).total).toBe(0);
  });
});
