/**
 * Widget Registry - Maps canonical widget IDs to React components
 *
 * This registry connects the backend-defined widget types (in lesson_runtime.py)
 * to their React implementations. When a lesson step specifies a widget_id,
 * the LessonPlayer looks up the component here and renders it.
 */

import { lazy, Suspense } from "react";
import SortingLab from "./SortingLab";

// Lazy-load widgets to keep bundle size manageable
// Widgets that use named (non-default) exports resolve them explicitly.
const MemoryPointer = lazy(() =>
  import("./MemoryPointerLab").then((m) => ({ default: m.CMemoryLab as any })),
);
const ExecutionStepper = lazy(() =>
  import("./ExecutionStepperLab").then((m) => ({ default: m.ExecutionStepperLab as any })),
);
const BinarySearchLab = lazy(() =>
  import("./BinarySearchLab").then((m) => ({ default: m.BinarySearchLab as any })),
);
const MathSlider = lazy(() =>
  import("./MathSlider").then((m) => ({ default: m.MathSlider as any })),
);
const ConstraintArranger = lazy(() => import("./ConstraintArranger"));
const TableManipulator = lazy(() => import("./TableManipulator"));
const NumericalEntry = lazy(() => import("./NumericalEntry"));
const DecisionCard = lazy(() => import("./DecisionCard"));
const CodeSandbox = lazy(() => import("./CodeSandbox"));
const ParsonsPuzzle = lazy(() => import("./ParsonsPuzzle"));
const ClozeTokens = lazy(() => import("./ClozeTokens"));
const TreeVisualizer = lazy(() => import("./TreeVisualizer"));
const StackQueueLab = lazy(() => import("./StackQueueLab").then((m) => ({ default: m.default as any })));
const ArrayLab = lazy(() => import("./ArrayLab").then((m) => ({ default: m.default as any })));
const LinkedListLab = lazy(() => import("./LinkedListLab").then((m) => ({ default: m.default as any })));
const HashTableLab = lazy(() => import("./HashTableLab").then((m) => ({ default: m.default as any })));
const TreeLab = lazy(() => import("./TreeLab").then((m) => ({ default: m.default as any })));
const GraphLab = lazy(() => import("./GraphLab").then((m) => ({ default: m.default as any })));
const RecursionLab = lazy(() => import("./RecursionLab").then((m) => ({ default: m.default as any })));
const DPLab = lazy(() => import("./DPLab").then((m) => ({ default: m.default as any })));
const SQLLab = lazy(() => import("./SQLLab").then((m) => ({ default: m.default as any })));
const DPDiscoveryLab = lazy(() => import("./DPDiscoveryLab").then((m) => ({ default: m.default as any })));
const PointerLab = lazy(() => import("./POINTERLAB").then((m) => ({ default: m.POINTERLAB as any })));
const ProbabilityLab = lazy(() => import("./ProbabilityLab").then((m) => ({ default: m.default as any })));

export interface WidgetRegistryEntry {
  component: React.ComponentType<any>;
  description: string;
  category:
    | "programming"
    | "dsa"
    | "aptitude"
    | "reasoning"
    | "sql"
    | "internet"
    | "general";
}

export const WIDGET_REGISTRY: Record<string, WidgetRegistryEntry> = {
  // Programming widgets
  decision_card: {
    component: DecisionCard,
    description: "Decision card for multiple choice and prediction",
    category: "programming",
  },
  numerical_entry: {
    component: NumericalEntry,
    description: "Numerical entry for mathematical answers",
    category: "programming",
  },
  code_sandbox: {
    component: CodeSandbox,
    description: "Code sandbox for writing and testing code",
    category: "programming",
  },
  cloze_tokens: {
    component: ClozeTokens,
    description: "Cloze tokens for fill-in-the-blank exercises",
    category: "programming",
  },
  parsons_puzzle: {
    component: ParsonsPuzzle,
    description: "Parsons puzzle for code ordering",
    category: "programming",
  },

  // Memory & pointer widgets
  memory_pointer: {
    component: MemoryPointer,
    description: "Memory pointer laboratory for C pointers and memory",
    category: "programming",
  },
  execution_stepper: {
    component: ExecutionStepper,
    description: "Execution stepper for tracing code execution",
    category: "programming",
  },

  // DSA widgets
  array_manipulation: {
    component: BinarySearchLab,
    description: "Array manipulation for DSA algorithms",
    category: "dsa",
  },
  binary_search: {
    component: BinarySearchLab,
    description: "Binary search laboratory",
    category: "dsa",
  },
  tree_visualizer: {
    component: TreeVisualizer,
    description: "Tree visualization for tree algorithms",
    category: "dsa",
  },

  // Aptitude widgets
  math_slider: {
    component: MathSlider,
    description: "Mathematical slider for aptitude problems",
    category: "aptitude",
  },

  // Reasoning widgets
  constraint_puzzle: {
    component: ConstraintArranger,
    description: "Constraint arrangement puzzle for logical reasoning",
    category: "reasoning",
  },

  // SQL widgets
  table_manipulation: {
    component: TableManipulator,
    description: "Table manipulation for SQL queries",
    category: "sql",
  },

  // General
  table_manipulator: {
    component: TableManipulator,
    description: "Table manipulation for relational data",
    category: "general",
  },

  // DSA visual laboratories
  sorting_lab: {
    component: SortingLab,
    description: "Interactive sorting laboratory (bubble, selection, insertion, merge, quick sort)",
    category: "dsa",
  },

  // Array & algorithm laboratories
  stack_queue_lab: {
    component: StackQueueLab,
    description: "Stack, Queue, and Deque laboratory with LIFO/FIFO visualization",
    category: "dsa",
  },
  array_lab: {
    component: ArrayLab,
    description: "Array laboratory (traversal, linear search, two pointers, sliding window, prefix sums, insert/delete)",
    category: "dsa",
  },
  linked_list_lab: {
    component: LinkedListLab,
    description: "Linked list laboratory (insert, delete, reverse, search, cycle detection)",
    category: "dsa",
  },
  hash_table_lab: {
    component: HashTableLab,
    description: "Hash table laboratory (chaining, linear probing, load factor, resizing)",
    category: "dsa",
  },
  tree_lab: {
    component: TreeLab,
    description: "Tree laboratory (BST, AVL, heap - insert, delete, search, traverse, balance)",
    category: "dsa",
  },
  graph_lab: {
    component: GraphLab,
    description: "Graph laboratory (BFS, DFS, Dijkstra, topological sort, MST Prim/Kruskal)",
    category: "dsa",
  },
  recursion_lab: {
    component: RecursionLab,
    description: "Recursion laboratory (call stack, base cases, memoization, Tower of Hanoi)",
    category: "dsa",
  },
  dp_lab: {
    component: DPLab,
    description: "Dynamic programming laboratory (fibonacci, knapsack, LCS, LIS, coin change, edit distance)",
    category: "dsa",
  },

  // SQL laboratory
  sql_lab: {
    component: SQLLab,
    description: "SQL laboratory (SELECT, WHERE, JOIN, GROUP BY, subqueries)",
    category: "sql",
  },

  // Advanced interactive laboratories
  dp_discovery_lab: {
    component: DPDiscoveryLab,
    description: "DP table construction laboratory — students build DP tables cell by cell",
    category: "dsa",
  },
  pointer_arithmetic_lab: {
    component: PointerLab,
    description: "C pointer arithmetic laboratory — allocate, assign, dereference, increment/decrement",
    category: "programming",
  },
  probability_lab: {
    component: ProbabilityLab,
    description: "Probability experimentation laboratory — draw balls, compare theoretical vs experimental",
    category: "aptitude",
  },
};

export function getWidget(widgetId: string): WidgetRegistryEntry | undefined {
  return WIDGET_REGISTRY[widgetId];
}

export function getAllWidgets(): WidgetRegistryEntry[] {
  return Object.values(WIDGET_REGISTRY);
}

export function getWidgetsByCategory(category: string): WidgetRegistryEntry[] {
  return Object.values(WIDGET_REGISTRY).filter((w) => w.category === category);
}