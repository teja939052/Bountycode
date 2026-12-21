import { requestWithRetry } from "./request.ts";
import {publicContent} from "../../utils/publicContent.mjs";

export type Lesson = {
  id: string;
  title: string;
  track: string;
  description: string;
  difficulty: string;
  steps: LessonStep[];
  xpReward: number;
  prerequisites?: string[];
};

export type LessonStep = {
  id: string;
  type: "explain" | "exercise" | "quiz";
  title: string;
  content?: string;
  code?: string;
  output?: string;
  explanation?: string;
  instruction?: string;
  starterCode?: string;
  hints?: string[];
  question?: string;
  options?: string[];
};

export type StepResult = {
  is_correct: boolean | null;
  graded: boolean;
  verified: boolean;
  feedback: string;
  test_results?:
    | { index: number; passed: boolean; expected: string; actual: string }[]
    | null;
  step_completed: boolean;
  lesson_complete: boolean;
  lesson_verified: boolean;
  xp_earned: number;
  total_xp: number;
  next_action?: Record<string, unknown>;
};

export type LessonProgress = {
  completed: Record<string, any>;
  current_lesson: string | null;
  xp_earned: number;
};

export type LessonLearningContext = {
  skill_id: string | null;
  status: "preview_only" | "unmapped" | "skill_not_installed" | "available" | "no_released_check";
  assessment_available: number;
  concept_assessment_available?: number;
  concept_check_status?: "passed" | "available" | "fresh_check_needed" | "no_eligible_check" | "formative_required";
  next_check_kind?: "acquisition" | "transfer" | "retention" | "ordinary";
  mastery: {level:string; recorded_attempts:number} | null;
  open_repair_count: number;
  checkpoint?:{group_id:string;status:"available"|"coverage_gap"|"completed";passed_modules?:number;modules:{lesson_id:string;skill_id:string|null;title:string;available:number;status:"available"|"no_eligible_check"|"unreleased"|"passed"|"fresh_check_needed"|"formative_required"}[]}|null;
};

export const lessonsApi = {
  // Read-only public presentation, never used for graded lesson sessions.
  getPublic: (id:string) => publicContent.get("lesson",id),
  prefetchPublic: (id:string) => publicContent.prefetch("lesson",id),
  learningContext: (lessonId:string,includeCheckpoint=false) =>
    requestWithRetry<LessonLearningContext>(
      `/api/v1/lessons/${encodeURIComponent(lessonId)}/learning-context${includeCheckpoint?"?include_checkpoint=true":""}`, {cache:"no-store"}
    ),

  list: (track?: string) =>
    requestWithRetry(
      `/api/v1/lessons${track ? `?track=${encodeURIComponent(track)}` : ""}`
    ),

  search: (q: string, track?: string) =>
    requestWithRetry(
      `/api/v1/lessons/search?q=${encodeURIComponent(q)}${
        track ? `&track=${encodeURIComponent(track)}` : ""
      }`
    ),

  get: (lessonId: string) =>
    requestWithRetry(`/api/v1/lessons/${encodeURIComponent(lessonId)}`),

  progress: () => requestWithRetry("/api/v1/lessons/progress"),

  completeStep: (body: {
    lesson_id: string;
    step_id: string;
    code?: string;
    answer?: string;
  }) =>
    requestWithRetry("/api/v1/lessons/step", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),

  submitExercise: (body: {
    lesson_id: string;
    step_id: string;
    code?: string;
  }) =>
    requestWithRetry("/api/v1/lessons/exercise", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),

  formativeCheck: (body: { lesson_id: string; answers: Record<string, number> }) =>
    requestWithRetry<{ score: number; passed: boolean; mastery_threshold: number;
      results: { index: number; correct: boolean; review_choice_index?: number; explanation: string }[];
      formative_progress_saved?: boolean; verified_completion: false; mode: "formative" }>("/api/v1/lessons/formative-check", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }, 0),

  next: () => requestWithRetry("/api/v1/lessons/next"),
};
