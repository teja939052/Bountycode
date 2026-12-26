import { describe, expect, it, vi } from "vitest";

vi.mock("./request.ts", () => ({
  requestWithRetry: vi.fn((path: string, init?: RequestInit) => ({ path, init })),
}));

import { lessonsApi } from "./lessons";

describe("lesson resume contracts", () => {
  it("reads progress by lesson slug without exposing a client-owned position", () => {
    expect(lessonsApi.progressFor("python.loops.01")).toEqual({
      path: "/api/v1/lessons/python.loops.01/progress",
      init: { cache: "no-store" },
    });
  });

  it("writes an idempotent formative checkpoint through the canonical lessons route", () => {
    expect(lessonsApi.checkpoint({ lesson_id: "python.loops.01", step_id: "discover" })).toEqual({
      path: "/api/v1/lessons/checkpoint",
      init: {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ lesson_id: "python.loops.01", step_id: "discover" }),
      },
    });
  });
});
