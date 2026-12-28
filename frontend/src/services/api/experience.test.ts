import { describe, expect, it } from "vitest";
import { mapAssessmentCatalogItem, mapSkill } from "./experience";

const evidence = {
  skill_id: "java.loops",
  name: "Java loops",
  domain: "java",
  mastery_level: "level_5",
  distinct_questions: 4,
};

describe("mapSkill", () => {
  it("marks mastery only when independent evidence exists", () => {
    expect(mapSkill(evidence)).toMatchObject({
      mastery: 5,
      independent_count: 4,
      status: "mastered",
    });
    expect(mapSkill({ ...evidence, distinct_questions: 0 })).toMatchObject({
      mastery: null,
      independent_count: 0,
      status: "available",
      reason: "Canonical mastery not measured",
    });
  });

  it.each([undefined, null, -1, 1.5, Number.NaN])(
    "fails closed when the evidence count is invalid (%s)",
    (distinct_questions) => {
      const skill = mapSkill({ ...evidence, distinct_questions } as never);
      expect(skill).toMatchObject({
        mastery: null,
        independent_count: 0,
        status: "available",
        reason: "Evidence count unavailable",
      });
    },
  );
});

describe("mapAssessmentCatalogItem", () => {
  it("only launches checks when the server reports an available released check", () => {
    expect(mapAssessmentCatalogItem({ skill_id: "java.loops", available: 2 })).toMatchObject({
      launchable: true,
      destination: "/prepare/assessment/java.loops",
      reason: "2 unused or resumable released checks",
    });
    expect(mapAssessmentCatalogItem({ skill_id: "java.loops", available: 0 })).toMatchObject({
      launchable: false,
      destination: undefined,
      reason: "No unused or resumable released checks are available.",
    });
  });

  it("fails closed when availability is malformed", () => {
    expect(mapAssessmentCatalogItem({ skill_id: "java.loops", available: "2" })).toMatchObject({
      launchable: false,
      destination: undefined,
      reason: "Assessment availability could not be verified.",
    });
  });
});
