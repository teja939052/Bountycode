/**
 * Widget Registry - Maps canonical widget IDs to React components
 *
 * This registry connects the backend-defined widget types (in lesson_runtime.py)
 * to their React implementations. When a lesson step specifies a widget_id,
 * the LessonPlayer looks up the component here and renders it.
 */

import { lazy, Suspense } from "react";
import { WidgetRegistryEntry } from "./types";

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
