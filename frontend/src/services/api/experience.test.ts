import { describe, expect, it } from "vitest";
import { mapSkill } from "./experience";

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
