import { describe, expect, it } from "vitest";
import { draftKey, executionInputKey, functionStarter, isCurrentExecution, normalizeVerifiedSubmission } from "./workspaceState";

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

  it("generates templates matching free and static receiver contracts",()=>{
    const contract={name:"values",parameters:["int[]"],returns:"int[]",receiver:"free"};
    const cpp=functionStarter("cpp",contract);
    expect(cpp).toContain("std::vector<int> values(");
    expect(cpp).not.toContain("class Solution");
    expect(functionStarter("cpp",{...contract,receiver:"static"})).toContain("static std::vector<int> values(");
    expect(functionStarter("java",{...contract,receiver:"static"})).toContain("public static int[] values(");
    expect(functionStarter("java",{...contract,receiver:"static"})).toContain("return new int[0];");
    expect(functionStarter("c",contract)).toBeNull();
  });
  it("rejects results from an older execution generation", () => {
    expect(isCurrentExecution(3, 3)).toBe(true);
    expect(isCurrentExecution(2, 3)).toBe(false);
  });
  it("changes the execution snapshot for every student-editable run input", () => {
    const base = { source: "print(input())", language: "python", stdin: "1", visibleCases: [{ input: "", expected: "1" }] } as const;
    const key = executionInputKey(base);
    expect(executionInputKey({ ...base, source: "print(input()+1)" })).not.toBe(key);
    expect(executionInputKey({ ...base, language: "java" })).not.toBe(key);
    expect(executionInputKey({ ...base, stdin: "2" })).not.toBe(key);
    expect(executionInputKey({ ...base, visibleCases: [{ input: "", expected: "2" }] })).not.toBe(key);
    expect(executionInputKey(base)).toBe(key);
  });
  it("normalizes visible results without forwarding hidden cases", () => {
    const result = normalizeVerifiedSubmission({
      score: 80,
      passed: true,
      results: [{ passed: true, input: "1", expected: "1", actual: "1" },{passed:false,input:"secret",is_hidden:true}],
      hidden_results: [{ passed: false, input: "secret", expected: "secret", actual: "wrong" }],
    });
    expect(result.results).toHaveLength(1);
    expect(result.results[0].input).toBe("1");
    expect(result.results[0]).not.toHaveProperty("hidden_results");
  });
});
