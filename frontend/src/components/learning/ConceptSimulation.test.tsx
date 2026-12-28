import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import ConceptSimulation, { buildSimulationFrames } from "./ConceptSimulation";

describe("ConceptSimulation", () => {
  it("advances real sorting frames and exposes state inspection", async () => {
    const user = userEvent.setup();
    render(<ConceptSimulation params={{ algorithm: "bubble_sort", array: [3, 1, 2] }} />);

    expect(screen.getByRole("heading", { name: "Initial state" })).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /Next/ }));
    expect(screen.getByRole("heading", { name: "Compare 0 and 1" })).toBeInTheDocument();
    expect(screen.getByText(/The bubble sort compares/)).toBeInTheDocument();
    await user.click(screen.getByText("Inspect current state"));
    expect(screen.getByText(/array/)).toBeInTheDocument();
  });

  it("records formative challenge interaction without grading it", async () => {
    const user = userEvent.setup();
    const onEvidence = vi.fn();
    render(<ConceptSimulation params={{ network_scenario: "dns_ttl_cache", records: [{ host: "api.example", ttl_seconds: 30, address: "1.2.3.4" }] }} onEvidence={onEvidence} />);

    const choice = screen.getByRole("button", { name: /record state and its timer/i });
    await user.click(choice);
    expect(choice).toHaveAttribute("aria-pressed", "true");
    expect(onEvidence).toHaveBeenCalledWith(expect.objectContaining({ type: "challenge" }));
    expect(screen.getByRole("status")).toHaveTextContent(/formative interaction/i);
  });

  it("holds an authored value-copy trace until the learner predicts", async () => {
    const user = userEvent.setup();
    const onEvidence = vi.fn();
    render(<ConceptSimulation params={{
      prediction_required: true,
      prediction_prompt: "What does b contain after a changes?",
      prediction_options: ["The copied value", "The new value"],
      program: [
        { op: "assign", variable: "a", value: 5 },
        { op: "assign", variable: "b", expression: "a" },
        { op: "assign", variable: "a", value: 9 },
        { op: "print", expression: "b" },
      ],
    }} onEvidence={onEvidence} />);
    expect(screen.getByRole("button", { name: "Play" })).toBeDisabled();
    expect(screen.getByRole("button", { name: /Next/ })).toBeDisabled();
    expect(screen.getByRole("heading", { name: "Program ready" })).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "The copied value" }));
    expect(onEvidence).toHaveBeenCalledWith(expect.objectContaining({ type: "challenge", index: 0 }));
    await user.click(screen.getByRole("button", { name: /Next/ }));
    expect(screen.getByRole("heading", { name: "Line 1 · assign" })).toBeInTheDocument();
    expect(screen.getByLabelText("Variable state")).toHaveTextContent("a5");
    await user.click(screen.getByRole("button", { name: /Next/ }));
    await user.click(screen.getByRole("button", { name: /Next/ }));
    await user.click(screen.getByRole("button", { name: /Next/ }));
    expect(screen.getByLabelText("Variable state")).toHaveTextContent("a9");
    expect(screen.getByLabelText("Variable state")).toHaveTextContent("b5");
    expect(screen.getByLabelText("Program output")).toHaveTextContent("5");
    await user.click(screen.getByRole("button", { name: "Reset" }));
    expect(screen.getByRole("button", { name: "Play" })).toBeDisabled();
  });

  it("renders concept-specific memory and dependency states", async () => {
    const user = userEvent.setup();
    const { rerender } = render(<ConceptSimulation params={{ array_size: 2, element_size: 4, base_address: 1000, initial_values: [7, 9], initial_pointers: { p: 1 } }} />);
    expect(screen.getByRole("heading", { name: "Allocate memory" })).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /Next/ }));
    expect(screen.getByRole("heading", { name: "Address 1000" })).toBeInTheDocument();

    rerender(<ConceptSimulation params={{ coins: [1, 3], target: 4 }} />);
    expect(screen.getByRole("heading", { name: "Define the base case" })).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /Next/ }));
    expect(screen.getByRole("heading", { name: "Compute amount 1" })).toBeInTheDocument();
  });

  it("uses a distinct verified state machine for every supported sorting algorithm", () => {
    for (const algorithm of ["bubble_sort", "insertion_sort", "selection_sort", "merge_sort", "quick_sort"]) {
      const frames = buildSimulationFrames({ algorithm, array: [5, 1, 4, 2] });
      const last = frames[frames.length - 1];
      expect(last.values?.array).toEqual([1, 2, 4, 5]);
      expect(frames.some((frame) => frame.detail.toLowerCase().includes(algorithm.replace("_sort", " sort")))).toBe(true);
    }
    expect(buildSimulationFrames({ algorithm: "heap_sort", array: [3, 2, 1] })[0].tone).toBe("rose");
  });

  it("computes relational results instead of replaying source rows", () => {
    const frames = buildSimulationFrames({
      operation: "join",
      left_table: "students",
      right_table: "scores",
      left_key: "id",
      right_key: "student_id",
      tables: [
        { name: "students", columns: ["id", "name"], rows: [{ id: 1, name: "Asha" }, { id: 2, name: "Ravi" }] },
        { name: "scores", columns: ["student_id", "score"], rows: [{ student_id: 2, score: 91 }, { student_id: 3, score: 70 }] },
      ],
    });
    expect(frames.at(-1)?.values?.rows).toEqual([{ id: 2, name: "Ravi", student_id: 2, score: 91 }]);
  });

  it("schedules by arrival time and declared policy", () => {
    const frames = buildSimulationFrames({ system_scenario: "cpu_scheduling", algorithm: "fcfs", processes: [{ id: "P1", arrival: 0, burst: 4 }, { id: "P2", arrival: 1, burst: 2 }, { id: "P3", arrival: 2, burst: 1 }] });
    expect(frames.at(-1)?.values?.gantt).toEqual([{ id: "P1", start: 0, end: 4 }, { id: "P2", start: 4, end: 6 }, { id: "P3", start: 6, end: 7 }]);
    expect((frames.at(-1)?.values?.metrics as any[]).map((metric) => metric.waiting)).toEqual([0, 3, 4]);
    const roundRobin = buildSimulationFrames({ system_scenario: "cpu_scheduling", algorithm: "round_robin", quantum: 2, processes: [{ id: "P1", arrival: 0, burst: 4 }, { id: "P2", arrival: 0, burst: 2 }] });
    expect(roundRobin.at(-1)?.values?.gantt).toEqual([{ id: "P1", start: 0, end: 2 }, { id: "P2", start: 2, end: 4 }, { id: "P1", start: 4, end: 6 }]);
  });

  it("evaluates assignments, branches and output with visible runtime evidence", () => {
    const frames = buildSimulationFrames({ variables: {}, program: [
      { op: "assign", variable: "score", expression: "60" },
      { op: "branch", condition: "score >= 50", then: [{ op: "print", expression: '"pass"' }], else: [{ op: "print", expression: '"retry"' }] },
    ] });
    expect(frames.at(-1)?.values?.variables).toMatchObject({ score: 60 });
    expect(frames.at(-1)?.values?.output).toEqual(["pass"]);
  });

  it("blocks concepts without a verified engine instead of showing a fake animation", () => {
    const frame = buildSimulationFrames({ problem_type: "distributed_consensus" })[0];
    expect(frame.tone).toBe("rose");
    expect(frame.values?.supported).toBe(false);
  });

  it("evaluates canonical AST nodes and indexed branch/jump traces", () => {
    const frames = buildSimulationFrames({ program: [
      { op: "assign", variable: "score", expression: { kind: "literal", value: 75 } },
      { op: "branch", condition: { kind: "binary", operator: ">=", left: { kind: "variable", name: "score" }, right: { kind: "literal", value: 60 } }, if_true: 2, if_false: 4 },
      { op: "print", expression: { kind: "literal", value: "Pass" } },
      { op: "jump", target: 5 },
      { op: "print", expression: { kind: "literal", value: "Practice" } },
      { op: "halt" },
    ] });
    expect(frames.at(-1)?.values?.output).toEqual(["Pass"]);
    expect(frames.some((frame) => frame.values?.output?.toString() === "Pass")).toBe(true);
    expect(frames.some((frame) => frame.values?.output?.toString() === "Practice")).toBe(false);
  });

  it("normalizes canonical SQL maps and honors explicit join and aggregate contracts", () => {
    const join = buildSimulationFrames({ operation: "join", left_key: "dept_id", right_key: "id", tables: { employees: [{ id: 1, dept_id: 10 }, { id: 2, dept_id: 20 }], departments: [{ id: 10, name: "Engineering" }] } });
    expect(join.at(-1)?.values?.rows).toEqual([{ id: 1, dept_id: 10, "departments.id": 10, name: "Engineering" }]);
    const aggregate = buildSimulationFrames({ operation: "aggregate", group_by: "dept_id", aggregate: "avg", value_column: "salary", tables: { employees: [{ dept_id: 10, salary: 50000 }, { dept_id: 10, salary: 55000 }, { dept_id: 20, salary: 60000 }] } });
    expect(aggregate.at(-1)?.values?.rows).toEqual([{ dept_id: 10, avg: 52500 }, { dept_id: 20, avg: 60000 }]);
  });

  it("normalizes canonical graph and scheduler shapes", () => {
    const graph = buildSimulationFrames({ algorithm: "bfs", start_node: "A", nodes: [{ id: "A" }, { id: "B" }, { id: "C" }], edges: [{ from: "A", to: "B", directed: false }, { from: "B", to: "C", directed: false }] });
    expect(graph.map((frame) => frame.label).filter((label) => label.startsWith("Visit"))).toEqual(["Visit A", "Visit B", "Visit C"]);
    const schedule = buildSimulationFrames({ algorithm: "round_robin", time_quantum: 3, processes: [{ id: "P1", arrival: 0, burst: 5 }, { id: "P2", arrival: 0, burst: 3 }] });
    expect(schedule.at(-1)?.values?.gantt).toEqual([{ id: "P1", start: 0, end: 3 }, { id: "P2", start: 3, end: 6 }, { id: "P1", start: 6, end: 8 }]);
  });

  it("runs canonical program experiments without inventing a source listing", () => {
    const loop = buildSimulationFrames({ kind: "program", scenario: "loop", limit: 5, inclusive: true });
    expect(loop.at(-1)?.values?.output).toEqual([15]);
    const search = buildSimulationFrames({ kind: "program", scenario: "binary_search", a: [2, 5, 8, 12, 16, 23], target: 16 });
    expect(search.some((frame) => frame.label === "Check index 4")).toBe(true);
  });

  it("preserves language arithmetic semantics and isolates function locals", () => {
    const java = buildSimulationFrames({ language: "java", program: [{ op: "assign", variable: "result", expression: "5 / 2" }, { op: "print", expression: "result" }] });
    const python = buildSimulationFrames({ language: "python", program: [{ op: "assign", variable: "result", expression: "5 / 2" }, { op: "print", expression: "result" }] });
    expect(java.at(-1)?.values?.output).toEqual([2]);
    expect(python.at(-1)?.values?.output).toEqual([2.5]);

    const call = buildSimulationFrames({ language: "java", program: [{ op: "call", function: "double", parameters: ["value"], args: [5], body: [{ op: "assign", variable: "local", expression: "value + 1" }, { op: "return", expression: "local", assign_to: "answer" }] }, { op: "print", expression: "answer" }] });
    expect(call.at(-1)?.values?.output).toEqual([6]);
    expect(call.at(-1)?.values?.variables).not.toHaveProperty("value");
  });

  it("reports truncation and bounds errors instead of normal success", () => {
    const loop = buildSimulationFrames({ program: [{ op: "loop", condition: "true", body: [] }] });
    expect(loop.at(-1)?.tone).toBe("rose");
    expect(loop.at(-1)?.detail).toMatch(/truncated/i);
    const bounds = buildSimulationFrames({ program: [{ op: "assign", variable: "items", value: [1, 2] }, { op: "read", array: "items", index: 2 }] });
    expect(bounds.at(-1)?.detail).toMatch(/Bounds error/i);
  });

  it("applies SQL NULL rules, explicit join contracts and real object mutation", () => {
    const average = buildSimulationFrames({ operation: "aggregate", group_by: "dept_id", aggregate: "avg", value_column: "salary", tables: { employees: [{ dept_id: 1, salary: 50000 }, { dept_id: 1, salary: null }] } });
    expect(average.at(-1)?.values?.rows).toEqual([{ dept_id: 1, avg: 50000 }]);
    const missingContract = buildSimulationFrames({ operation: "join", tables: { employees: [{ id: 1 }], departments: [{ id: 1 }] } });
    expect(missingContract[0].tone).toBe("rose");
    const mutation = buildSimulationFrames({ stack: [{ name: "a", value: "ref → 0x1" }, { name: "b", value: "ref → 0x1" }], heap: [{ id: "obj", value: "old", address: "0x1", referencedBy: ["a", "b"] }], mutation: { object_id: "obj", value: "new" } });
    expect(mutation.at(-2)?.values).toMatchObject({ after: { value: "new" }, observers: ["a", "b"] });
  });

  it("marks loops that hit the trace safety cap as incomplete", () => {
    const frames = buildSimulationFrames({ program: [{ op: "loop", condition: "true", body: [] }] });
    expect(frames.at(-1)?.tone).toBe("rose");
    expect(frames.at(-1)?.detail).toMatch(/40-iteration safety limit/i);
    expect(frames.at(-1)?.label).not.toMatch(/Loop exits/);
  });

  it("stops when a loop initializer cannot be evaluated", () => {
    const frames = buildSimulationFrames({ program: [
      { op: "loop", initial: { op: "assign", variable: "count", expression: "unknown + 1" }, condition: "count < 2", body: [] },
      { op: "print", expression: '"continued"' },
    ] });
    expect(frames.at(-1)?.tone).toBe("rose");
    expect(frames.at(-1)?.values?.output).toEqual([]);
  });

  it("refuses binary-search and two-pointer traces on unsorted arrays", () => {
    for (const algorithm of ["binary_search", "two_pointer"]) {
      const frames = buildSimulationFrames({ algorithm, array: [1, 8, 3, 10], target: 11 });
      expect(frames[0].tone).toBe("rose");
      expect(frames[0].values?.supported).toBe(false);
      expect(frames[0].label).toBe("Sorted input required");
    }
  });
});
