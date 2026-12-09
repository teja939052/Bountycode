import { describe, expect, it } from "vitest";
import { draftKey, functionStarter, isCurrentExecution } from "./workspaceState";

describe("coding workspace state boundaries", () => {
  it("scopes drafts by user and canonical question", () => {
    expect(draftKey("user-a", "question-1")).toBe("bountycode:draft:user-a:question-1");
    expect(draftKey("user-b", "question-1")).not.toBe(draftKey("user-a", "question-1"));
    expect(draftKey("user-a", "question-2")).not.toBe(draftKey("user-a", "question-1"));
    expect(draftKey(undefined, "question-1")).toBeNull();
  });

  it("creates a contract-specific starter instead of a generic empty file", () => {
    const contract = { name: "solve", parameters: ["int[]"], returns: "int", receiver: "solution" };
    const starter = functionStarter("java", contract);
    expect(starter).toContain("class Solution");
    expect(starter).toContain("solve(int[] arg1)");
    expect(starter).not.toContain("public class Main");
  });

  it("rejects results from an older execution generation", () => {
    expect(isCurrentExecution(3, 3)).toBe(true);
    expect(isCurrentExecution(2, 3)).toBe(false);
  });
});
