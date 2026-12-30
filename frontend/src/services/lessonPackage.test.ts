import { beforeEach, describe, expect, it, vi } from "vitest";
import { loadLessonPackage } from "./lessonPackage";
import api from "@/services/api";

vi.mock("@/services/api", () => ({ default: { lessonRuntime: { getContent: vi.fn() } } }));

const packageWith = (parameters: Record<string, unknown>, scored = false) => ({
  schema_version: 1,
  lesson_id: "test.nested-loops",
  content_version: 1,
  skill_id: "coding.nested_loops",
  title: "Nested loops",
  estimated_minutes: 10,
  experience: "discovery_lab",
  activities: [{
    id: "build",
    intent: "construct",
    widget_id: "code_sandbox",
    scored,
    assessment_ref: scored ? "fixture.private" : null,
    objective: "Trace a nested loop",
    parameters,
    allowed_actions: ["write_code"],
    hints: [],
    misconception_ids: [],
  }],
});

describe("loadLessonPackage", () => {
  beforeEach(() => vi.resetAllMocks());

  it("preserves source language, starter code, widget parameters and scoring", async () => {
    const parameters = { language: "java", starter_code: "class Main {}", rows: 3 };
    vi.mocked(api.lessonRuntime.getContent).mockResolvedValue(packageWith(parameters) as never);
    const lesson = await loadLessonPackage("test.nested-loops");
    expect(lesson?.steps[0]).toMatchObject({
      language: "java", starter_code: "class Main {}", simulation_parameters: parameters, scored: false,
    });
  });

  it("does not invent a Python language or starter code for an unspecified activity", async () => {
    vi.mocked(api.lessonRuntime.getContent).mockResolvedValue(packageWith({ rows: 2 }, true) as never);
    const lesson = await loadLessonPackage("test.nested-loops");
    expect(lesson).not.toBeNull();
    expect(lesson?.steps[0].language).toBeUndefined();
    expect(lesson?.steps[0].starter_code).toBeUndefined();
    expect(lesson?.steps[0].scored).toBe(true);
  });
});
