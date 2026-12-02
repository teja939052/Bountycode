/**
 * Universal Practice Rendering Architecture - Session 2
 * 
 * A shared, dynamic rendering system that composes practice experiences
 * from typed configurations instead of hardcoded pages.
 * 
 * Subject → Mode → Component → Configuration → Rendered Experience
 */

import { ReactNode } from "react";

// ─── Canonical subject catalog ─────────────────────────────────────

export const SUBJECT_CATALOG = {
  "coding": { label: "Programming", icon: "code", color: "text-brand-primary" },
  "dsa": { label: "DSA & Algorithms", icon: "layers", color: "text-brand-secondary" },
  "aptitude": { label: "Quantitative Aptitude", icon: "calculator", color: "text-brand-coral" },
  "reasoning": { label: "Logical Reasoning", icon: "puzzle", color: "text-brand-purple" },
  "verbal": { label: "Verbal Ability", icon: "book-open", color: "text-brand-green" },
  "sql": { label: "SQL & Databases", icon: "database", color: "text-brand-blue" },
  "os": { label: "Operating Systems", icon: "layers", color: "text-brand-orange" },
  "networks": { label: "Computer Networks", icon: "wifi", color: "text-brand-teal" },
  "pseudocode": { label: "Pseudocode", icon: "file-text", color: "text-brand-indigo" },
  "oop": { label: "OOP & Software Design", icon: "cube", color: "text-brand-pink" },
  "git": { label: "Git & Version Control", icon: "git-branch", color: "text-brand-red" },
  "interview": { label: "Interview Preparation", icon: "users", color: "text-brand-yellow" },
} as const;

export type SubjectId = keyof typeof SUBJECT_CATALOG;

// ─── Practice modes ─────────────────────────────────────────────────

export type PracticeMode =
  | "guided"      // Guided practice with progressive hints
  | "independent" // Independent practice, no hints
  | "diagnostic"  // Diagnostic assessment
  | "repair"      // Targeted repair mission
  | "retest"      // Independent unfamiliar retest
  | "timed"       // Timed practice session
  | "revision"    // Spaced repetition revision
  | "mixed"       // Mixed topic practice
  | "company"     // Company-specific practice
  | "mock";       // Full mock assessment

export const PRACTICE_MODES: Record<PracticeMode, { label: string; description: string }> = {
  guided: { label: "Guided Practice", description: "Learn with progressive hints and assistance" },
  independent: { label: "Independent Practice", description: "Practice on your own, no hints" },
  diagnostic: { label: "Diagnostic", description: "Assess your current ability" },
  repair: { label: "Targeted Repair", description: "Fix specific gaps and misconceptions" },
  retest: { label: "Unfamiliar Retest", description: "Verify understanding on a new problem" },
  timed: { label: "Timed Practice", description: "Practice under time pressure" },
  revision: { label: "Revision", description: "Spaced repetition review" },
  mixed: { label: "Mixed Practice", description: "Mix topics and difficulty levels" },
  company: { label: "Company Preparation", description: "Company-specific questions" },
  mock: { label: "Mock Assessment", description: "Full placement mock test" },
} as const;

// ─── Question response formats ──────────────────────────────────────

export type QuestionFormat =
  | "mcq"
  | "multi-select"
  | "coding"
  | "sql"
  | "numeric"
  | "short-answer"
  | "code-completion"
  | "code-rearrangement"
  | "output-prediction"
  | "debugging"
  | "diagramming"
  | "matching"
  | "drag-drop"
  | "pseudocode"
  | "essay";

// ─── Canonical activity identity ────────────────────────────────────

export interface ActivityIdentity {
  subject: SubjectId;
  topic: string;
  canonicalSkillId: string;
  lessonId?: string;
  questionId?: string;
  activityVersion: number;
  practiceMode: PracticeMode;
  questionFormat: QuestionFormat;
  language?: "python" | "c" | "cpp" | "java";
  company?: string;
  difficulty: "beginner" | "intermediate" | "advanced" | "placement";
  estimatedMinutes: number;
  prerequisiteSkills: string[];
  assistancePolicy: "full" | "progressive-hints" | "none";
  assistanceLevel: 0 | 1 | 2 | 3 | 4; // 0 = none, 4 = worked explanation
}

// ─── Component capability registry ─────────────────────────────────

export interface ComponentCapability {
  id: string;
  version: number;
  label: string;
  subjects: SubjectId[];
  modes: PracticeMode[];
  formats: QuestionFormat[];
  languages?: ("python" | "c" | "cpp" | "java")[];
  configurationSchema: Record<string, any>;
  defaultConfiguration: Record<string, any>;
  supportedActions: string[];
  publicState: Record<string, any>;
  simulationDependencies: string[];
  feedbackBehavior: "immediate" | "delayed" | "on-request" | "none";
  completionBehavior: "auto" | "manual" | "server-verified";
  accessibilityRequirements: string[];
  assessmentCompatible: boolean;
  workingExample: ReactNode;
  automatedTests: string[];
}

export interface ComponentRegistry {
  [capabilityId: string]: ComponentCapability;
}

// ─── Practice activity configuration ────────────────────────────────

export interface PracticeConfiguration {
  activity: ActivityIdentity;
  componentId: string;
  configuration: Record<string, any>;
  context?: {
    currentCode?: string;
    currentOutput?: string;
    errorMessage?: string;
    variables?: Record<string, any>;
    diagramRefs?: string[];
    simulationState?: Record<string, any>;
  };
  studentState?: {
    attempts: number;
    hintsUsed: number;
    timeSpentSeconds: number;
    previousScore?: number;
    misconceptions?: string[];
  };
}
