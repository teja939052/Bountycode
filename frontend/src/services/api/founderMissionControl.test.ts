import { describe, expect, it, vi, beforeEach } from "vitest";
import { founderMissionControlApi } from "./founderMissionControl";
import { requestWithRetry } from "./request";

vi.mock("./request", () => ({ requestWithRetry: vi.fn() }));

const request = vi.mocked(requestWithRetry);

describe("founderMissionControlApi", () => {
  beforeEach(() => request.mockReset());

  it("reads real owner sources together and preserves their payloads", async () => {
    request
      .mockResolvedValueOnce({ metrics: { registered_users: 12 } })
      .mockResolvedValueOnce({ status: "healthy", cache: { status: "connected" } })
      .mockResolvedValueOnce({ breakdown: [{ plan: "pro", subscriptions: 2, total_revenue: null, revenue_verified: false }] });

    const snapshot = await founderMissionControlApi.getSnapshot(7);

    expect(snapshot.overview?.metrics?.registered_users).toBe(12);
    expect(snapshot.runtime?.cache?.status).toBe("connected");
    expect(snapshot.revenue?.breakdown?.[0].subscriptions).toBe(2);
    expect(snapshot.errors).toEqual({});
    expect(request).toHaveBeenNthCalledWith(1, "/api/v1/analytics/admin/overview?days=7", expect.any(Object), 0);
    expect(request).toHaveBeenNthCalledWith(2, "/health", expect.any(Object), 0);
    expect(request).toHaveBeenNthCalledWith(3, "/api/v1/admin/revenue/breakdown?days=7", expect.any(Object), 0);
  });

  it("keeps available sources when one source fails", async () => {
    request
      .mockRejectedValueOnce(new Error("overview down"))
      .mockResolvedValueOnce({ status: "degraded" })
      .mockRejectedValueOnce(new Error("revenue forbidden"));

    const snapshot = await founderMissionControlApi.getSnapshot();

    expect(snapshot.overview).toBeNull();
    expect(snapshot.runtime?.status).toBe("degraded");
    expect(snapshot.revenue).toBeNull();
    expect(snapshot.errors).toEqual({ overview: "overview down", revenue: "revenue forbidden" });
  });

  it("passes an abort signal to each owner source", async () => {
    request.mockResolvedValue({});
    const controller = new AbortController();

    await founderMissionControlApi.getSnapshot(30, controller.signal);

    for (const call of request.mock.calls) expect(call[1]).toMatchObject({ signal: controller.signal });
  });
});
