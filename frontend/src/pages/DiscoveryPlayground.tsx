import { useState, useCallback } from "react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";
import {
  WIDGET_REGISTRY,
  getWidgetsByCategory,
} from "@/components/widgets/widgetRegistry";

const CATEGORIES = [
  { id: "programming", label: "Programming", icon: "code" },
  { id: "dsa", label: "Data Structures & Algorithms", icon: "code-2" },
  { id: "aptitude", label: "Quantitative Aptitude", icon: "calculator" },
  { id: "reasoning", label: "Logical Reasoning", icon: "puzzle" },
  { id: "sql", label: "SQL & Databases", icon: "database" },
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

const DiscoveryPlayground = () => {
  const [selectedWidget, setSelectedWidget] = useState<string | null>(null);
  const [categoryFilter, setCategoryFilter] = useState<string | null>(null);

  const filteredWidgets = Object.entries(WIDGET_REGISTRY).filter(
    ([, entry]) => !categoryFilter || entry.category === categoryFilter
  );

  const selectWidget = useCallback((widgetId: string) => {
    setSelectedWidget(widgetId);
  }, []);

  return (
    <div className="min-h-screen bg-surface-base text-text-primary">
      <nav className="border-b border-border bg-surface-elevated sticky top-0 z-10">
        <div className="max-w-6xl mx-auto px-4 py-3">
          <div className="flex items-center gap-4 mb-3">
            <Button variant="ghost" size="sm" className="flex-1 flex justify-start">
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
                Select a laboratory to experiment with concepts interactively.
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
                    <span className="font-medium text-text-primary">{entry.description}</span>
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
          <div className="lg:w-2/3">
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
                <Card tone="coding" interactive className="border border-border">
                  <div className="p-6">
                    <div className="text-text-muted text-xs mb-4">
                      {WIDGET_REGISTRY[selectedWidget]?.category} laboratory
                    </div>
                    {/* Widget component will be rendered here via lazy loading */}
                    <div className="flex items-center justify-center min-h-[400px] bg-surface-light rounded-lg border border-dashed border-border text-text-muted">
                      <span>Laboratory component rendering area</span>
                    </div>
                    <div className="mt-4 p-4 rounded-lg border border-border bg-surface-light text-xs">
                      <p className="font-bold text-text-primary mb-2">Instructions:</p>
                      <p className="text-text-secondary">
                        {DESCRIPTIONS[selectedWidget] ||
                          "Explore this laboratory interactively. Configure parameters, make predictions, and observe transitions."}
                      </p>
                    </div>
                  </div>
                </Card>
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