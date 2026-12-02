/**
 * Widget Registry - Maps canonical widget IDs to React components
 *
 * This registry connects the backend-defined widget types (in lesson_runtime.py)
 * to their React implementations. When a lesson step specifies a widget_id,
 * the LessonPlayer looks up the component here and renders it.
 */

import { lazy } from "react";

// Lazy-load widgets to keep bundle size manageable
const MemoryPointer = lazy(() => import("./widgets/MemoryPointerLab"));
const ExecutionStepper = lazy(() => import("./widgets/ExecutionStepperLab"));
const BinarySearchLab = lazy(() => import("./widgets/BinarySearchLab"));
const MathSlider = lazy(() => import("./widgets/MathSlider"));
const ConstraintArranger = lazy(() => import("./widgets/ConstraintArranger"));
const TableManipulator = lazy(() => import("./widgets/TableManipulator"));
const NumericalEntry = lazy(() => import("./widgets/NumericalEntry"));
const DecisionCard = lazy(() => import("./widgets/DecisionCard"));
const CodeSandbox = lazy(() => import("./widgets/CodeSandbox"));
const ParsonsPuzzle = lazy(() => import("./widgets/ParsonsPuzzle"));
const ClozeTokens = lazy(() => import("./widgets/ClozeTokens"));
const TreeVisualizer = lazy(() => import("./widgets/TreeVisualizer"));
const CodeTracer = lazy(() => import("./widgets/CodeTracer"));
const SQLQueryBuilder = lazy(() => import("./widgets/SQLQueryBuilder"));
const TruthTable = lazy(() => import("./widgets/TruthTable"));
const VariableInspector = lazy(() => import("./widgets/VariableInspector"));
const MemoryLayout = lazy(() => import("./widgets/MemoryLayout"));
const StackVisualizer = lazy(() => import("./widgets/StackVisualizer"));
const QueueVisualizer = lazy(() => import("./widgets/QueueVisualizer"));
const HashTableVisualizer = lazy(() => import("./widgets/HashTableVisualizer"));
const GraphVisualizer = lazy(() => import("./widgets/GraphVisualizer"));
const RecursionTree = lazy(() => import("./widgets/RecursionTree"));
const BigOCalculator = lazy(() => import("./widgets/BigOCalculator"));
const DebugChallenge = lazy(() => import("./widgets/DebugChallenge"));
const CodeRefactor = lazy(() => import("./widgets/CodeRefactor"));
const FormulaSheet = lazy(() => import("./widgets/FormulaSheet"));
const AlgorithmVisualizer = lazy(() => import("./widgets/AlgorithmVisualizer"));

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

  // Programming - code execution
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
