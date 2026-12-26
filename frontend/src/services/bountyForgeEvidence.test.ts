import { describe, expect, it, vi, beforeEach } from "vitest";
import analyticsApi from "./api/analytics";
import { flushBountyForgeEvidenceQueue, recordBountyForgeEvidence } from "./bountyForgeEvidence";

vi.mock("./api/analytics", () => ({
  default: { track: vi.fn() },
}));

const track = vi.mocked(analyticsApi.track);

function evidence(eventId: string) {
  return {
    eventId,
    runId: "visual-123",
    language: "python" as const,
    engine: "quick" as const,
    evidence: "runtime-trace" as const,
    eventCount: 9,
    complete: true,
    truncated: false,
    executionMs: 1.2,
  };
}

describe("BountyForge metrics-only evidence bridge", () => {
  beforeEach(() => track.mockReset());

  it("sends bounded evidence without source or program output", async () => {
    track.mockResolvedValue({ accepted: true });
    await expect(recordBountyForgeEvidence(evidence("delivered-1"))).resolves.toBe("delivered");

    const [event, properties] = track.mock.calls[0];
    expect(event).toBe("compiler_visual_evidence");
    expect(properties).toMatchObject({ language: "python", event_count: 9, execution_ms: 1 });
    expect(properties).not.toHaveProperty("source");
    expect(properties).not.toHaveProperty("stdout");
    expect(properties).not.toHaveProperty("stdin");
  });

  it("queues a failed delivery and flushes it idempotently later", async () => {
    track.mockResolvedValueOnce(null);
    await expect(recordBountyForgeEvidence(evidence("offline-1"))).resolves.toBe("queued");
    expect(track).toHaveBeenCalledTimes(1);

    track.mockResolvedValue({ accepted: true });
    await expect(flushBountyForgeEvidenceQueue()).resolves.toBe(1);
    await expect(flushBountyForgeEvidenceQueue()).resolves.toBe(0);
  });

  it("queues without touching the network while offline and derives a stable event key", async () => {
    vi.stubGlobal("indexedDB", undefined);
    Object.defineProperty(navigator, "onLine", { configurable: true, value: false });
    await expect(recordBountyForgeEvidence({ ...evidence(""), runId: "stable-run" })).resolves.toBe("queued");
    expect(track).not.toHaveBeenCalled();

    Object.defineProperty(navigator, "onLine", { configurable: true, value: true });
    track.mockResolvedValue({ accepted: true });
    await expect(flushBountyForgeEvidenceQueue()).resolves.toBe(1);
    const firstProperties = track.mock.calls[0][1];
    track.mockReset();
    track.mockResolvedValue({ accepted: true });
    await expect(recordBountyForgeEvidence({ ...evidence(""), runId: "stable-run" })).resolves.toBe("delivered");
    expect(track.mock.calls[0][1]).toMatchObject({ event_id: firstProperties.event_id });
  });

  it("shares one reconnect flush when online and never drops a failed item", async () => {
    track.mockResolvedValueOnce(null);
    await expect(recordBountyForgeEvidence(evidence("single-flight"))).resolves.toBe("queued");
    track.mockResolvedValue({ accepted: true });
    const [first, second] = await Promise.all([flushBountyForgeEvidenceQueue(), flushBountyForgeEvidenceQueue()]);
    expect(first).toBe(1);
    expect(second).toBe(1);
    expect(track).toHaveBeenCalledTimes(2);
  });
});
