import { describe, expect, it } from "vitest";
import { validateLessonPackage } from "./lesson-package";

function lesson() {
  return {
    lesson_id: "example.lesson", skill_id: "example.skill", title: "Example",
    estimated_minutes: 8, experience: "discovery_lab",
    activities: [{ id: "explore", intent: "discover", widget_id: "slider", scored: false }],
  };
}

describe("lesson package network boundary", () => {
  it("keeps valid legacy defaults", () => {
    expect(validateLessonPackage(lesson()).schema_version).toBe(1);
  });

  it("rejects duplicate activity identities", () => {
    const sample = lesson();
    sample.activities.push({ ...sample.activities[0] });
    expect(() => validateLessonPackage(sample)).toThrow();
  });

  it.each([0, -1, 1.5, Infinity, NaN])("rejects invalid version %s", (version) => {
    expect(() => validateLessonPackage({ ...lesson(), schema_version: version })).toThrow();
    expect(() => validateLessonPackage({ ...lesson(), content_version: version })).toThrow();
  });

  it.each([2, 3])("does not adapt unsupported authoring schema %s to a legacy student scene", (version) => {
    expect(() => validateLessonPackage({ ...lesson(), schema_version: version })).toThrow();
  });

  it.each([0, 1.5, Infinity, NaN])("rejects invalid estimated minutes %s", (minutes) => {
    expect(() => validateLessonPackage({ ...lesson(), estimated_minutes: minutes })).toThrow();
  });

  it("rejects a scored activity with an empty assessment reference", () => {
    const sample = lesson();
    const activity = { ...sample.activities[0], scored: true, assessment_ref: "" };
    expect(() => validateLessonPackage({ ...sample, activities: [activity] })).toThrow();
  });

  it("rejects nested answers in a scored activity but accepts neutral choices", () => {
    const sample = lesson();
    const activity = { ...sample.activities[0], scored: true, assessment_ref: "ref" };
    expect(() => validateLessonPackage({ ...sample, activities: [{ ...activity,
      parameters: { questions: [{ options: ["A", "B"], correct_index: 0 }] },
    }] })).toThrow();
    expect(validateLessonPackage({ ...sample, activities: [{ ...activity,
      parameters: { questions: [{ options: ["A", "B"] }] },
    }] }).activities[0].scored).toBe(true);
  });

  it("rejects expected answers and grading data in scored metadata", () => {
    const sample = lesson();
    const activity = { ...sample.activities[0], scored: true, assessment_ref: "ref" };
    expect(() => validateLessonPackage({ ...sample, activities: [{ ...activity,
      parameters: { nested: [{ expected: 42 }] },
    }] })).toThrow();
    expect(() => validateLessonPackage({ ...sample, activities: [{ ...activity,
      personalization_metadata: { nested: { answer_key: "A" } },
    }] })).toThrow();
    expect(validateLessonPackage({ ...sample, activities: [{ ...sample.activities[0],
      parameters: { expected: 42 },
    }] }).activities[0].parameters.expected).toBe(42);
  });
});
