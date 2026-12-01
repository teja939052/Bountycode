import { Suspense, useState, useCallback } from "react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";
import { WIDGET_REGISTRY, getWidgetsByCategory, WidgetRegistryEntry } from "@/components/widgets/widgetRegistry";

const CATEGORIES = [
  { id: "programming", label: "Programming" },
  { id: "dsa", label: "Data Structures & Algorithms" },
  { id: "aptitude", label: "Quantitative Aptitude" },
  { id: "reasoning", label: "Logical Reasoning" },
  { id: "sql", label: "SQL & Databases" },
];

const DESCRIPTIONS: Record<string, string> = {
  execution_stepper: "Trace code execution step by step — observe variables, conditionals, loops, and output.",
  memory_pointer: "Visualize C memory model — pointers, dereferencing, pointer arithmetic, and array bounds.",
  sorting_lab: "Step through sorting algorithms — bubble, selection, insertion, merge, quick sort.",
  array_lab: "Explore array operations — traversal, linear search, two pointers, sliding window, prefix sums.",
  linked_list_lab: "Manipulate linked lists — insert, delete, reverse, search, cycle detection.",
  hash_table_lab: "Understand hash tables — chaining, linear probing, load factor, resizing.",
  tree_lab: "Work with binary trees — BST insert, delete, search, traverse, balance factors.",
  graph_lab: "Explore graph algorithms — BFS, DFS, Dijkstra, topological sort, MST.",
  recursion_lab: "Visualize recursion — call stack, base cases, return values, Tower of Hanoi.",
  dp_lab: "Learn dynamic programming — tabulation, state transitions, overlapping subproblems.",
  sql_lab: "Practice SQL — SELECT, WHERE, JOIN, GROUP BY, aggregates, subqueries.",
  stack_queue_lab: "Experiment with Stack, Queue, Deque — LIFO/FIFO, push, pop, peek.",
  math_slider: "Explore mathematical concepts — percentages, ratios, interest, profit/loss.",
};

// Default parameters for free exploration (not scored, no assessment)
const DEFAULT_PARAMETERS: Record<string, Record<string, unknown>> = {
  execution_stepper: {
    program: [
      { op: "assign", variable: "x", expression: { kind: "literal", value: 10 } },
      { op: "print", expression: { kind: "variable", name: "x" } },
    ],
  },
  memory_pointer: {
    array_size: 5,
    element_size: 4,
    base_address: 1000,
    initial_values: [10, 20, 30, 40, 50],
  },
  sorting_lab: {
    algorithm: "bubble_sort",
    array: [38, 27, 43, 3, 9],
  },
  array_lab: {
    algorithm: "traverse",
    array: [12, 7, 19, 3, 15, 28, 9, 22],
  },
  linked_list_lab: {
    operation: "traverse",
    initial_values: [10, 20, 30, 40, 50],
  },
  hash_table_lab: {
    capacity: 10,
    load_factor: 0.75,
    collision_strategy: "chaining",
  },
  tree_lab: {
    tree_type: "bst",
    operation: "insert",
    initial_values: [50, 30, 70, 20, 40],
    insert_value: 25,
  },
  graph_lab: {
    algorithm: "bfs",
    nodes: [
      { id: "A", value: "A", x: 100, y: 100, visited: false, distance: null, color: "#3b82f6" },
      { id: "B", value: "B", x: 250, y: 50, visited: false, distance: null, color: "#3b82f6" },
      { id: "C", value: "C", x: 250, y: 150, visited: false, distance: null, color: "#3b82f6" },
      { id: "D", value: "D", x: 400, y: 50, visited: false, distance: null, color: "#3b82f6" },
      { id: "E", value: "E", x: 400, y: 150, visited: false, distance: null, color: "#3b82f6" },
    ],
    edges: [
      { from: "A", to: "B", weight: 1, directed: false },
      { from: "A", to: "C", weight: 1, directed: false },
      { from: "B", to: "D", weight: 1, directed: false },
      { from: "C", to: "E", weight: 1, directed: false },
    ],
    start_node: "A",
  },
  recursion_lab: {
    function_type: "factorial",
    input_value: 4,
    max_depth: 10,
  },
  dp_lab: {
    problem_type: "fibonacci",
    n: 6,
  },
  sql_lab: {
    operation: "select",
    tables: {
      employees: [
        { id: 1, name: "Arun", dept_id: 10, salary: 50000 },
        { id: 2, name: "Priya", dept_id: 20, salary: 60000 },
        { id: 3, name: "Ravi", dept_id: 10, salary: 55000 },
      ],
    },
  },
  stack_queue_lab: {
    structure: "stack",
    max_size: 10,
    initial_values: [10, 20, 30],
  },
  math_slider: {
    problem_type: "percentage",
    base_value: 1000,
    percentage: 20,
  },
};

const PlaygroundWidgetRenderer = ({ widgetId }: { widgetId: string }) => {
  const entry = WIDGET_REGISTRY[widgetId];
  const WidgetComponent = entry?.component;

  const handleAction = useCallback(
    (action: string, payload: Record<string, unknown>) => {
      console.log(`[Playground] ${widgetId} action: ${action}`, payload);
    },
    [widgetId]
  );

  if (!WidgetComponent) {
    return (
      <Card tone="error" interactive>
        <div className="p-6 text-center">
          <h3 className="font-bold text-text-primary text-sm">Widget Not Available</h3>
          <p className="text-xs text-text-muted">
            The laboratory component for "{widgetId}" is not registered.
          </p>
        </div>
      </Card>
    );
  }

  return (
    <Card tone="coding" interactive>
      <Suspense
        fallback={
          <div className="h-96 flex items-center justify-center bg-surface-light rounded-lg border border-dashed border-border text-text-muted">
            <span>Loading laboratory…</span>
          </div>
        }
      >
        <WidgetComponent
          skillId={widgetId}
          sessionId={null}
          sessionStudentId={null}
          parameters={DEFAULT_PARAMETERS[widgetId] || {}}
          onAction={handleAction}
          className="w-full h-full"
        />
      </Suspense>
    </Card>
  );
};

const DiscoveryPlayground = () => {
  const [selectedWidget, setSelectedWidget] = useState<string | null>(null);
  const [categoryFilter, setCategoryFilter] = useState<string | null>(null);

  const filteredWidgets = Object.entries(WIDGET_REGISTRY).filter(
    ([, entry]) => !categoryFilter || entry.category === categoryFilter
  );

  const selectWidget = useCallback((widgetId: string) => {
    setSelectedWidget(widgetId);
  }, []);

  const navigateToAcademy = useCallback(() => {
    window.location.href = "/academy";
  }, []);

  return (
    <div className="min-h-screen bg-surface-base text-text-primary">
      <nav className="border-b border-border bg-surface-elevated sticky top-0 z-10">
        <div className="max-w-6xl mx-auto px-4 py-3">
          <div className="flex items-center gap-4 mb-3">
            <Button variant="ghost" size="sm" onClick={navigateToAcademy}>
              ← Back to Academy
            </Button>
          </div>
          <div className="flex gap-2 overflow-x-auto pb-2">
            <Button
              variant={categoryFilter === null ? "primary" : "outline"}
              size="xs"
              onClick={() => setCategoryFilter(null)}
            >
              All Laboratories
            </Button>
            {CATEGORIES.map((cat) => (
              <Button
                key={cat.id}
                variant={categoryFilter === cat.id ? "primary" : "outline"}
                size="xs"
                onClick={() => setCategoryFilter(cat.id)}
              >
                {cat.label}
              </Button>
            ))}
          </div>
        </div>
      </nav>

      <div className="max-w-6xl mx-auto px-4 py-8">
        <div className="flex flex-col lg:flex-row gap-8">
          {/* Laboratory Directory */}
          <div className="lg:w-1/3 space-y-4">
            <div className="p-4 rounded-lg border border-border bg-white">
              <h2 className="font-bold text-text-primary text-sm mb-3">Laboratory Directory</h2>
              <p className="text-xs text-text-muted mb-3">
                Select a laboratory to experiment interactively.
              </p>
              <div className="space-y-2">
                {filteredWidgets.map(([widgetId, entry]) => (
                  <Button
                    key={widgetId}
                    variant={selectedWidget === widgetId ? "primary" : "outline"}
                    size="xs"
                    className="w-full flex justify-start text-left"
                    onClick={() => selectWidget(widgetId)}
                  >
                    <span className="font-medium text-text-primary">
                      {entry.description}
                    </span>
                  </Button>
                ))}
                {filteredWidgets.length === 0 && (
                  <p className="text-xs text-text-muted text-center py-2">
                    No laboratories in this category.
                  </p>
                )}
              </div>
            </div>
          </div>

          {/* Laboratory Workspace */}
          <div className="lg:w-2/3 flex-1">
            {selectedWidget ? (
              <div className="space-y-4">
                <div className="flex items-center justify-between mb-4">
                  <h2 className="font-bold text-text-primary text-lg">
                    {WIDGET_REGISTRY[selectedWidget]?.description}
                  </h2>
                  <Button variant="outline" size="sm" onClick={() => setSelectedWidget(null)}>
                    Back to Directory
                  </Button>
                </div>
                <PlaygroundWidgetRenderer widgetId={selectedWidget} />
                <div className="p-4 rounded-lg border border-border bg-surface-light text-xs">
                  <p className="font-bold text-text-primary mb-2">Instructions:</p>
                  <p className="text-text-secondary">
                    {DESCRIPTIONS[selectedWidget] ||
                      "Explore this laboratory interactively. Configure parameters, make predictions, and observe transitions."}
                  </p>
                  <p className="text-[10px] text-text-muted mt-2 italic">
                    Free exploration does not award independent mastery.
                  </p>
                </div>
              </div>
            ) : (
              <div className="flex flex-col items-center justify-center min-h-[400px] text-center">
                <div className="w-16 h-16 rounded-full bg-surface-light flex items-center justify-center mb-4">
                  <svg className="w-8 h-8 text-text-muted" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M13 10V3L4 14h7v7l9-11h-7z" />
                  </svg>
                </div>
                <h3 className="font-bold text-text-primary text-lg mb-2">Select a Laboratory</h3>
                <p className="text-text-muted max-w-xs">
                  Choose a laboratory from the directory to begin interactive exploration.
                  Free exploration does not award independent mastery.
                </p>
              </div>
            )}
          </div>
        </div>

        {/* Footer note */}
        <div className="mt-12 p-4 rounded-lg border border-border bg-surface-light">
          <p className="text-xs text-text-muted">
            <span className="font-bold text-text-primary">Discovery Playground:</span>{" "}
            All laboratories reuse the same simulation engines as the lesson runtime. Your
            interactions here are for exploration only — no mastery or progress is recorded.
          </p>
        </div>
      </div>
    </div>
  );
};

export default DiscoveryPlayground;