import { beforeEach, describe, expect, it, vi } from "vitest";
import { questionsApi } from "./questions";
import { requestWithRetry } from "./request";

vi.mock("./request", () => ({ requestWithRetry: vi.fn() }));

describe("question catalog client", () => {
  beforeEach(() => vi.clearAllMocks());

  it("serializes the catalog controls into one server browse request", async () => {
    await questionsApi.browse({
      topic: "graphs",
      difficulty: "medium",
      company: "Google",
      skill_id: "dsa.graphs.bfs",
      sort: "difficulty_desc",
      search: "shortest path",
      page: 2,
      limit: 50,
    });

    expect(requestWithRetry).toHaveBeenCalledWith(
      "/api/v1/questions/browse?company=Google&topic=graphs&difficulty=medium&skill_id=dsa.graphs.bfs&sort=difficulty_desc&search=shortest+path&page=2&limit=50",
    );
  });
});
