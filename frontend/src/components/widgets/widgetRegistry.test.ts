import { describe, expect, it } from "vitest";
import { WIDGET_REGISTRY } from "./widgetRegistry";

describe("canonical lesson widget registry", () => {
  it("resolves every widget ID used by lesson packages", () => {
    const packageWidgets = [
      "probability_lab", "array_lab", "pointer_arithmetic_lab", "hash_table_lab",
      "sorting_lab", "dp_discovery_lab", "dp_lab", "graph_lab", "linked_list_lab",
      "stack_queue_lab", "tree_lab", "language_lab", "git_lab", "network_lab",
      "system_lab", "recursion_lab", "sql_lab", "decision_card", "numerical_entry",
      "math_slider", "code_sandbox", "constraint_puzzle", "parsons_puzzle",
      "execution_stepper", "array_manipulation", "table_manipulation", "memory_pointer",
      "binary_search",
    ];

    for (const widgetId of packageWidgets) {
      expect(WIDGET_REGISTRY[widgetId]?.component, widgetId).toBeDefined();
    }
  });
});
