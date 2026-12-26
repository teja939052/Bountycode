import { describe, expect, it } from "vitest";
import { STUDENT_STATE_ENDPOINT } from "./Home";

describe("Home dashboard API contract", () => {
  it("uses the canonical authenticated student-state route", () => {
    expect(STUDENT_STATE_ENDPOINT).toBe("/api/v1/auth/me/state");
  });
});
