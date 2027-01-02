// Lesson package types — mirrors backend/app/content/lesson_package.py
// The frontend trusts nothing from the network; packages are validated at the
// boundary before being handed to the student renderer. Scored activities carry
// no correct answer; they reference a private assessment_ref resolved
// server-side. No external validation dependency is required here so content
// work can proceed without adding packages.

export const EXPERIENCE_TEMPLATES = [
  "discovery_lab",
  "concept_journey",
  "practice_arena",
  "assessment",
  "repair_revision",
  "personalized_journey",
] as const;

export type ExperienceTemplate = (typeof EXPERIENCE_TEMPLATES)[number];

export const INSTRUCTIONAL_INTENTS = [
  "discover",
  "predict",
  "construct",
  "debug",
  "compare",
  "transfer",
  "retrieve",
] as const;

export type InstructionalIntent = (typeof INSTRUCTIONAL_INTENTS)[number];

export const WIDGET_TYPES = [
  "decision_card",
  "numerical_entry",
  "slider",
  "math_slider",
  "parsons_puzzle",
  "cloze_tokens",
  "execution_stepper",
  "array_manipulation",
  "table_manipulation",
  "code_sandbox",
  "constraint_puzzle",
  "memory_pointer",
  "sorting_lab",
  "execution_lab",
  "memory_lab",
  "array_lab",
  "data_structure_lab",
  "math_lab",
  "constraint_lab",
  "relational_lab",
  "system_lab",
  "network_lab",
  "git_lab",
  "language_lab",
  "interview_lab",
] as const;

export type WidgetId = (typeof WIDGET_TYPES)[number];

export const SIMULATION_ENGINE_TYPES = [
  "programming_state_v1",
  "array_algorithm_v1",
  "mathematical_v1",
  "relational_table_v1",
  "constraint_v1",
  "c_memory_v1",
] as const;

export type SimulationEngineId = (typeof SIMULATION_ENGINE_TYPES)[number];

export interface Activity {
  id: string;
  intent: InstructionalIntent;
  widget_id: WidgetId;
  simulation_engine_id?: SimulationEngineId | null;
  scored: boolean;
  objective: string;
  parameters: Record<string, unknown>;
  allowed_actions: string[];
  assessment_ref?: string | null;
  hints: string[];
  misconception_ids: string[];
  completion_condition?: string | null;
  personalization_metadata: Record<string, unknown>;
}

export interface LessonPackage {
  schema_version: number;
  lesson_id: string;
  content_version: number;
  skill_id: string;
  title: string;
  estimated_minutes: number;
  experience: ExperienceTemplate;
  activities: Activity[];
  hints: string[];
  misconception_ids: string[];
  completion_condition?: string | null;
  personalization_metadata: Record<string, unknown>;
  prerequisites: string[];
}

export interface PackageValidationError {
  lesson_id: string;
  activity_id: string | null;
  field_path: string;
  category: string;
  message: string;
  expected: string | null;
}

function isString(v: unknown): v is string {
  return typeof v === "string";
}

function isBoolean(v: unknown): v is boolean {
  return typeof v === "boolean";
}

function isNumber(v: unknown): v is number {
  return typeof v === "number";
}

function isPlainObject(v: unknown): v is Record<string, unknown> {
  return typeof v === "object" && v !== null && !Array.isArray(v);
}

// Mirrors the backend scored-activity privacy contract. Reject rather than
// dropping fields and accidentally treating a malformed package as usable.
const PRIVATE_SCORED_PARAMETERS = new Set([
  "answer", "answers", "correct", "correct_index", "correct_answer", "correct_order",
  "correct_option_id", "correct_option_ids", "expected_assignment", "expected_output",
  "expected_result", "expected_query", "schema_ddl", "seed_inserts", "formative_sql_labs",
  "expected_answer", "hidden_testcases", "hidden_test_cases", "private_data", "solution",
  "solutions", "private_solution", "private_solutions", "answer_key", "grading_key",
  "misconception_feedback", "fix_steps", "correctIndex", "tests", "correctAnswer",
  "correctOrder", "hiddenTests", "hiddenTestCases", "expected_failure", "reference_solution",
  "deterministic_answer_key", "correct_answers", "answer_keys", "private_tests", "grading",
  "is_correct", "isCorrect", "test_cases", "rubric", "correct_option", "expected_value",
  "expected", "explanation", "hidden_tests", "feedback",
]);

function hasPrivateScoredParameters(value: unknown): boolean {
  if (Array.isArray(value)) return value.some(hasPrivateScoredParameters);
  return isPlainObject(value) && Object.entries(value).some(([key, child]) =>
    PRIVATE_SCORED_PARAMETERS.has(key) || hasPrivateScoredParameters(child));
}

function isArrayOfStrings(v: unknown): v is string[] {
  return Array.isArray(v) && v.every(isString);
}

function oneOf<T>(allowed: readonly T[], value: unknown): value is T {
  return allowed.includes(value as T);
}

function requiredString(
  obj: Record<string, unknown>,
  key: string,
): string | null {
  const v = obj[key];
  if (!isString(v) || v.length === 0) {
    return null;
  }
  return v;
}

function requiredNumber(
  obj: Record<string, unknown>,
  key: string,
): number | null {
  const v = obj[key];
  if (!isNumber(v)) {
    return null;
  }
  return v;
}

function validateActivity(
  act: unknown,
  index: number,
): { ok: Activity; errors: PackageValidationError[] } {
  const errors: PackageValidationError[] = [];
  const prefix = `activities[${index}]`;
  if (!isPlainObject(act)) {
    errors.push({
      lesson_id: "",
      activity_id: String(index),
      field_path: prefix,
      category: "schema",
      message: "activity must be an object",
      expected: "an activity object",
    });
    return {
      ok: {
        id: String(index),
        intent: "discover",
        widget_id: "decision_card",
        scored: false,
        objective: "",
        parameters: {},
        allowed_actions: [],
        hints: [],
        misconception_ids: [],
        personalization_metadata: {},
      },
      errors,
    };
  }

  const id = requiredString(act, "id");
  if (!id) {
    errors.push({
      lesson_id: "",
      activity_id: String(index),
      field_path: `${prefix}.id`,
      category: "schema",
      message: "activity.id is required",
      expected: "non-empty string",
    });
  }

  const intent = act["intent"];
  if (!oneOf(INSTRUCTIONAL_INTENTS, intent)) {
    errors.push({
      lesson_id: "",
      activity_id: id ?? String(index),
      field_path: `${prefix}.intent`,
      category: "intent",
      message: `unknown intent '${String(intent)}'`,
      expected: `one of ${JSON.stringify(INSTRUCTIONAL_INTENTS)}`,
    });
  }

  const widgetId = act["widget_id"];
  if (!oneOf(WIDGET_TYPES, widgetId)) {
    errors.push({
      lesson_id: "",
      activity_id: id ?? String(index),
      field_path: `${prefix}.widget_id`,
      category: "widget",
      message: `unknown widget_id '${String(widgetId)}'`,
      expected: `one of ${JSON.stringify(WIDGET_TYPES)}`,
    });
  }

  const engineId = act["simulation_engine_id"];
  if (engineId !== undefined && engineId !== null) {
    if (!oneOf(SIMULATION_ENGINE_TYPES, engineId)) {
      errors.push({
        lesson_id: "",
        activity_id: id ?? String(index),
        field_path: `${prefix}.simulation_engine_id`,
        category: "engine",
        message: `unknown simulation_engine_id '${String(engineId)}'`,
        expected: `one of ${JSON.stringify(SIMULATION_ENGINE_TYPES)}`,
      });
    }
  }

  const scored = act["scored"];
  if (!isBoolean(scored)) {
    errors.push({
      lesson_id: "",
      activity_id: id ?? String(index),
      field_path: `${prefix}.scored`,
      category: "schema",
      message: "activity.scored is required",
      expected: "boolean",
    });
  }

  const assessmentRef = act["assessment_ref"];
  if (scored === true && (!isString(assessmentRef) || assessmentRef.length === 0)) {
    errors.push({
      lesson_id: "",
      activity_id: id ?? String(index),
      field_path: `${prefix}.assessment_ref`,
      category: "scoring",
      message: "scored activity must reference a private assessment_ref",
      expected: "non-empty assessment_ref resolved server-side",
    });
  }
  if (scored === false && assessmentRef !== undefined && assessmentRef !== null) {
    errors.push({
      lesson_id: "",
      activity_id: id ?? String(index),
      field_path: `${prefix}.assessment_ref`,
      category: "scoring",
      message: "unscored activity must not reference an assessment_ref",
      expected: "null",
    });
  }

  const params = act["parameters"];
  if (scored === true && (hasPrivateScoredParameters(params) || hasPrivateScoredParameters(act["personalization_metadata"]))) {
    errors.push({
      lesson_id: "",
      activity_id: id ?? String(index),
      field_path: `${prefix}.parameters`,
      category: "scoring",
      message: "scored activity contains private grading parameters",
      expected: "public prompts and choices only",
    });
  }
  if (params !== undefined && !isPlainObject(params)) {
    errors.push({
      lesson_id: "",
      activity_id: id ?? String(index),
      field_path: `${prefix}.parameters`,
      category: "schema",
      message: "activity.parameters must be an object",
      expected: "record<string, unknown>",
    });
  }

  const actions = act["allowed_actions"];
  if (actions !== undefined && !isArrayOfStrings(actions)) {
    errors.push({
      lesson_id: "",
      activity_id: id ?? String(index),
      field_path: `${prefix}.allowed_actions`,
      category: "schema",
      message: "activity.allowed_actions must be an array of strings",
      expected: "string[]",
    });
  }

  return {
    ok: {
      id: id ?? String(index),
      intent: (intent ?? "discover") as InstructionalIntent,
      widget_id: (widgetId ?? "decision_card") as WidgetId,
      simulation_engine_id:
        engineId === undefined || engineId === null
          ? undefined
          : (engineId as SimulationEngineId),
      scored: scored === true,
      objective: isString(act["objective"]) ? act["objective"] : "",
      parameters: isPlainObject(act["parameters"]) ? act["parameters"] : {},
      allowed_actions: isArrayOfStrings(act["allowed_actions"])
        ? act["allowed_actions"]
        : [],
      assessment_ref: isString(assessmentRef) ? assessmentRef : undefined,
      hints: isArrayOfStrings(act["hints"]) ? act["hints"] : [],
      misconception_ids: isArrayOfStrings(act["misconception_ids"])
        ? act["misconception_ids"]
        : [],
      completion_condition: isString(act["completion_condition"])
        ? act["completion_condition"]
        : undefined,
      personalization_metadata: isPlainObject(act["personalization_metadata"])
        ? act["personalization_metadata"]
        : {},
    },
    errors,
  };
}

/**
 * Validate a raw lesson package at runtime. Returns the typed package on
 * success, or throws with structured field-path errors on failure.
 * Scored activities must carry an assessment_ref; correct answers never appear
 * in the downloadable package.
 */
export function validateLessonPackage(raw: unknown): LessonPackage {
  const errors: PackageValidationError[] = [];
  if (!isPlainObject(raw)) {
    throw new Error("lesson package must be an object");
  }

  const schemaVersion = raw["schema_version"];
  if (schemaVersion !== undefined && schemaVersion !== 1) {
    errors.push({
      lesson_id: "",
      activity_id: null,
      field_path: "schema_version",
      category: "schema",
      message: "unsupported student lesson package schema version",
      expected: "1",
    });
  }

  const lessonId = requiredString(raw, "lesson_id");
  if (!lessonId) {
    errors.push({
      lesson_id: "",
      activity_id: null,
      field_path: "lesson_id",
      category: "schema",
      message: "lesson_id is required",
      expected: "non-empty string",
    });
  }

  const contentVersion = raw["content_version"];
  if (
    contentVersion !== undefined &&
    (!Number.isInteger(contentVersion) || (contentVersion as number) < 1)
  ) {
    errors.push({
      lesson_id: lessonId ?? "",
      activity_id: null,
      field_path: "content_version",
      category: "schema",
      message: "content_version must be a positive integer",
      expected: "integer >= 1",
    });
  }

  const skillId = requiredString(raw, "skill_id");
  if (!skillId) {
    errors.push({
      lesson_id: lessonId ?? "",
      activity_id: null,
      field_path: "skill_id",
      category: "schema",
      message: "skill_id is required",
      expected: "non-empty string",
    });
  }

  const title = requiredString(raw, "title");
  if (!title) {
    errors.push({
      lesson_id: lessonId ?? "",
      activity_id: null,
      field_path: "title",
      category: "schema",
      message: "title is required",
      expected: "non-empty string",
    });
  }

  const estimatedMinutes = requiredNumber(raw, "estimated_minutes");
  if (!Number.isInteger(estimatedMinutes) || !estimatedMinutes || estimatedMinutes <= 0) {
    errors.push({
      lesson_id: lessonId ?? "",
      activity_id: null,
      field_path: "estimated_minutes",
      category: "schema",
      message: "estimated_minutes must be a positive integer",
      expected: "integer > 0",
    });
  }

  const experience = raw["experience"];
  if (!oneOf(EXPERIENCE_TEMPLATES, experience)) {
    errors.push({
      lesson_id: lessonId ?? "",
      activity_id: null,
      field_path: "experience",
      category: "schema",
      message: `unknown experience '${String(experience)}'`,
      expected: `one of ${JSON.stringify(EXPERIENCE_TEMPLATES)}`,
    });
  }

  const activities = raw["activities"];
  if (!Array.isArray(activities) || activities.length === 0) {
    errors.push({
      lesson_id: lessonId ?? "",
      activity_id: null,
      field_path: "activities",
      category: "schema",
      message: "activities must be a non-empty array",
      expected: "activity[]",
    });
  }

  if (errors.length > 0) {
    throw new Error(
      `Lesson package validation failed: ${errors.length} error(s)`,
    );
  }

  const validatedActivities: Activity[] = [];
  const activityErrors: PackageValidationError[] = [];
  for (let i = 0; i < (activities as unknown[]).length; i++) {
    const result = validateActivity((activities as unknown[])[i], i);
    validatedActivities.push(result.ok);
    activityErrors.push(...result.errors);
  }

  const seenIds = new Set<string>();
  for (const [index, activity] of validatedActivities.entries()) {
    if (seenIds.has(activity.id)) {
      activityErrors.push({
        lesson_id: lessonId ?? "",
        activity_id: activity.id,
        field_path: `activities[${index}].id`,
        category: "duplicate",
        message: `duplicate activity id '${activity.id}'`,
        expected: "a unique activity id within the lesson",
      });
    }
    seenIds.add(activity.id);
  }

  const allErrors = [...errors, ...activityErrors].map((e) => ({
    ...e,
    lesson_id: e.lesson_id || (lessonId ?? ""),
  }));

  if (allErrors.length > 0) {
    throw new Error(
      `Lesson package validation failed: ${allErrors.length} error(s)`,
    );
  }

  return {
    schema_version: (schemaVersion as number) ?? 1,
    lesson_id: lessonId!,
    content_version: (contentVersion as number) ?? 1,
    skill_id: skillId!,
    title: title!,
    estimated_minutes: estimatedMinutes!,
    experience: (experience as ExperienceTemplate) ?? "discovery_lab",
    activities: validatedActivities,
    hints: isArrayOfStrings(raw["hints"]) ? raw["hints"] : [],
    misconception_ids: isArrayOfStrings(raw["misconception_ids"])
      ? raw["misconception_ids"]
      : [],
    completion_condition: isString(raw["completion_condition"])
      ? raw["completion_condition"]
      : undefined,
    personalization_metadata: isPlainObject(raw["personalization_metadata"])
      ? raw["personalization_metadata"]
      : {},
    prerequisites: isArrayOfStrings(raw["prerequisites"])
      ? raw["prerequisites"]
      : [],
  };
}

/**
 * Safe variant returning { ok, package?, error? } for boundary handling.
 */
export function safeValidateLessonPackage(
  raw: unknown,
): { ok: true; package: LessonPackage } | { ok: false; error: Error } {
  try {
    return { ok: true, package: validateLessonPackage(raw) };
  } catch (err) {
    return { ok: false, error: err as Error };
  }
}

/** Convert a validated package into LessonStep-compatible descriptors for the
 *  existing runtime renderer. Scored activities expose no answers. */
export type LessonPackageStep = {
  id: string;
  step_type: "interactive" | "assessment";
  title: string;
  content: string;
  instructional_intent: InstructionalIntent;
  widget_id: WidgetId;
  simulation_engine_id?: SimulationEngineId | null;
  simulation_parameters: Record<string, unknown>;
  misconception_feedback: Record<string, string>;
  expected_assignment: Record<string, unknown>;
  hints: string[];
  correct_index: number | null;
};

export function packageToLessonSteps(
  package_: LessonPackage,
): LessonPackageStep[] {
  return package_.activities.map((act) => ({
    id: act.id,
    step_type: act.scored ? "assessment" : "interactive",
    title: act.objective || act.id,
    content: "",
    instructional_intent: act.intent,
    widget_id: act.widget_id,
    simulation_engine_id: act.simulation_engine_id ?? undefined,
    simulation_parameters: act.parameters,
    misconception_feedback: {},
    expected_assignment: {},
    hints: act.hints,
    correct_index: null,
  }));
}
