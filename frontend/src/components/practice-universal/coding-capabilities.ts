/**
 * Coding Workspace Component Capabilities - Session 2 Workstream B
 * 
 * Reusable components for programming practice across C, C++, Python, Java.
 * Registered with the Universal Practice Renderer.
 */

import { useCallback, useEffect, useMemo, useState } from "react";
import { Play, RotateCcw, Copy, Terminal, Bot, Sparkles, CheckCircle2, XCircle, ArrowRight, Clock } from "lucide-react";
import api from "@/services/api";
import { ComponentCapability, ActivityIdentity, PracticeConfiguration, PracticeMode } from "./types";
import { Button } from "@/design-system/Button";
import { Card } from "@/design-system/Card";

// ─── Code Editor Component Capability ─────────────────────────────────

const codeEditorCapability: ComponentCapability = {
  id: "coding.editor",
  version: 1,
  label: "Code Editor",
  subjects: ["coding", "dsa", "pseudocode"],
  modes: ["guided", "independent", "diagnostic", "repair", "retest", "timed", "company", "mock"],
  formats: ["coding", "code-completion", "code-rearrangement", "debugging", "output-prediction"],
  languages: ["python", "c", "cpp", "java"],
  configurationSchema: {
    starterCode: { type: "string", description: "Initial code in the editor" },
    language: { type: "string", enum: ["python", "c", "cpp", "java"] },
    fontSize: { type: "number", default: 14 },
    wrapLines: { type: "boolean", default: true },
    showLineNumbers: { type: "boolean", default: true },
    theme: { type: "string", default: "light" },
  },
  defaultConfiguration: {
    starterCode: "",
    language: "python",
    fontSize: 14,
    wrapLines: true,
    showLineNumbers: true,
    theme: "light",
  },
  supportedActions: ["write-code", "run-code", "submit-code", "copy-code", "reset-code"],
  publicState: { code: "", language: "python", cursorPosition: { line: 0, column: 0 } },
  simulationDependencies: [],
  feedbackBehavior: "immediate",
  completionBehavior: "server-verified",
  accessibilityRequirements: ["keyboard-navigation", "screen-reader", "color-contrast"],
  assessmentCompatible: true,
  workingExample: null as any,
  automatedTests: ["editor-accepts-input", "language-switching", "code-persistence"],
};

// ─── Public Test Runner Component Capability ──────────────────────────

const publicTestRunnerCapability: ComponentCapability = {
  id: "coding.public-tests",
  version: 1,
  label: "Public Test Runner",
  subjects: ["coding", "dsa"],
  modes: ["guided", "independent", "diagnostic", "repair", "retest", "timed"],
  formats: ["coding", "debugging"],
  languages: ["python", "c", "cpp", "java"],
  configurationSchema: {
    testCases: { type: "array", items: { type: "object" } },
    showExpectedOutput: { type: "boolean", default: true },
    autoRun: { type: "boolean", default: false },
    timeLimitSeconds: { type: "number", default: 10 },
  },
  defaultConfiguration: {
    testCases: [],
    showExpectedOutput: true,
    autoRun: false,
    timeLimitSeconds: 10,
  },
  supportedActions: ["run-tests", "view-results", "compare-output"],
  publicState: { results: [], passed: 0, total: 0, executionTime: 0 },
  simulationDependencies: [],
  feedbackBehavior: "immediate",
  completionBehavior: "server-verified",
  accessibilityRequirements: ["keyboard-navigation", "screen-reader"],
  assessmentCompatible: true,
  workingExample: null as any,
  automatedTests: ["test-execution", "result-parsing", "output-comparison"],
};

// ─── Progressive Hint Component Capability ────────────────────────────

const progressiveHintCapability: ComponentCapability = {
  id: "tutor.progressive-hints",
  version: 1,
  label: "Progressive Hints",
  subjects: ["coding", "dsa", "aptitude", "sql", "reasoning", "verbal"],
  modes: ["guided", "repair"],
  formats: ["coding", "mcq", "numeric", "sql", "short-answer"],
  languages: [],
  configurationSchema: {
    maxHints: { type: "number", default: 4 },
    hintLevel: { type: "number", default: 0, minimum: 0, maximum: 4 },
    hintTexts: { type: "array", items: { type: "string" } },
    assistancePolicy: { type: "string", enum: ["full", "progressive-hints", "none"] },
  },
  defaultConfiguration: {
    maxHints: 4,
    hintLevel: 0,
    hintTexts: [],
    assistancePolicy: "progressive-hints",
  },
  supportedActions: ["request-hint", "next-hint-level", "view-solution-when-permitted"],
  publicState: { hintsUsed: 0, currentLevel: 0, hintsRemaining: 4 },
  simulationDependencies: [],
  feedbackBehavior: "on-request",
  completionBehavior: "manual",
  accessibilityRequirements: ["keyboard-navigation", "screen-reader"],
  assessmentCompatible: false,
  workingExample: null as any,
  automatedTests: ["hint-level-progression", "hints-remaining-count", "assistance-policy-enforcement"],
};

// ─── Complexity Analysis Component Capability ─────────────────────────

const complexityAnalysisCapability: ComponentCapability = {
  id: "coding.complexity-analysis",
  version: 1,
  label: "Complexity Analysis",
  subjects: ["dsa", "coding"],
  modes: ["independent", "guided", "retest"],
  formats: ["coding"],
  languages: ["python", "c", "cpp", "java"],
  configurationSchema: {
    showTimeComplexity: { type: "boolean", default: true },
    showSpaceComplexity: { type: "boolean", default: true },
    suggestedApproaches: { type: "array", items: { type: "object" } },
  },
  defaultConfiguration: {
    showTimeComplexity: true,
    showSpaceComplexity: true,
    suggestedApproaches: [],
  },
  supportedActions: ["view-complexity", "compare-approaches"],
  publicState: { timeComplexity: "", spaceComplexity: "", approaches: [] },
  simulationDependencies: [],
  feedbackBehavior: "on-request",
  completionBehavior: "manual",
  accessibilityRequirements: ["keyboard-navigation"],
  assessmentCompatible: false,
  workingExample: null as any,
  automatedTests: ["complexity-display", "approach-comparison"],
};

// ─── Register all coding capabilities ─────────────────────────────────

import { registerCapability } from "./UniversalPracticeRenderer";

registerCapability(codeEditorCapability);
registerCapability(publicTestRunnerCapability);
registerCapability(progressiveHintCapability);
registerCapability(complexityAnalysisCapability);

export { codeEditorCapability, publicTestRunnerCapability, progressiveHintCapability, complexityAnalysisCapability };
