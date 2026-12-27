/**
 * Widget Registry - Maps canonical widget IDs to React components
 *
 * This registry connects the backend-defined widget types (in lesson_runtime.py)
 * to their React implementations. When a lesson step specifies a widget_id,
 * the LessonPlayer looks up the component here and renders it.
 */

import { lazy } from "react";

// Lazy-load widgets to keep bundle size manageable
const MemoryPointer = lazy(() => import("./MemoryPointerLab"));
const ExecutionStepper = lazy(() => import("./ExecutionStepperLab"));
const BinarySearchLab = lazy(() => import("./BinarySearchLab"));
const MathSlider = lazy(() => import("./MathSlider"));
const ConstraintArranger = lazy(() => import("./ConstraintArranger"));
const TableManipulator = lazy(() => import("./TableManipulator"));
const NumericalEntry = lazy(() => import("./NumericalEntry"));
const DecisionCard = lazy(() => import("./DecisionCard"));
const CodeSandbox = lazy(() => import("./CodeSandbox"));
const ParsonsPuzzle = lazy(() => import("./ParsonsPuzzle"));
const ClozeTokens = lazy(() => import("./ClozeTokens"));
const TreeVisualizer = lazy(() => import("./TreeVisualizer"));
const CodeTracer = lazy(() => import("./CodeTracer"));
const SQLQueryBuilder = lazy(() => import("./SQLQueryBuilder"));
const TruthTable = lazy(() => import("./TruthTable"));
const VariableInspector = lazy(() => import("./VariableInspector"));
const MemoryLayout = lazy(() => import("./MemoryLayout"));
const StackVisualizer = lazy(() => import("./StackVisualizer"));
const QueueVisualizer = lazy(() => import("./QueueVisualizer"));
const HashTableVisualizer = lazy(() => import("./HashTableVisualizer"));
const GraphVisualizer = lazy(() => import("./GraphVisualizer"));
const RecursionTree = lazy(() => import("./RecursionTree"));
const BigOCalculator = lazy(() => import("./BigOCalculator"));
const DebugChallenge = lazy(() => import("./DebugChallenge"));
const CodeRefactor = lazy(() => import("./CodeRefactor"));
const FormulaSheet = lazy(() => import("./FormulaSheet"));
const AlgorithmVisualizer = lazy(() => import("./AlgorithmVisualizer"));

// New programming widgets
const ArrayManipulationLab = lazy(() => import("./ArrayManipulationLab"));
const ArrayLab = lazy(() => import("./ArrayLab"));
const DataStructureLab = lazy(() => import("./DataStructureLab"));
const MathLab = lazy(() => import("./MathLab"));
const SystemLab = lazy(() => import("./SystemLab"));
const NetworkLab = lazy(() => import("./NetworkLab"));
const GitLab = lazy(() => import("./GitLab"));
const LanguageLab = lazy(() => import("./LanguageLab"));
const InterviewLab = lazy(() => import("./InterviewLab"));
const DPDiscoveryLab = lazy(() => import("./DPDiscoveryLab"));
const PointerArithmeticLab = lazy(() => import("./POINTERLAB"));
const ProbabilityLab = lazy(() => import("./ProbabilityLab"));
const SQLLab = lazy(() => import("./SQLLab"));
const TreeLab = lazy(() => import("./TreeLab"));
const StackQueueLab = lazy(() => import("./StackQueueLab"));
const LinkedListLab = lazy(() => import("./LinkedListLab"));
const StackLab = lazy(() => import("./StackLab"));
const QueueLab = lazy(() => import("./QueueLab"));
const HashTableLab = lazy(() => import("./HashTableLab"));

// New DSA widgets
const GraphLab = lazy(() => import("./GraphLab"));
const SortingLab = lazy(() => import("./SortingLab"));
const DPLab = lazy(() => import("./DPLab"));
const RecursionLab = lazy(() => import("./RecursionLab"));

export interface WidgetRegistryEntry {
  component: React.ComponentType<any>;
  description: string;
  category: "programming" | "dsa" | "aptitude" | "reasoning" | "sql" | "internet" | "general";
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

  // Programming - code execution & debugging
  code_tracer: {
    component: CodeTracer,
    description: "Step-by-step code execution tracer with variable inspection",
    category: "programming",
  },
  debug_challenge: {
    component: DebugChallenge,
    description: "Find and fix bugs in code snippets",
    category: "programming",
  },
  code_refactor: {
    component: CodeRefactor,
    description: "Refactoring exercise - improve code quality",
    category: "programming",
  },
  variable_inspector: {
    component: VariableInspector,
    description: "Inspect variable state, type, and scope",
    category: "programming",
  },
  memory_layout: {
    component: MemoryLayout,
    description: "Visualize stack and heap memory layout",
    category: "programming",
  },

  // DSA - algorithms & structures
  stack_visualizer: {
    component: StackVisualizer,
    description: "Stack operations visualization",
    category: "dsa",
  },
  queue_visualizer: {
    component: QueueVisualizer,
    description: "Queue operations visualization",
    category: "dsa",
  },
  hash_table_visualizer: {
    component: HashTableVisualizer,
    description: "Hash table with buckets and collisions",
    category: "dsa",
  },
  graph_visualizer: {
    component: GraphVisualizer,
    description: "Graph nodes, edges, and traversal",
    category: "dsa",
  },
  recursion_tree: {
    component: RecursionTree,
    description: "Recursion call tree visualization",
    category: "dsa",
  },
  big_o_calculator: {
    component: BigOCalculator,
    description: "Time and space complexity reference",
    category: "dsa",
  },
  algorithm_visualizer: {
    component: AlgorithmVisualizer,
    description: "Step-by-step algorithm execution with array state",
    category: "dsa",
  },

  // SQL
  sql_query_builder: {
    component: SQLQueryBuilder,
    description: "Build and validate SQL queries against a schema",
    category: "sql",
  },

  // Reasoning
  truth_table: {
    component: TruthTable,
    description: "Truth table for boolean expressions",
    category: "reasoning",
  },

  // Aptitude
  formula_sheet: {
    component: FormulaSheet,
    description: "Searchable formula reference for quantitative aptitude",
    category: "aptitude",
  },

  // Programming - array & collections
  array_manipulation: {
    component: ArrayManipulationLab,
    description: "Array insert, delete, search, update with index tracking",
    category: "programming",
  },
  linked_list: {
    component: LinkedListLab,
    description: "Linked list traverse, insert, delete, search",
    category: "dsa",
  },
  stack_operations: {
    component: StackLab,
    description: "Stack push, pop, peek LIFO operations",
    category: "dsa",
  },
  queue_operations: {
    component: QueueLab,
    description: "Queue enqueue, dequeue, peek FIFO operations",
    category: "dsa",
  },
  hash_table: {
    component: HashTableLab,
    description: "Hash table with chaining, put/get/delete",
    category: "dsa",
  },

  // DSA - graph, sorting, DP, recursion
  graph_traversal: {
    component: GraphLab,
    description: "BFS and DFS graph traversal",
    category: "dsa",
  },
  sorting: {
    component: SortingLab,
    description: "Sorting algorithm visualization with comparisons and swaps",
    category: "dsa",
  },
  dynamic_programming: {
    component: DPLab,
    description: "Dynamic programming coin change bottom-up table",
    category: "dsa",
  },
  recursion: {
    component: RecursionLab,
    description: "Recursion call stack visualization for factorial",
    category: "dsa",
  },

  // Canonical lesson-package IDs. These aliases keep the backend content
  // contract stable while reusing the same visual components above.
  slider: { component: MathSlider, description: "Mathematical slider laboratory", category: "aptitude" },
  execution_lab: { component: ExecutionStepper, description: "Variables, conditions and loops laboratory", category: "programming" },
  memory_lab: { component: MemoryPointer, description: "Pointers, references and memory laboratory", category: "programming" },
  array_lab: { component: ArrayLab, description: "Array traversal and two-pointer laboratory", category: "programming" },
  data_structure_lab: { component: DataStructureLab, description: "Stack, queue, list and heap laboratory", category: "dsa" },
  math_lab: { component: MathLab, description: "Applied arithmetic laboratory", category: "aptitude" },
  constraint_lab: { component: ConstraintArranger, description: "Constraint reasoning laboratory", category: "reasoning" },
  relational_lab: { component: SQLLab, description: "Relational query laboratory", category: "sql" },
  system_lab: { component: SystemLab, description: "CPU scheduling laboratory", category: "programming" },
  network_lab: { component: NetworkLab, description: "Reference network request laboratory", category: "internet" },
  git_lab: { component: GitLab, description: "Git branching and merge laboratory", category: "programming" },
  language_lab: { component: LanguageLab, description: "Language construction laboratory", category: "general" },
  interview_lab: { component: InterviewLab, description: "Interview reasoning laboratory", category: "general" },
  sorting_lab: { component: SortingLab, description: "Sorting algorithm laboratory", category: "dsa" },
  dp_lab: { component: DPLab, description: "Dynamic programming table laboratory", category: "dsa" },
  graph_lab: { component: GraphLab, description: "Graph traversal laboratory", category: "dsa" },
  tree_lab: { component: TreeLab, description: "Tree operation laboratory", category: "dsa" },
  linked_list_lab: { component: LinkedListLab, description: "Linked-list operation laboratory", category: "dsa" },
  hash_table_lab: { component: HashTableLab, description: "Hash-table operation laboratory", category: "dsa" },
  stack_queue_lab: { component: StackQueueLab, description: "Stack and queue laboratory", category: "dsa" },
  sql_lab: { component: SQLLab, description: "SQL query laboratory", category: "sql" },
  recursion_lab: { component: RecursionLab, description: "Recursion call-stack laboratory", category: "dsa" },
  dp_discovery_lab: { component: DPDiscoveryLab, description: "Dynamic-programming discovery laboratory", category: "dsa" },
  pointer_arithmetic_lab: { component: PointerArithmeticLab, description: "C pointer-arithmetic laboratory", category: "programming" },
  probability_lab: { component: ProbabilityLab, description: "Probability sampling laboratory", category: "aptitude" },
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
