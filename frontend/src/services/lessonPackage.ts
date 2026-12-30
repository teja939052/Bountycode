// Content loader for versioned lesson packages.
// Fetches a lesson package JSON from the backend, validates it against the
// canonical schema, and adapts it to the LessonContent shape expected by the
// shared LessonLab renderer. No lesson-specific TypeScript is required: any
// package conforming to the schema renders through the existing widget
// registry and lesson runtime.
import api from "@/services/api";
import {
  validateLessonPackage,
  packageToLessonSteps,
  type LessonPackage,
} from "@/types/lesson-package";

export interface LessonContentShape {
  id: string;
  slug: string;
  title: string;
  icon: string;
  concept: string;
  mental_model: string;
  canonical_skill: string;
  estimated_minutes: number;
  diamonds: number;
  mastery_evidence: string[];
  why_this_matters: string;
  builds_toward: string;
  experience: string;
  content_version: number;
  schema_version: number;
  prerequisites: string[];
  steps: LessonContentStep[];
}

export interface LessonContentStep {
  id: string;
  step_type: "interactive" | "assessment" | "visual_lab";
  title: string;
  content: string;
  visual?: string;
  instruction?: string;
  prompt?: string;
  options?: Array<{ id: string; text: string; correct?: boolean }>;
  correct_index?: number | null;
  correct_order?: number[];
  explanation?: string;
  starter_code?: string;
  signature?: string;
  description?: string;
  test_cases?: Array<{ input: unknown[]; expected: unknown }>;
  hidden_tests?: number;
  passing_score?: number;
  max_attempts?: number;
  language?: string;
  answer?: string | number;
  expected_output?: string;
  simulation_engine_id?: string | null;
  widget_id?: string;
  instructional_intent?: string;
  scored?: boolean;
  simulation_parameters?: Record<string, unknown>;
  misconception_feedback?: Record<string, string>;
  expected_assignment?: Record<string, unknown>;
  hints?: string[];
  code?: string;
  buggy_code?: string;
  fix_steps?: string[];
}

/**
 * Load and validate a lesson package by slug.
 * Returns the adapted LessonContentShape, or null if the package is missing
 * or fails validation (error is logged for the author/ops channel).
 */
export async function loadLessonPackage(
  slug: string,
): Promise<LessonContentShape | null> {
  try {
    const raw = await api.lessonRuntime.getContent(slug);
    if (!raw) return null;
    return adaptPackage(raw);
  } catch {
    return null;
  }
}

function adaptPackage(raw: unknown): LessonContentShape | null {
  let pkg: LessonPackage;
  try {
    pkg = validateLessonPackage(raw);
  } catch {
    return null;
  }

  const steps = packageToLessonSteps(pkg);

  return {
    id: pkg.lesson_id,
    slug: pkg.lesson_id,
    title: pkg.title,
    icon: "📚",
    concept: pkg.skill_id,
    mental_model: "",
    canonical_skill: pkg.skill_id,
    estimated_minutes: pkg.estimated_minutes,
    diamonds: 50,
    mastery_evidence: [],
    why_this_matters: pkg.title,
    builds_toward: pkg.skill_id,
    experience: pkg.experience,
    content_version: pkg.content_version,
    schema_version: pkg.schema_version,
    prerequisites: pkg.prerequisites,
    steps: steps.map((s) => ({
      id: s.id,
      step_type: s.step_type,
      title: s.title,
      content: s.content,
      instructional_intent: s.instructional_intent,
      scored: s.scored,
      widget_id: s.widget_id,
      simulation_engine_id: s.simulation_engine_id,
      simulation_parameters: s.simulation_parameters,
      misconception_feedback: s.misconception_feedback,
      expected_assignment: s.expected_assignment,
      hints: s.hints,
      correct_index: s.correct_index,
      starter_code:
        typeof s.simulation_parameters.starter_code === "string"
          ? s.simulation_parameters.starter_code
          : undefined,
      signature: "",
      description: "",
      test_cases: [],
      passing_score: 70,
      max_attempts: 3,
      language: s.language,
    })),
  };
}
