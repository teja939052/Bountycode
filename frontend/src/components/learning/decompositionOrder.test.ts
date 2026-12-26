import { describe, expect, it } from "vitest";
import { missingDependencies, validDecomposition } from "./decompositionOrder";

const tasks = [
  { id: "pay", label: "Pay", dependsOn: [] },
  { id: "cook", label: "Prepare", dependsOn: [] },
  { id: "collect", label: "Collect", dependsOn: ["pay", "cook"] },
];

describe("decomposition execution contract", () => {
  it("accepts both valid independent-task orders", () => {
    expect(validDecomposition(tasks, ["pay", "cook", "collect"])).toBe(true);
    expect(validDecomposition(tasks, ["cook", "pay", "collect"])).toBe(true);
  });
  it("rejects complete sets in incorrect order", () => {
    expect(validDecomposition(tasks, ["collect", "pay", "cook"])).toBe(false);
    expect(validDecomposition(tasks, ["pay", "collect", "cook"])).toBe(false);
  });
  it("rejects missing, duplicate and unknown steps", () => {
    for (const order of [["pay"], ["pay", "pay", "collect"], ["pay", "cook", "other"]]) {
      expect(validDecomposition(tasks, order)).toBe(false);
    }
  });
  it("identifies missing prerequisites at the attempted action", () => {
    expect(missingDependencies(tasks, [], "collect")).toEqual(["pay", "cook"]);
    expect(missingDependencies(tasks, ["pay"], "collect")).toEqual(["cook"]);
    expect(missingDependencies(tasks, ["pay", "cook"], "collect")).toEqual([]);
  });
  it("rejects cyclic dependencies", () => {
    const cycle = [{ id: "a", label: "A", dependsOn: ["b"] }, { id: "b", label: "B", dependsOn: ["a"] }];
    expect(validDecomposition(cycle, ["a", "b"])).toBe(false);
    expect(validDecomposition(cycle, ["b", "a"])).toBe(false);
  });
});
