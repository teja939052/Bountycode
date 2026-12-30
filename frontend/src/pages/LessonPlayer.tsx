import GuideCreature from "../components/learning/GuideCreature";
import CresnelRoute from "../components/learning/CresnelRoute";
import CresnelDoubts from "../components/learning/CresnelDoubts";
import {contextFacts} from "../utils/cresnelContext.mjs";
import {publicContent} from "../utils/publicContent.mjs";
import "../components/learning/cresnelReview.css";
import LessonMilestone from '../components/learning/LessonMilestone';
import ConceptExperiment from '../components/learning/ConceptExperiment';
import TeachingCaseLab, {type TeachingCase} from "../components/learning/TeachingCaseLab";
import LanguageTeachingLab, {type LanguageLenses, resolveTeachingLanguage} from "../components/learning/LanguageTeachingLab";
import LessonLearningHandoff from "../components/learning/LessonLearningHandoff";
import { useState, useEffect, useCallback, useRef, lazy, Suspense, type ComponentType } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useParams, Link, useSearchParams } from "react-router-dom";
import { motion, AnimatePresence } from "framer-motion";
import {
  ArrowLeft,
  CheckCircle2,
  XCircle,
  Lightbulb,
  BookOpen,
  Trophy,
  Loader2,
  ChevronRight,
  ChevronUp,
  ChevronDown,
  Play,
  RotateCcw,
  Rocket,
} from "lucide-react";
import api from "../services/api";
import {requestWithRetry} from "../services/api/request";
import type {StudyProfile} from "../components/learning/experience/contracts";
import LessonExplanation from "../components/learning/LessonExplanation";
import NotebookText from "../components/learning/NotebookText";
import CaptainConcept from "../components/learning/CaptainConcept";
import NotebookWorkspace, { NOTEBOOK_BEATS } from "../components/learning/NotebookWorkspace";
import ConceptSimulation from "../components/learning/ConceptSimulation";


import { useBrowserRuntime } from "../hooks/useBrowserRuntime";
import { browserCompilerEnabled, runBrowserCode as runCanonicalBrowserCode } from "../services/browserCompiler";
import useReducedMotion from "../hooks/useReducedMotion";
import { Card } from "../components/design-system/Card";
import { Button } from "../components/design-system/Button";
import CodeTracer from "../components/learning/CodeTracer";
import {revealHints} from "../utils/learningTimeline.mjs";
import { AbstractionBuilder, DecompositionBuilder, PatternMatcher, TruthTableBuilder, MemoryDiagram, AlgorithmDesigner } from "../components/learning";
import { WIDGET_REGISTRY } from "../components/widgets/widgetRegistry";

import { DynamicLessonPage, PageType } from "../components/learning/DynamicLessonPage";

const JavaDispatchLab = lazy(() => import("../components/widgets/JavaDispatchLab"));
const FoundationLabSlot = lazy(() => import("../components/learning/foundation-labs/FoundationLabSlot"));
const CresnelReview = lazy(() => import("../components/learning/CresnelReview"));
const LearningResourcesPanel = lazy(() => import("../components/learning/LearningResourcesPanel"));
const GoldenCTLab = import.meta.env.DEV ? lazy(() => import("../components/learning/golden/GoldenCTLab")) : null;

type Step = {
  step_id?: string;
  cresnel_phase?: string;
  cresnel_lab?: boolean;
  step_number: number;
  step_type: "explain" | "interactive" | "practice" | "assessment" | "predict_output" | "fill_blank" | "order_steps" | "code_lab" | "sql_lab" | "debug_choice" | "api_scenario" | "ct_interactive" | "visual_lab";
  title: string;
  question?: string;
  content?: string;
  example?: string;
  formula?: string;
  tip?: string;
  code?: string;
  teaching_cases?: TeachingCase[];
  language_lenses?: LanguageLenses;
  language?: string;
  scored?: boolean;
  answer_placeholder?: string;
  prompt?: string;
  options?: string[];
  correct_index?: number;
  correct_order?: number[];
  explanation?: string;
  starter_code?: string;
  expected_output?: string;
  schema_preview?: string;
  sample_data?: string;
  request_preview?: string;
  log_output?: string;
  hints?: string[];
  component_id?: string;
  props?: Record<string, any>;
  page_type?: PageType;
  visual?: string;
  widget_id?: string;
  simulation_engine_id?: string;
  simulation_parameters?: Record<string, unknown>;
  instructional_intent?: string;
};


type LessonContent = {
  cresnel_theme?: string;
  language?: string;
  teaching_mode?: "concise_explanation" | "worked_example" | "interactive_lab" | null;
  id: string;
  slug: string;
  title: string;
  domain: string;
  difficulty: string;
  duration_min: number;
  xp_reward: number;
  mastery_threshold: number;
  steps: Step[];
  practice_questions: string[];
  assessment: {
    questions: Step[];
    mastery_threshold: number;
    duration_sec: number;
  };
  srs_cards: Array<{ type: string; question: string; answer: string }>;
  learning_objectives?: string[];
  prerequisites?: string[];
  concepts?: string[];
  worked_examples?: Array<{ title: string; input: string; trace: string[]; output: string; explanation: string }>;
  common_misconceptions?: Array<{ misconception: string; correction: string }>;
  company_applications?: Array<{ company: string; skill: string; practice: string }>;
  next_lesson_slug?: string;
  skill_id?: string;
  next_lesson_title?: string;
  quest?: {
    chapter?: string;
    rank?: string;
    story?: string;
    mission?: string;
    success_criteria?: string[];
  };
  lesson_beats?: Array<{ id: string; covered?: boolean }>;
};

type AnswerResult = {
  correct: boolean;
  correctIndex: number | null;
  correctAnswer?: string;
  explanation: string;
  correctOrder?: number[];
  feedback?: string;
  sqlResults?: Array<Record<string, unknown>>;
} | null;

const LESSON_BEATS = NOTEBOOK_BEATS;
const LESSON_BEAT_INDEX = new Map(LESSON_BEATS.map((beat, index) => [beat.toLowerCase(), index]));
const INTENT_TO_BEAT: Record<string, string> = {
  feel: "feel",
  context: "feel",
  story: "feel",
  discover: "discover",
  predict: "predict",
  construct: "build",
  debug: "break",
  transfer: "transfer",
  retrieve: "return",
};

function lessonBeatRoute(
  steps: Step[],
  currentStep: number,
  declaredBeats?: LessonContent["lesson_beats"],
): { current: number } | null {
  if (declaredBeats && !LESSON_BEATS.every((beat) => declaredBeats.some(
    (candidate) => candidate.id.toLowerCase() === beat.toLowerCase() && candidate.covered === true,
  ))) return null;
  const authored = steps
    .map((step) => LESSON_BEAT_INDEX.get(String(
      step.cresnel_phase || INTENT_TO_BEAT[String(step.instructional_intent || "").trim().toLowerCase()] || "",
    ).trim().toLowerCase()))
    .filter((index): index is number => index !== undefined);
  if (new Set(authored).size !== LESSON_BEATS.length) return null;

  const currentBeat = LESSON_BEAT_INDEX.get(String(
    steps[currentStep]?.cresnel_phase || INTENT_TO_BEAT[String(steps[currentStep]?.instructional_intent || "").trim().toLowerCase()] || "",
  ).trim().toLowerCase());
  if (currentBeat !== undefined) return { current: currentBeat };

  for (let index = currentStep - 1; index >= 0; index -= 1) {
    const previousBeat = LESSON_BEAT_INDEX.get(String(
      steps[index]?.cresnel_phase || INTENT_TO_BEAT[String(steps[index]?.instructional_intent || "").trim().toLowerCase()] || "",
    ).trim().toLowerCase());
    if (previousBeat !== undefined) return { current: previousBeat };
  }
  for (let index = currentStep + 1; index < steps.length; index += 1) {
    const nextBeat = LESSON_BEAT_INDEX.get(String(
      steps[index]?.cresnel_phase || INTENT_TO_BEAT[String(steps[index]?.instructional_intent || "").trim().toLowerCase()] || "",
    ).trim().toLowerCase());
    if (nextBeat !== undefined) return { current: nextBeat };
  }
  return { current: 0 };
}

type StepRequestGuard = () => boolean;

function codeLabLanguage(step: Step): string {
  const authored = step.language ?? step.simulation_parameters?.language;
  const language = typeof authored === "string" && authored.trim() ? authored.trim().toLowerCase() : "javascript";
  return language === "js" ? "javascript" : language === "c++" ? "cpp" : language;
}

function hasRegisteredVisualWidget(step: Step | undefined): boolean {
  return Boolean(
    step?.simulation_engine_id === "java_dispatch_v1" || (step?.widget_id
      && WIDGET_REGISTRY[step.widget_id]?.component),
  );
}

export default function LessonPlayer() {
  const reducedMotion = useReducedMotion();
  const { slug, lessonId: routeLessonId } = useParams();
  const queryClient = useQueryClient();
  const { data: learnerProfileResult } = useQuery({
    queryKey: ["study", "preferences"],
    queryFn: () => requestWithRetry<StudyProfile>("/api/v1/study/preferences", {cache:"no-store"}),
    staleTime: 5 * 60_000,
    retry: 1,
  });
  const [searchParams] = useSearchParams();
  const lessonSlug = slug || routeLessonId || "";
  const trackId = searchParams.get("track_id") || undefined;
  const moduleId = searchParams.get("module_id") || undefined;
  const topicId = searchParams.get("topic_id") || undefined;
  const learnerProfile = {preferred_language: learnerProfileResult?.language, learning_preference:"mixed"};
  const learningPreference = learnerProfile?.learning_preference || "mixed";
  const learningMode = {
    mixed: { label: "Balanced mode", description: "Read the concept, follow a worked example, then practise it." },
    examples_first: { label: "Examples first", description: "Start by understanding a solved example, then connect it to the underlying rule." },
    hands_on: { label: "Hands-on mode", description: "Move quickly into guided steps, code tracing and practice. The reference guide remains available below." },
    visual: { label: "Visual mode", description: "Use the step sequence, worked traces and concrete examples to build a mental picture." },
    reading: { label: "Reading mode", description: "Keep the full concept guide, worked examples and common mistakes open while learning." },
  }[learningPreference] || { label: "Balanced mode", description: "Read the concept, follow a worked example, then practise it." };

  const [resourcesOpen, setResourcesOpen] = useState(false);
  const [lesson, setLesson] = useState<LessonContent | null>(null);
  const [publicPreview, setPublicPreview] = useState<{slug:string;title:string;objective:string}|null>(null);
  const [loading, setLoading] = useState(true);
  const [currentStep, setCurrentStep] = useState(0);
  const [phase, setPhase] = useState<"learn" | "assessment">("learn");
  const [assessmentAnswers, setAssessmentAnswers] = useState<Record<string, number>>({});
  const [assessmentResult, setAssessmentResult] = useState<any>(null);
  const [assessmentError, setAssessmentError] = useState("");
  const [stepError, setStepError] = useState("");
  const [selectedAnswer, setSelectedAnswer] = useState<number | null>(null);
  const [answerResult, setAnswerResult] = useState<AnswerResult>(null);
  const [showExplanation, setShowExplanation] = useState(false);
  const [completed, setCompleted] = useState(false);
  const [completionData, setCompletionData] = useState<any>(null);
  const [saving, setSaving] = useState(false);
  const [correctCount, setCorrectCount] = useState(0);
  const [attemptedCount, setAttemptedCount] = useState(0);
  const [textAnswer, setTextAnswer] = useState("");
  const [sequenceOrder, setSequenceOrder] = useState<number[]>([]);
  const [ctInteracted, setCtInteracted] = useState(false);
  const [codeDraft, setCodeDraft] = useState("");
  const [codeLabResult, setCodeLabResult] = useState<{
    success: boolean; passed: boolean; stdout: string; stderr: string;
  } | null>(null);
  const [hintsRevealed, setHintsRevealed] = useState(0);
  const [experienceRevision, setExperienceRevision] = useState(0);
  const { execute: runBrowserCode } = useBrowserRuntime();
  const lessonStartedAt = useRef<number>(Date.now());
  const progressLoaded = useRef(false);
  const [resumedFromStep, setResumedFromStep] = useState(false);
  const [resumeWarning, setResumeWarning] = useState("");
  const [runtimeSession, setRuntimeSession] = useState<{session_id: string; student_id: string} | null>(null);
  const [simulationView, setSimulationView] = useState<Record<string, unknown> | null>(null);
  const activeStepKey = `${lessonSlug}:${currentStep}:${lesson?.steps[currentStep]?.step_id ?? currentStep}`;
  const activeStepKeyRef = useRef(activeStepKey);
  activeStepKeyRef.current = activeStepKey;
  const latestStepRequestRef = useRef(0);
  const codeLabRunRef = useRef<AbortController | null>(null);
  useEffect(() => () => { codeLabRunRef.current?.abort(); }, [activeStepKey]);
  const invalidatePendingStepRequests = useCallback(() => {
    latestStepRequestRef.current += 1;
    codeLabRunRef.current?.abort();
  }, []);
  const beginStepRequest = useCallback((): StepRequestGuard | null => {
    if (activeStepKeyRef.current !== activeStepKey) return null;
    const requestId = ++latestStepRequestRef.current;
    return () => latestStepRequestRef.current === requestId && activeStepKeyRef.current === activeStepKey;
  }, [activeStepKey]);
  const recordInteractionOutcome = useCallback((stepKey: string, correct: boolean, explanation: string) => {
    if (activeStepKeyRef.current !== stepKey) return;
    const passed = correct === true;
    setCtInteracted(passed);
    setAnswerResult({
      correct: passed,
      correctIndex: null,
      explanation,
    });
  }, []);
  useEffect(() => {
    let cancelled = false;
    progressLoaded.current = false;
    setLoading(true);
    setLesson(null);
    setPublicPreview(null);
    lessonStartedAt.current = Date.now();
    setCurrentStep(0);
    setResumedFromStep(false);
    setResumeWarning("");
    setPhase("learn");
    setAssessmentAnswers({});
    setAssessmentResult(null);
    setAssessmentError("");
    setStepError("");
    setSelectedAnswer(null);
    setAnswerResult(null);
    setShowExplanation(false);
    setCompleted(false);
    setCompletionData(null);
    setCorrectCount(0);
    setAttemptedCount(0);
    setSequenceOrder([]);
    setCodeDraft("");
    setCodeLabResult(null);
    setHintsRevealed(0);
    setRuntimeSession(null);
    setSimulationView(null);

    // The approved public projection is read-only and never becomes a gradable lesson.
    void publicContent.get("lesson", lessonSlug).then(payload => {
      if (!cancelled && typeof payload?.title === "string" && payload.title.trim() && typeof payload?.objective === "string" && payload.objective.trim()) {
        setPublicPreview({slug:lessonSlug,title:payload.title,objective:payload.objective});
      }
    }).catch(() => {});

    Promise.allSettled([api.lessons.get(lessonSlug), api.lessons.progressFor(lessonSlug)])
      .then(([lessonResult, progressResult]) => {
        if (cancelled) return;
        if (lessonResult.status === "rejected") throw lessonResult.reason;
        const lessonResponse: any = lessonResult.value;
        const progressResponse: any = progressResult.status === "fulfilled" ? progressResult.value : null;
        if (progressResult.status === "rejected") {
          setResumeWarning("Your lesson opened, but the saved position could not be checked. You are starting at the first step; try refreshing when you are back online.");
        }
        const payload = lessonResponse?.data ?? lessonResponse;
        if (!payload || !Array.isArray(payload.steps) || payload.steps.length === 0) throw new Error("Invalid lesson response");
        const steps = payload.steps;
        const savedStep = Number.isInteger(progressResponse?.current_step)
          ? Math.max(0, progressResponse.current_step - 1)
          : 0;
        const restoredStep = Number.isInteger(savedStep)
          ? Math.max(0, Math.min(savedStep, Math.max(steps.length - 1, 0)))
          : 0;
        setLesson(payload);
        setCurrentStep(restoredStep);
        setResumedFromStep(restoredStep > 0 && progressResponse?.completed !== true);
        progressLoaded.current = true;
      })
      .catch(() => {
        if (!cancelled) setLesson(null);
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => {
      cancelled = true;
      progressLoaded.current = false;
    };
  }, [lessonSlug, trackId, moduleId, topicId]);

  useEffect(() => {
    if (!lesson?.steps.some((item) => Boolean(item.widget_id))) return;
    let cancelled = false;
    void api.lessonRuntime.startSession(lessonSlug)
      .then((session) => {
        if (!cancelled) setRuntimeSession({session_id: session.session_id, student_id: session.student_id});
      })
      .catch(() => {
        // A visual can still run as a formative local interaction when a
        // durable session is unavailable; it never writes mastery or rewards.
      });
    return () => { cancelled = true; };
  }, [lesson, lessonSlug]);

  // Reading a step must not submit an empty graded answer.
  useEffect(() => {
    setTextAnswer("");
    setCodeLabResult(null);
    setHintsRevealed(0);
    setCtInteracted(false);
    setAnswerResult(null);
    const activeStep = lesson?.steps?.[currentStep];
    setSequenceOrder(
      activeStep?.step_type === "order_steps"
        ? (activeStep.options || []).map((_, index) => index)
        : [],
    );
    setCodeDraft(activeStep?.step_type === "code_lab" ? activeStep.starter_code || "" : "");
    setSimulationView(null);
  }, [currentStep, lessonSlug, lesson]);

  useEffect(() => {
    const step = lesson?.steps[currentStep];
    if (!runtimeSession || !step?.simulation_engine_id) return;
    let cancelled = false;
    const request = latestStepRequestRef.current;
    api.lessonRuntime.getSimulationView(runtimeSession.session_id, runtimeSession.student_id, `${lessonSlug}_step_${currentStep}`).then(result => {
      if (!cancelled && activeStepKeyRef.current === activeStepKey && request === latestStepRequestRef.current && result?.view) setSimulationView(result.view);
    }).catch(() => {});
    return () => { cancelled = true; };
  }, [lesson, lessonSlug, currentStep, runtimeSession, activeStepKey]);

  const handleVisualAction = useCallback(async (action: string, payload: Record<string, unknown> = {}) => {
    if (!lesson) return;
    const isCurrentRequest = beginStepRequest();
    if (!isCurrentRequest) return;
    setStepError("");
    const activeStep = lesson.steps[currentStep];
    // A trace navigation action is not a completed prediction.
    if (action !== "reset" && activeStep?.widget_id !== "execution_stepper" && activeStep?.widget_id !== "execution_lab") setCtInteracted(true);
    if (action === "run_local") return; // Browser preview is local evidence only, never a server submission.
    const formativeDecision = activeStep?.widget_id === "decision_card" && activeStep.scored === false && !activeStep.simulation_engine_id;
    if (!runtimeSession || (!activeStep?.simulation_engine_id && !(formativeDecision && action === "select_option"))) return;
    try {
      const result = await api.lessonRuntime.submitInteraction(
        runtimeSession.session_id,
        runtimeSession.student_id,
        action,
        { ...payload, submission_id: `visual_${lessonSlug}_${currentStep}_${Date.now()}` },
        `${lessonSlug}_step_${currentStep}`,
      );
      if (!isCurrentRequest()) return;
      if (result.correct === false) {
        setStepError(result.feedback || "Try the interaction again.");
        setCtInteracted(false);
      }
      const view = await api.lessonRuntime.getSimulationView(
        runtimeSession.session_id,
        runtimeSession.student_id,
        `${lessonSlug}_step_${currentStep}`,
      ).catch(() => null);
      if (!isCurrentRequest()) return;
      if (view?.view) setSimulationView(view.view);
    } catch (error: any) {
      if (isCurrentRequest()) {
        setStepError(error?.message || "The visual interaction could not be saved. You can continue exploring locally.");
      }
    }
  }, [lesson, runtimeSession, lessonSlug, currentStep, beginStepRequest]);

  const handleAnswer = useCallback(
    async (index: number) => {
      if (!lesson || answerResult !== null || saving) return;
      const step = lesson.steps[currentStep];
      if (!["interactive", "practice", "debug_choice", "api_scenario"].includes(step.step_type)) return;

      const isCurrentRequest = beginStepRequest();
      if (!isCurrentRequest) return;
      setSelectedAnswer(index);
      setStepError("");
      setSaving(true);
      try {
        const response: any = await api.lessons.completeStep({ lesson_id: lessonSlug, step_id: step.step_id ?? String(currentStep), answer: String(index)});
        if (!isCurrentRequest()) return;
        const result = response?.data ?? response;
        if (!result || typeof result.correct !== "boolean") throw new Error(result?.explanation || "The answer could not be graded.");
        if (result.correct) {
          const checkpoint = await api.lessons.checkpoint({
            lesson_id: lessonSlug,
            step_id: step.step_id ?? String(currentStep),
          });
          if (!isCurrentRequest()) return;
          if (!checkpoint.checkpoint_saved) throw new Error("Your answer was checked, but your position was not saved. Please retry.");
        }
        if (!isCurrentRequest()) return;
        setAttemptedCount((count) => count + 1);
        if (result.correct) setCorrectCount((count) => count + 1);
        setAnswerResult({
          correct: Boolean(result.correct),
          correctIndex: result.correct === true ? index : null,
          explanation: [result.feedback, result.explanation].filter(Boolean).join("\n\n"),
        });
        setShowExplanation(true);
        void queryClient.invalidateQueries({ queryKey: ["adaptive"] });
      } catch (error: any) {
        if (isCurrentRequest()) {
          setSelectedAnswer(null);
          setStepError(error?.message || "Could not check this answer. Please retry.");
        }
      } finally {
        if (isCurrentRequest()) setSaving(false);
      }
    },
    [lesson, lessonSlug, currentStep, answerResult, saving, queryClient, beginStepRequest]
  );

  const handleTextAnswer = useCallback(async () => {
    if (!lesson || !textAnswer.trim() || answerResult !== null || saving) return;
    const step = lesson.steps[currentStep];
    if (!["predict_output", "fill_blank", "sql_lab"].includes(step.step_type)) return;

    const isCurrentRequest = beginStepRequest();
    if (!isCurrentRequest) return;
    setStepError("");
    setSaving(true);
    try {
      const response: any = await api.lessons.completeStep({ lesson_id: lessonSlug, step_id: step.step_id ?? String(currentStep), answer: String(textAnswer)} );
      if (!isCurrentRequest()) return;
      const result = response?.data ?? response;
      if (!result || typeof result.correct !== "boolean") throw new Error(result?.explanation || "The answer could not be graded.");
      if (result.correct) {
        const checkpoint = await api.lessons.checkpoint({
          lesson_id: lessonSlug,
          step_id: step.step_id ?? String(currentStep),
        });
        if (!isCurrentRequest()) return;
        if (!checkpoint.checkpoint_saved) throw new Error("Your answer was checked, but your position was not saved. Please retry.");
      }
      if (!isCurrentRequest()) return;
      setAttemptedCount((count) => count + 1);
      if (result.correct) setCorrectCount((count) => count + 1);
      const explanation = [result.feedback, result.explanation].filter(Boolean).join("\n\n");
      setAnswerResult({
        correct: Boolean(result.correct),
        correctIndex: null,
        correctAnswer: result.correct_answer || "",
        explanation,
        feedback: result.feedback || "",
        sqlResults: Array.isArray(result.student_results) ? result.student_results : undefined,
      });
      setShowExplanation(true);
      void queryClient.invalidateQueries({ queryKey: ["adaptive"] });
    } catch (error: any) {
      if (isCurrentRequest()) setStepError(error?.message || "Could not check this answer. Please retry.");
    } finally {
      if (isCurrentRequest()) setSaving(false);
    }
  }, [lesson, lessonSlug, currentStep, textAnswer, answerResult, saving, queryClient, beginStepRequest]);

  const handleSequenceAnswer = useCallback(async () => {
    if (!lesson || answerResult !== null || saving) return;
    const step = lesson.steps[currentStep];
    if (step.step_type !== "order_steps") return;

    const isCurrentRequest = beginStepRequest();
    if (!isCurrentRequest) return;
    setStepError("");
    setSaving(true);
    try {
      const response: any = await api.lessons.completeStep({ lesson_id: lessonSlug, step_id: step.step_id ?? String(currentStep), answer: String(sequenceOrder)} );
      if (!isCurrentRequest()) return;
      const result = response?.data ?? response;
      if (!result || typeof result.correct !== "boolean") throw new Error(result?.explanation || "The sequence could not be graded.");
      if (result.correct) {
        const checkpoint = await api.lessons.checkpoint({
          lesson_id: lessonSlug,
          step_id: step.step_id ?? String(currentStep),
        });
        if (!isCurrentRequest()) return;
        if (!checkpoint.checkpoint_saved) throw new Error("Your answer was checked, but your position was not saved. Please retry.");
      }
      if (!isCurrentRequest()) return;
      setAttemptedCount((count) => count + 1);
      if (result.correct) setCorrectCount((count) => count + 1);
      setAnswerResult({
        correct: Boolean(result.correct),
        correctIndex: null,
        correctOrder: Array.isArray(result.correct_order) ? result.correct_order : undefined,
        explanation: result.explanation || "",
      });
      setShowExplanation(true);
      void queryClient.invalidateQueries({ queryKey: ["adaptive"] });
    } catch (error: any) {
      if (isCurrentRequest()) setStepError(error?.message || "Could not check this sequence. Please retry.");
    } finally {
      if (isCurrentRequest()) setSaving(false);
    }
  }, [lesson, lessonSlug, currentStep, sequenceOrder, answerResult, saving, queryClient, beginStepRequest]);

  const handleRunCodeLab = useCallback(async () => {
    if (!lesson || saving) return;
    const step = lesson.steps[currentStep];
    if (step.step_type !== "code_lab") return;
    const language = codeLabLanguage(step);
    if (language !== "javascript" && !browserCompilerEnabled(language)) {
      setStepError(`Browser execution is unavailable for ${language}. Use the full compiler when that runtime is available.`);
      return;
    }

    const isCurrentRequest = beginStepRequest();
    if (!isCurrentRequest) return;
    setStepError("");
    setSaving(true);
    setCodeLabResult(null);
    setAnswerResult(null);
    setShowExplanation(false);
    const controller = new AbortController();
    codeLabRunRef.current = controller;
    try {
      const run = language === "javascript"
        ? await runBrowserCode(language, codeDraft, "", 3000)
        : await runCanonicalBrowserCode(language, codeDraft, "", controller.signal);
      if (!isCurrentRequest()) return;
      if (!run.success) {
        const error = [run.compile_error, run.stderr].filter(Boolean).join("\n");
        setCodeLabResult({ success: false, passed: false, stdout: run.stdout || "", stderr: error });
        setStepError(error || "The code could not be run. Check the error and try again.");
        return;
      }

      // The expected output stays on the server. This check is formative only;
      // it does not award XP or certify placement mastery.
      const response: any = await api.lessons.completeStep({ lesson_id: lessonSlug, step_id: step.step_id ?? String(currentStep), answer: String(run.stdout || "")} );
      if (!isCurrentRequest()) return;
      const grade = response?.data ?? response;
      if (typeof grade?.correct !== "boolean") throw new Error(grade?.feedback || "The output could not be checked.");
      const passed = grade.correct;
      setAttemptedCount((count) => count + 1);
      if (passed) setCorrectCount((count) => count + 1);
      setCodeLabResult({ success: true, passed, stdout: run.stdout || "", stderr: "" });
      setAnswerResult({
        correct: passed,
        correctIndex: null,
        explanation: [grade.feedback, grade.explanation].filter(Boolean).join("\n\n"),
        feedback: grade.feedback || "",
      });
      setShowExplanation(true);
      void queryClient.invalidateQueries({ queryKey: ["adaptive"] });
    } catch (error: any) {
      if (isCurrentRequest()) {
        setCodeLabResult({ success: false, passed: false, stdout: "", stderr: error?.message || "The browser runner could not start." });
        setStepError(error?.message || "The browser runner could not start. Please retry.");
      }
    } finally {
      if (codeLabRunRef.current === controller) codeLabRunRef.current = null;
      if (isCurrentRequest()) setSaving(false);
    }
  }, [lesson, lessonSlug, currentStep, saving, runBrowserCode, codeDraft, queryClient, beginStepRequest]);

  const retryCurrentStep = useCallback(() => {
    if (!lesson) return;
    invalidatePendingStepRequests();
    setExperienceRevision((revision) => revision + 1);
    setSaving(false);
    setAnswerResult(null);
    setShowExplanation(false);
    setSelectedAnswer(null);
    setCtInteracted(false);
    setSimulationView(null);
    setTextAnswer("");
    setCodeLabResult(null);
    setStepError("");
    const step = lesson.steps[currentStep];
    if (step.simulation_engine_id) void handleVisualAction("reset");
    if (step.step_type === "order_steps") {
      setSequenceOrder((step.options || []).map((_, index) => index));
    }
  }, [lesson, currentStep, invalidatePendingStepRequests, handleVisualAction]);

  const goNext = useCallback(async () => {
    if (!lesson) return;
    const step = lesson.steps[currentStep];
    const mustAttempt = ["interactive", "practice", "predict_output", "fill_blank", "order_steps", "code_lab", "sql_lab", "debug_choice", "api_scenario", "visual_lab"].includes(step.step_type);
    const visualNeedsInteraction = hasRegisteredVisualWidget(step);
    const javaEngineRequiresServerCompletion = step.simulation_engine_id === "java_reference_v1" || step.simulation_engine_id === "java_dispatch_v1";
    const stepCompleted = visualNeedsInteraction && step.scored !== true
      ? javaEngineRequiresServerCompletion ? simulationView?.completed === true : ctInteracted
      : step.step_type === "code_lab"
        ? Boolean(codeLabResult?.passed)
        : step.step_type === "sql_lab"
          ? Boolean(answerResult?.correct)
          : step.step_type === "visual_lab"
            ? !visualNeedsInteraction || ctInteracted
            : Boolean(answerResult?.correct);
    if (mustAttempt && !stepCompleted) {
      setStepError(
        step.step_type === "code_lab"
          ? "Run the code and pass the output check before continuing."
          : step.step_type === "sql_lab"
            ? "Revise your query until it returns the required result before continuing."
            : "Try this practice step before continuing. You will see feedback after your answer.",
      );
      return;
    }
    const isCurrentRequest = beginStepRequest();
    if (!isCurrentRequest) return;
    setSaving(true);
    setStepError("");
    try {
      if ((step.widget_id === "decision_card" || step.widget_id === "code_sandbox") && step.scored === false && !step.simulation_engine_id) {
        if (!runtimeSession) throw new Error("The formative choice could not be saved. Reconnect before continuing.");
        const decision = await api.lessonRuntime.submitInteraction(
          runtimeSession.session_id,
          runtimeSession.student_id,
          "continue",
          { submission_id: `continue_${lessonSlug}_${currentStep}_${Date.now()}` },
          `${lessonSlug}_step_${currentStep}`,
        );
        if (!isCurrentRequest()) return;
        if (!["transitioning", "presenting", "completed"].includes(String(decision.next_state))) {
          throw new Error(decision.feedback || "Complete the activity before continuing.");
        }
      }
      const checkpoint = await api.lessons.checkpoint({
        lesson_id: lessonSlug,
        step_id: step.step_id ?? String(currentStep),
      });
      if (!isCurrentRequest()) return;
      if (!checkpoint.checkpoint_saved) {
        throw new Error("Your position was not saved. Please retry before continuing.");
      }
    } catch (error: any) {
      if (isCurrentRequest()) setStepError(error?.message || "Your position could not be saved. Check your connection and retry.");
      return;
    } finally {
      if (isCurrentRequest()) setSaving(false);
    }
    if (!isCurrentRequest()) return;
    invalidatePendingStepRequests();
    if (currentStep < lesson.steps.length - 1) {
      setCurrentStep((s) => s + 1);
      setSelectedAnswer(null);
      setAnswerResult(null);
      setShowExplanation(false);
    } else {
      setPhase("assessment");
      setAssessmentError("");
    }
  }, [lesson, lessonSlug, currentStep, answerResult, codeLabResult, saving, ctInteracted, simulationView, beginStepRequest, invalidatePendingStepRequests]);

  const goBack = useCallback(() => {
    invalidatePendingStepRequests();
    setSaving(false);
    if (phase === "assessment") {
      setPhase("learn");
      setAssessmentAnswers({});
      setAssessmentResult(null);
      setAssessmentError("");
      return;
    }
    if (currentStep > 0) {
      setCurrentStep((s) => s - 1);
      setSelectedAnswer(null);
      setAnswerResult(null);
      setShowExplanation(false);
    }
  }, [currentStep, phase, invalidatePendingStepRequests]);

  const handleComplete = useCallback(async () => {
    if (!lesson || saving) return;
    const isCurrentRequest = beginStepRequest();
    if (!isCurrentRequest) return;
    setSaving(true);
    setAssessmentError("");
    try {
      const result = await api.lessons.formativeCheck({
        lesson_id: lessonSlug,
        answers: assessmentAnswers,
      });
      if (!isCurrentRequest()) return;
      setAssessmentResult(result);
      setAssessmentError(result.passed
        ? ""
        : "Review the explanations and retry the knowledge check.");
    } catch (error: any) {
      if (isCurrentRequest()) setAssessmentError(error?.message || "Unable to check answers.");
    } finally {
      if (isCurrentRequest()) setSaving(false);
    }
  }, [lesson, lessonSlug, assessmentAnswers, saving, beginStepRequest]);

    const handleRepairAndRetest = useCallback(async () => {
      if (!lesson) return;
      // Navigate to repair mission for this lesson's skill
      const skill = lesson.skill_id;
      window.location.href = skill ? `/repair/${encodeURIComponent(skill)}` : "/prepare?area=practice";
    }, [lesson]);

  if (loading) {
    const preview = publicPreview?.slug === lessonSlug ? publicPreview : null;
    return (
      <div className="mx-auto max-w-2xl space-y-4 px-4 py-10">
        <p role="status" className="flex items-center gap-2 text-sm text-text-secondary"><Loader2 aria-hidden="true" className="h-5 w-5 animate-spin motion-reduce:animate-none text-brand-sky" /> Opening lesson…</p>
        {preview && <section aria-label="Public lesson preview" className="space-y-3 rounded-2xl border border-slate-200 p-5">
          <p className="text-xs text-text-secondary">Read-only public preview · awaiting server confirmation</p>
          <h1 className="text-2xl font-semibold break-words">{preview.title}</h1>
          <p className="whitespace-pre-wrap break-words">{preview.objective}</p>
        </section>}
      </div>
    );
  }

  if (!lesson) {
    return (
      <div className="max-w-2xl mx-auto px-4 py-10 text-center">
        <h1 className="text-2xl font-bold mb-2">Lesson not found</h1>
        <p className="text-text-secondary mb-4">
          The lesson "{lessonSlug}" could not be loaded.
        </p>
        <Link to="/prepare?area=journey" className="text-brand-sky hover:underline">
          Back to Learn
        </Link>
      </div>
    );
  }

  if (completed) {
    return (
      <div className="max-w-2xl mx-auto px-4 py-10">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="rounded-2xl border border-slate-200 bg-surface-base/80 p-6 text-center"
        >
          <Trophy className="mx-auto h-12 w-12 text-yellow-400 mb-3" />
          <h1 className="text-2xl font-bold mb-2">Lesson Complete!</h1>
          <p className="text-text-secondary mb-1">{lesson.title}</p>
          <p className="text-sm text-text-secondary mb-4">
            {completionData?.passed
              ? trackId && completionData?.module_completed
                ? "All required topic skills are verified. Your company module is complete."
                : trackId && completionData?.module_result
                  ? `Topic mastery verified: ${completionData.module_result.mastered_topics?.length ?? 1} of ${completionData.module_result.required_topics?.length ?? "the"} required skills. Continue with the next topic to finish this module.`
                  : "You passed the final assessment. Keep the skill fresh with spaced practice."
              : "Keep practicing. Review the explanation and try again."}
          </p>
          {completionData && completionData.verified_completion === true && Number(completionData.xp_earned) > 0 && (
            <p className="text-sm text-brand-sky mb-4">
              XP earned: {completionData.xp_earned}
            </p>
          )}
          <div className="flex justify-center gap-3">
            <Link
              to="/academy"
              className="rounded-xl border border-slate-200 px-4 py-2 text-sm hover:bg-slate-100"
            >
              {trackId ? "Back to company track" : "Back to Learn"}
            </Link>
            {completionData?.passed && lesson.next_lesson_slug && !trackId ? (
              <Link
                to={`/learn/lesson/${lesson.next_lesson_slug}`}
                onFocus={() => void publicContent.prefetch("lesson", lesson.next_lesson_slug)}
                onPointerEnter={event => {if(event.pointerType === "mouse") void publicContent.prefetch("lesson", lesson.next_lesson_slug)}}
                className="inline-flex items-center gap-2 rounded-xl bg-brand-sky px-4 py-2 text-sm font-semibold text-white hover:bg-brand-sky/90"
              >
                {lesson.next_lesson_title || "Next lesson"} <ChevronRight size={15} />
              </Link>
            ) : (
              <button
                onClick={() => {
                  setCurrentStep(0);
                  setResumedFromStep(false);
                  setPhase("learn");
                  setAssessmentAnswers({});
                  setAssessmentResult(null);
                  setAssessmentError("");
                  setStepError("");
                  setSelectedAnswer(null);
                  setAnswerResult(null);
                  setShowExplanation(false);
                  setCompleted(false);
                  setCompletionData(null);
                  setCorrectCount(0);
                  setAttemptedCount(0);
                }}
                className="rounded-xl bg-brand-sky px-4 py-2 text-sm text-white hover:bg-brand-sky/90"
              >
                Review Again
              </button>
            )}
          </div>
        </motion.div>
      </div>
    );
  }

  if (phase === "assessment") {
    const questions = lesson.assessment?.questions || [];
    if (questions.length === 0) {
      return (
        <main className="mx-auto max-w-3xl px-4 py-6">
          <h1 className="text-2xl font-bold">{lesson.title}</h1>
          <LessonLearningHandoff key={lessonSlug} lessonSlug={lessonSlug} entry="teaching" />
          <button type="button" onClick={goBack} className="mt-4 rounded-xl border border-slate-200 px-4 py-3 text-sm">
            <ArrowLeft size={14} className="mr-1 inline" /> Back to lesson
          </button>
        </main>
      );
    }
    const allAnswered = questions.length > 0 && questions.every((_, index) => assessmentAnswers[String(index)] !== undefined);
    return (
      <div className="max-w-4xl mx-auto px-3 sm:px-6 py-6">
        <div className="mb-6">
          <Link to="/academy" className="inline-flex items-center gap-1 text-xs text-text-secondary hover:text-text-primary">
            <ArrowLeft size={12} /> Learn
          </Link>
          <p className="mt-3 text-[10px] font-mono uppercase tracking-wider text-brand-sky">Knowledge check</p>
          <h1 className="mt-1 text-2xl font-bold">{lesson.title}</h1>
          <p className="mt-1 text-sm text-text-secondary">
            Answer all {questions.length} questions. Pass mark: {Math.round(lesson.assessment.mastery_threshold > 1 ? lesson.assessment.mastery_threshold : (lesson.assessment.mastery_threshold ?? 0.7) * 100)}%.
          </p>
        </div>

        {assessmentError && (
          <div role="alert" className="mb-4 rounded-xl border border-amber-500/30 bg-amber-500/10 p-3 text-sm text-amber-900">
            {assessmentError}
          </div>
        )}

        <div className="space-y-4">
          {questions.map((question, index) => {
            const result = assessmentResult?.results?.find((item: any) => item.index === index);
            const chosen = assessmentAnswers[String(index)];
            return (
              <section key={index} className="rounded-2xl border border-slate-200 bg-surface-base/80 p-5">
                <p className="mb-3 text-[10px] font-mono uppercase tracking-wider text-brand-sky">Question {index + 1}</p>
                <h2 className="mb-4 text-base font-semibold text-text-primary">{question.prompt || question.question || question.title}</h2>
                <div className="space-y-2">
                  {(question.options || []).map((option, optionIndex) => {
                    const isCorrect = result?.correct === true && chosen === optionIndex;
                    const isChosen = chosen === optionIndex;
                    const style = result
                      ? isCorrect
                        ? "border-green-500/50 bg-green-500/10 text-green-800"
                        : isChosen
                          ? "border-red-500/50 bg-red-500/10 text-red-800"
                          : "border-slate-200 bg-slate-100 text-text-secondary"
                      : isChosen
                        ? "border-brand-sky/50 bg-brand-sky/10 text-brand-sky"
                        : "border-slate-200 hover:border-white/20 hover:bg-slate-100";
                    return (
                      <button
                        key={optionIndex}
                        type="button"
                        disabled={!!assessmentResult}
                        onClick={() => setAssessmentAnswers((previous) => ({ ...previous, [String(index)]: optionIndex }))}
                        className={`w-full rounded-xl border px-4 py-3 text-left text-sm transition-all ${style}`}
                      >
                        <span className="mr-2 font-mono text-xs">{String.fromCharCode(65 + optionIndex)}.</span>
                        {option}
                        {result && isCorrect && <CheckCircle2 className="ml-2 inline h-4 w-4 text-green-400" />}
                        {result && isChosen && !result.correct && <XCircle className="ml-2 inline h-4 w-4 text-red-400" />}
                      </button>
                    );
                  })}
                </div>
                {result?.explanation && (
                  <p className="mt-3 rounded-lg bg-slate-100 p-3 text-xs leading-relaxed text-text-secondary">{result.explanation}</p>
                )}
              </section>
            );
          })}
        </div>

        {assessmentResult?.passed&&assessmentResult.formative_progress_saved===true&&<LessonMilestone title={lesson.title}/>}
        {assessmentResult?.passed && <LessonLearningHandoff key={lessonSlug} lessonSlug={lessonSlug} saved={assessmentResult.formative_progress_saved}/>}
        {assessmentResult && !assessmentResult.passed && (
          <div className="flex flex-col gap-2">
            <button
              type="button"
              onClick={() => {
                setAssessmentAnswers({});
                setAssessmentResult(null);
                setAssessmentError("");
              }}
              className="mt-5 rounded-xl border border-amber-500/30 bg-amber-500/10 px-4 py-3 text-sm font-semibold text-amber-900"
            >
              Practise these questions again
            </button>
            <button
              type="button"
              onClick={() => {setPhase("learn"); setCurrentStep(0); setAssessmentResult(null); setAssessmentAnswers({}); setAssessmentError("");}}
              className="mt-3 rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-4 py-3 text-sm font-semibold text-emerald-800 hover:bg-emerald-500/20"
            >
              <Rocket size={14} className="mr-2" />
              Review this skill
            </button>
          </div>
        )}

        <div className="mt-6 flex items-center justify-between gap-3">
          <button type="button" onClick={goBack} className="rounded-xl border border-slate-200 px-4 py-3 text-sm hover:bg-slate-100">
            <ArrowLeft size={14} className="mr-1 inline" /> Back to lesson
          </button>
          <button
            type="button"
            onClick={handleComplete}
            disabled={!allAnswered || saving || !!assessmentResult}
            className="rounded-xl bg-brand-sky px-5 py-3 text-sm font-bold text-white disabled:cursor-not-allowed disabled:opacity-40"
          >
            {saving ? <Loader2 className="inline h-4 w-4 animate-spin" /> : "Submit assessment"}
          </button>
        </div>
      </div>
    );
  }

  const step = lesson.steps[currentStep];
  const hasAuthoredPrediction = step.scored === false && step.widget_id === "execution_stepper"
    && step.simulation_engine_id === "programming_state_v1"
    && step.simulation_parameters?.prediction_required === true;
  const registeredWidget = hasRegisteredVisualWidget(step) ? WIDGET_REGISTRY[step.widget_id!]?.component : null;
  const StepWidget = (step.simulation_engine_id === "java_dispatch_v1" ? JavaDispatchLab : registeredWidget) as ComponentType<Record<string, unknown>> | null;
  const visualNeedsInteraction = hasRegisteredVisualWidget(step);
  const repairTeachingStep = lesson.steps.slice(0, currentStep).reverse().find(candidate =>
    candidate.step_id && candidate.content && ["explain", "discover", "intuition", "teach", "demonstrate"].includes(candidate.step_type as string)
  );
  const progress = ((currentStep + 1) / (lesson.steps.length + 1)) * 100;
  const hasLanguageLenses = lesson.steps.some(item => !!item.language_lenses);
  const preferredLanguage = hasLanguageLenses ? resolveTeachingLanguage(learnerProfile.preferred_language) : String(lesson.language || learnerProfile?.preferred_language || "cpp").toLowerCase();
  const preferredLanguageLabel = ({
    c: "C",
    cpp: "C++",
    java: "Java",
    python: "Python",
    javascript: "JavaScript",
  } as Record<string, string>)[preferredLanguage] || preferredLanguage.toUpperCase();
  const authoredLanguages = Array.from(new Set(
    (lesson.steps || [])
      .map((item) => String(item.language || "").trim())
      .filter(Boolean),
  ));
  const languageGuidance = hasLanguageLenses ? "Examples follow your study language. Compare other implementations without changing your saved preference." : authoredLanguages.length
    ? `This lesson's runnable examples use ${authoredLanguages.join(", ")}. Use the compiler for independent practice in ${preferredLanguageLabel}.`
    : `Use the compiler for independent solutions in ${preferredLanguageLabel}.`;
  const beatRoute = lessonBeatRoute(lesson.steps, currentStep, lesson.lesson_beats);
  const beatStepIndexes = LESSON_BEATS.map((beat) => lesson.steps.findIndex((candidate) => {
    const intentBeat = INTENT_TO_BEAT[String(candidate.instructional_intent || "").trim().toLowerCase()];
    return String(candidate.cresnel_phase || intentBeat || "").trim().toLowerCase() === beat.toLowerCase();
  }));
  const selectNotebookBeat = (beatIndex: number) => {
    const targetStep = beatStepIndexes[beatIndex];
    if (targetStep === undefined || targetStep < 0 || targetStep === currentStep) return;
    if (lesson.steps[currentStep]?.scored !== undefined && targetStep > currentStep) return; // Complete the current authored activity before unlocking later beats.
    invalidatePendingStepRequests();
    setCurrentStep(targetStep);
    setSelectedAnswer(null);
    setAnswerResult(null);
    setShowExplanation(false);
    setStepError("");
  };
  const hasAuthoredVisual = Boolean(StepWidget || step.cresnel_lab || hasAuthoredPrediction);
  const hasAuthoredTrace = Boolean(
    step.widget_id === "execution_stepper"
      || step.widget_id === "execution_lab"
      || step.component_id === "code_tracer",
  );
  const notebookEnabled = Boolean(beatRoute);

  return (
    <div className={`${notebookEnabled ? "max-w-5xl" : "max-w-3xl"} mx-auto px-4 py-8`}>
      <div className="mb-6">
        {resumedFromStep && (
          <p className="mb-3 rounded-lg border border-brand-sky/20 bg-brand-sky/5 px-3 py-2 text-xs text-brand-sky">
            Welcome back — your last position has been restored.
          </p>
        )}
        {resumeWarning && (
          <p role="status" className="mb-3 rounded-lg border border-amber-500/30 bg-amber-500/10 px-3 py-2 text-xs text-amber-900">
            {resumeWarning}
          </p>
        )}
        <div className="flex items-center justify-between mb-2">
          <div>
            <Link
              to="/academy"
              className="text-xs text-text-secondary hover:text-text-primary inline-flex items-center gap-1"
            >
              <ArrowLeft size={12} />
              Learn
            </Link>
            <h1 className="text-xl font-bold mt-1">{lesson.title}</h1>
            <p className="text-xs text-text-secondary">
              {lesson.domain} · {lesson.difficulty} · {lesson.duration_min} min
            </p>
          </div>
          <div className="text-right">
            <p className="text-xs text-text-secondary">
              Step {currentStep + 1}/{lesson.steps.length + 1}
            </p>
            <p className="text-xs text-text-secondary">Guided learning</p>
          </div>
        </div>
        <div
          className="h-2 rounded-full bg-slate-100 overflow-hidden"
          role="progressbar"
          aria-label="Lesson progress"
          aria-valuemin={0}
          aria-valuemax={100}
          aria-valuenow={Math.round(progress)}
        >
          <motion.div
            className="h-full bg-brand-sky"
            initial={{ width: 0 }}
            animate={{ width: `${progress}%` }}
            transition={{ duration: 0.3 }}
          />
        </div>
      </div>

      <CresnelRoute
        titles={beatRoute ? [...LESSON_BEATS] : lesson.steps.map(s=>s.title)}
        current={beatRoute?.current ?? currentStep}
        routeLabel={beatRoute ? "Seven-beat learning route" : "Sequential learning route"}
        routeKind={beatRoute ? "seven-beat" : "steps"}
      />

      <details className="mb-4 rounded-xl border border-emerald-200 bg-white p-3">
        <summary className="cursor-pointer text-sm font-medium text-emerald-800">Lesson context · {learningMode.label}</summary>
        <p className="mt-1 text-sm leading-6 text-text-primary">{learningMode.description}</p>
        <p className="mt-2 text-xs leading-5 text-text-secondary">Preferred coding language: {preferredLanguageLabel}. {languageGuidance}</p>
      </details>

      {lesson.quest && (
        <section className="mb-4 overflow-hidden rounded-xl border border-emerald-200 bg-emerald-50 p-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <p className="text-[10px] font-mono font-bold uppercase tracking-wider text-emerald-800">Story mission · {lesson.quest.chapter || "Academy quest"}</p>
            {lesson.quest.rank && <span className="rounded-full border border-emerald-200 bg-emerald-50 px-2.5 py-1 text-[10px] font-semibold text-emerald-800">{lesson.quest.rank}</span>}
          </div>
          {lesson.quest.story && <p className="mt-3 text-sm leading-6 text-text-primary">{lesson.quest.story}</p>}
          {lesson.quest.mission && (
            <div className="mt-3 rounded-xl border border-slate-200 bg-white p-3">
              <p className="text-[10px] font-bold uppercase tracking-wider text-emerald-800">Your mission</p>
              <p className="mt-1 text-sm leading-6 text-text-primary">{lesson.quest.mission}</p>
            </div>
          )}
          {lesson.quest.success_criteria?.length ? (
            <div className="mt-3">
              <p className="text-[10px] font-bold uppercase tracking-wider text-text-secondary">Quest objectives</p>
              <ul className="mt-2 grid gap-1.5 sm:grid-cols-2">
                {lesson.quest.success_criteria.map((criterion, index) => (
                  <li key={index} className="flex gap-2 text-xs leading-5 text-text-secondary">
                    <span className="font-mono text-emerald-800">{String(index + 1).padStart(2, "0")}</span>
                    {criterion}
                  </li>
                ))}
              </ul>
            </div>
          ) : null}
        </section>
      )}

      {lesson.learning_objectives?.length ? (
        <section className="mb-4 rounded-2xl border border-brand-sky/20 bg-brand-sky/5 p-4">
          <p className="text-[10px] font-mono uppercase tracking-wider text-brand-sky">By the end of this lesson</p>
          <ul className="mt-2 space-y-1.5">
            {lesson.learning_objectives.map((objective, index) => (
              <li key={index} className="flex gap-2 text-sm text-text-primary"><CheckCircle2 size={15} className="mt-0.5 shrink-0 text-brand-sky"/>{objective}</li>
            ))}
          </ul>
          {lesson.prerequisites?.length ? <p className="mt-3 text-xs text-text-secondary">Recommended first: {lesson.prerequisites.join(", ").split("_").join(" ")}</p> : null}
        </section>
      ) : null}

      <details className="mb-4" onToggle={event=>setResourcesOpen(event.currentTarget.open)}><summary className="cursor-pointer text-sm">Optional learning resources</summary>{resourcesOpen&&<Suspense fallback={<p role="status">Loading resources…</p>}><LearningResourcesPanel domain={lesson.domain} topic={[lessonSlug, lesson.title, ...(lesson.concepts || [])].join(" ")} /></Suspense>}</details>

      {(lesson.worked_examples?.length || lesson.common_misconceptions?.length || lesson.company_applications?.length || lesson.srs_cards?.length) ? (
        <details  className="mb-4 rounded-2xl border border-slate-200 bg-surface-base/70 p-4">
          <summary className="cursor-pointer text-sm font-semibold text-text-primary">Deep dive: worked examples, common mistakes and placement practice</summary>
          <div className="mt-4 space-y-5">
            {lesson.concepts?.length ? (
              <div><h3 className="text-xs font-bold uppercase tracking-wider text-brand-sky">Key concepts</h3><div className="mt-2 flex flex-wrap gap-2">{lesson.concepts.map((concept) => <span key={concept} className="rounded-full bg-slate-100 px-2.5 py-1 text-xs text-text-secondary">{concept}</span>)}</div></div>
            ) : null}
            {lesson.worked_examples?.length ? (
              <div><h3 className="text-xs font-bold uppercase tracking-wider text-brand-sky">Worked examples</h3><div className="mt-2 space-y-3">{lesson.worked_examples.map((example, index) => (
                <article key={index} className="rounded-xl border border-slate-200 p-3">
                  <h4 className="text-sm font-semibold text-text-primary">{example.title}</h4>
                  <pre className="mt-2 overflow-x-auto rounded-lg bg-black/20 p-2 text-xs text-text-secondary">{example.input}</pre>
                  <ol className="mt-2 list-decimal space-y-1 pl-5 text-xs text-text-secondary">{example.trace.map((line, lineIndex) => <li key={lineIndex}>{line}</li>)}</ol>
                  <p className="mt-2 text-sm font-semibold text-text-primary">Result: {example.output}</p>
                  <p className="mt-1 text-xs leading-5 text-text-secondary">{example.explanation}</p>
                </article>
              ))}</div></div>
            ) : null}
            {lesson.common_misconceptions?.length ? (
              <div><h3 className="text-xs font-bold uppercase tracking-wider text-brand-sky">Common mistakes to avoid</h3><div className="mt-2 space-y-2">{lesson.common_misconceptions.map((item, index) => (
                <div key={index} className="rounded-xl bg-amber-500/5 p-3"><p className="text-xs font-semibold text-amber-900">Misconception: {item.misconception}</p><p className="mt-1 text-xs leading-5 text-text-secondary">Correct idea: {item.correction}</p></div>
              ))}</div></div>
            ) : null}
            {lesson.company_applications?.length ? (
              <div><h3 className="text-xs font-bold uppercase tracking-wider text-brand-sky">How this appears in placement preparation</h3><div className="mt-2 grid gap-2 sm:grid-cols-2">{lesson.company_applications.map((item, index) => (
                <div key={index} className="rounded-xl border border-slate-200 p-3"><p className="text-sm font-semibold text-text-primary">{item.company}</p><p className="mt-1 text-xs text-text-secondary">{item.skill}</p><p className="mt-1 text-xs text-text-secondary">Practice: {item.practice}</p></div>
              ))}</div></div>
            ) : null}
            {lesson.srs_cards?.length ? (
              <div><h3 className="text-xs font-bold uppercase tracking-wider text-brand-sky">Quick revision cards</h3><div className="mt-2 space-y-2">{lesson.srs_cards.map((card, index) => (
                <details key={index} className="rounded-xl border border-slate-200 p-3"><summary className="cursor-pointer text-xs font-semibold text-text-primary">{card.question}</summary><p className="mt-2 text-xs leading-5 text-text-secondary">{card.answer}</p></details>
              ))}</div></div>
            ) : null}
          </div>
        </details>
      ) : null}

      <NotebookWorkspace
        enabled={notebookEnabled}
        title={step.title}
        topicId={[lessonSlug, lesson.title, lesson.skill_id].filter(Boolean).join(" ")}
        beatIndex={beatRoute?.current ?? currentStep}
        concept={(step.content || step.question || step.title).trim()}
        progress={progress}
        authoredVisual={hasAuthoredVisual}
        authoredTrace={hasAuthoredTrace}
        onBeatSelect={selectNotebookBeat}
        onReplay={() => setExperienceRevision((revision) => revision + 1)}
        onReset={retryCurrentStep}
      >
      <AnimatePresence mode="wait">
        <motion.div
          key={`${currentStep}:${experienceRevision}`}
          initial={{ opacity: 0, x: 20 }}
          animate={{ opacity: 1, x: 0 }}
          exit={{ opacity: 0, x: -20 }}
          transition={{ duration: 0.2 }}
          className="rounded-2xl border border-[#d7e5dc] bg-white p-4 sm:p-7"
        >
          <div className="flex items-start justify-between gap-3 mb-4">
            <div>
              <span className="text-[10px] font-mono uppercase tracking-wider text-brand-sky">
                {({explain:"Understand",interactive:"Experiment",practice:"Apply",predict_output:"Predict",fill_blank:"Build",order_steps:"Construct",code_lab:"Implement",sql_lab:"Query",debug_choice:"Debug",api_scenario:"Apply",ct_interactive:"Experiment",assessment:"Check"} as Record<string,string>)[step.step_type]??"Explore"}
              </span>
              <h2 className="text-lg font-bold mt-1">{step.title}</h2>
            </div>
            {["interactive", "practice", "predict_output", "fill_blank", "order_steps", "code_lab", "sql_lab", "debug_choice", "api_scenario"].includes(step.step_type) ? (
              <Lightbulb className="h-5 w-5 text-yellow-400 shrink-0" />
            ) : (
              <BookOpen className="h-5 w-5 text-brand-sky shrink-0" />
            )}
          </div>

          {step.content && (step.cresnel_phase ? <section className="cresnel-review" data-blossom={lesson.cresnel_theme}><div className="cr-narration">{step.cresnel_lab?<span aria-hidden="true"/>:<GuideCreature state={step.cresnel_phase==="predict"?"thinking":"speaking"}/>}<div><p className="cr-kicker">CRESNEL · {step.cresnel_phase.toUpperCase()}</p><NotebookText key={activeStepKey} text={step.content}/></div></div></section> : ["explain", "discover", "intuition", "teach", "demonstrate"].includes(step.step_type as string)
            ? <CaptainConcept key={lessonSlug + ":" + currentStep} title={step.title} content={step.content}/>
            : <div className="mb-4"><NotebookText key={activeStepKey} text={step.content}/></div>)}


          {step.visual && (
            <section className="mb-4 rounded-2xl border border-slate-200 bg-slate-50 p-4" aria-label="Lesson visual model">
              <p className="text-[10px] font-mono font-semibold uppercase tracking-wider text-brand-sky">BountyForge · visual model</p>
              <p className="mt-2 whitespace-pre-wrap text-sm leading-6 text-text-primary">{step.visual}</p>
            </section>
          )}

          {StepWidget && !hasAuthoredPrediction && (
            <section className="mb-4 rounded-2xl border border-[var(--nb-border,#bde6dc)] bg-[var(--nb-surface,#f4fdfa)] p-3" aria-label="Interactive lesson visual">
              <Suspense fallback={<p role="status" className="p-4 text-sm text-text-secondary">Opening interactive visual…</p>}>
                <StepWidget
                  key={activeStepKey}
                  {...(step.simulation_parameters || {})}
                  parameters={step.simulation_parameters}
                  starterCode={step.simulation_parameters?.starter_code ?? step.simulation_parameters?.starterCode ?? ""}
                  testCases={step.simulation_parameters?.test_cases ?? step.simulation_parameters?.testCases ?? []}
                  functionName={step.simulation_parameters?.function_name ?? step.simulation_parameters?.functionName}
                  signature={step.simulation_parameters?.signature}
                  description={step.simulation_parameters?.description ?? step.content}
                  language={String(step.language ?? step.simulation_parameters?.language ?? lesson.language ?? (lessonSlug.toLowerCase().startsWith("java.") ? "java" : "python")).toLowerCase()}
                  scored={step.scored !== false}
                  formativeOnly={step.widget_id === "decision_card" && step.scored === false}
                  question={String(step.simulation_parameters?.question ?? step.question ?? step.title)}
                  correctIndex={typeof step.simulation_parameters?.correct_index === "number" ? step.simulation_parameters.correct_index : undefined}
                  explanation={String(step.simulation_parameters?.explanation ?? step.explanation ?? "")}
                  simulationView={simulationView}
                  stack={simulationView?.stack}
                  heap={simulationView?.heap}
                  sessionId={runtimeSession?.session_id}
                  sessionStudentId={runtimeSession?.student_id}
                  skillId={lesson.skill_id}
                  currentValue={simulationView?.current_value}
                  memory={simulationView?.memory}
                  pointers={simulationView?.pointers}
                  output={simulationView?.output}
                  variables={simulationView?.variables}
                  current_line={simulationView?.current_line}
                  onComplete={(correct: boolean) => {
                    recordInteractionOutcome(
                      activeStepKey,
                      correct === true,
                      correct === true
                        ? "Visual interaction complete. Continue to the next step."
                        : "The visual check is not complete yet. Adjust the model and try again.",
                    );
                  }}
                  onAction={handleVisualAction}
                />
              </Suspense>
              {(step.widget_id === "execution_stepper" || step.widget_id === "execution_lab") && !ctInteracted && <button type="button" className="mt-2 text-sm underline" onClick={() => setCtInteracted(true)}>Continue without finishing the trace (no assessment credit)</button>}
              <p className="mt-2 text-xs leading-5 text-text-secondary">Explore the model, then continue. This interaction is formative and does not by itself change mastery, XP or readiness.</p>
            </section>
          )}

          {(!StepWidget || hasAuthoredPrediction) && (step.simulation_parameters || step.simulation_engine_id) && (
            <section className="mb-4 rounded-2xl border border-[#e8d6c3] bg-[#fffaf4] p-3" aria-label="Concept simulation">
              <ConceptSimulation
                key={activeStepKey}
                params={step.simulation_parameters || {}}
                widgetId={step.widget_id}
                engineId={step.simulation_engine_id}
                reducedMotion={reducedMotion}
                onEvidence={() => setCtInteracted(true)}
              />
              <p className="mt-2 text-xs leading-5 text-text-secondary">Explore the state transitions, then continue. Formative exploration never substitutes for an independent assessment.</p>
            </section>
          )}

          {step.step_type === "visual_lab" && step.widget_id && !StepWidget && !hasAuthoredPrediction && (
            <section role="status" className="mb-4 rounded-2xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-950">
              <p className="font-semibold">This interactive visual is not available in this release.</p>
              <p className="mt-1">The written visual model above remains available. You may continue, but this step is not counted as interactive evidence or mastery.</p>
            </section>
          )}

          {currentStep===0&&!lesson.cresnel_theme&&lesson.skill_id&&<ConceptExperiment key={lessonSlug} skill={lesson.skill_id}/>}
          {GoldenCTLab && !lesson.cresnel_theme && searchParams.get("golden")==="1" && currentStep===0 && lesson.skill_id && <Suspense fallback={<p>Loading formative developer preview…</p>}><GoldenCTLab key={lessonSlug} skill={lesson.skill_id} lesson={lesson.slug || lesson.id}/></Suspense>}

          {step.example && (
            <div className="rounded-xl border border-slate-200 bg-slate-100 p-4 mb-4">
              <p className="text-xs font-mono text-brand-secondary">{step.example}</p>
            </div>
          )}

          {step.request_preview && (
            <div className="mb-4 rounded-xl border border-slate-200 bg-[#101820] p-4">
              <p className="mb-2 text-[10px] font-mono uppercase tracking-wider text-sky-300">Request / response context</p>
              <pre className="overflow-x-auto whitespace-pre-wrap text-xs leading-5 text-slate-100">{step.request_preview}</pre>
            </div>
          )}

          {step.log_output && (
            <div className="mb-4 rounded-xl border border-amber-500/20 bg-amber-500/5 p-4">
              <p className="mb-2 text-[10px] font-mono uppercase tracking-wider text-amber-900">Observed log</p>
              <pre className="overflow-x-auto whitespace-pre-wrap text-xs leading-5 text-amber-100">{step.log_output}</pre>
            </div>
          )}

          {currentStep===0 && searchParams.get("cresnel_review")==="1" && <Suspense fallback={<p role="status">Loading Cresnel review…</p>}><CresnelReview key={lessonSlug} lessonSlug={lessonSlug} preferredLanguage={preferredLanguage}/></Suspense>}
          {step.cresnel_lab && <Suspense fallback={<p role="status">Opening interactive experiment…</p>}><FoundationLabSlot lessonSlug={lessonSlug} preferredLanguage={preferredLanguage}/></Suspense>}
          <CresnelDoubts key={lessonSlug+":"+currentStep} lessonSlug={lessonSlug} title={step.title} facts={contextFacts(step,showExplanation?answerResult?.explanation:undefined,revealHints(step.hints,hintsRevealed))} feedback={answerResult?.correct}/>
          {step.language_lenses ? <LanguageTeachingLab key={lessonSlug + ":" + currentStep} lenses={step.language_lenses} preferredLanguage={preferredLanguage}/> : step.teaching_cases && step.teaching_cases.length >= 2 && <TeachingCaseLab key={lessonSlug + ":" + currentStep} cases={step.teaching_cases} language={step.language || lesson.language}/>}

          {step.code && !step.language_lenses && !step.teaching_cases?.length && (
            <pre className="mb-4 overflow-x-auto rounded-xl border border-slate-200 bg-[#101820] p-4 text-sm leading-6 text-slate-100">
              <code>{step.code}</code>
            </pre>
          )}

          {step.formula && (
            <div className="rounded-xl border border-brand-sky/30 bg-brand-sky/10 p-4 mb-4">
              <p className="text-sm font-mono text-brand-sky">{step.formula}</p>
            </div>
          )}

          {step.tip && (
            <div className="rounded-xl border border-yellow-500/30 bg-yellow-500/10 p-3 mb-4">
              <p className="text-xs text-amber-900">💡 {step.tip}</p>
            </div>
          )}

          {step.hints && step.hints.length > 0 && (
            <div className="mb-4 rounded-xl border border-yellow-500/20 bg-yellow-500/5 p-3">
              <button
                type="button"
                onClick={() => setHintsRevealed((count) => Math.min(count + 1, step.hints!.length))}
                disabled={hintsRevealed >= step.hints.length}
                className="text-xs font-semibold text-amber-900 disabled:opacity-50"
              >
                {hintsRevealed >= step.hints.length ? "All hints revealed" : `Reveal hint ${hintsRevealed + 1} of ${step.hints.length}`}
              </button>
              {hintsRevealed > 0 && (
                <ol className="mt-2 list-decimal space-y-2 pl-5 text-xs leading-relaxed text-text-secondary">{revealHints(step.hints,hintsRevealed).map((hint,i)=><li key={i}>{hint}</li>)}</ol>
              )}
            </div>
          )}
          {stepError && (
            <p role="alert" className="mb-4 rounded-lg border border-red-500/30 bg-red-500/10 p-3 text-xs text-red-800">
              {stepError}
            </p>
          )}

          {step.step_type === "order_steps" && (
            <div className="mb-4 rounded-xl border border-slate-200 bg-slate-50 p-4">
              {step.prompt && <p className="mb-3 text-sm font-semibold text-text-primary">{step.prompt}</p>}
              <ol className="space-y-2" aria-label="Reorder the steps">
                {sequenceOrder.map((optionIndex, position) => (
                  <li key={optionIndex} className="flex items-center gap-2 rounded-lg border border-slate-200 bg-surface-base px-3 py-2">
                    <span className="w-6 shrink-0 text-center font-mono text-xs text-brand-sky">{position + 1}</span>
                    <span className="min-w-0 flex-1 text-sm text-text-primary">{step.options?.[optionIndex]}</span>
                    <button
                      type="button"
                      aria-label={`Move ${step.options?.[optionIndex]} up`}
                      disabled={position === 0 || showExplanation || saving}
                      onClick={() => setSequenceOrder((order) => {
                        const next = [...order];
                        [next[position - 1], next[position]] = [next[position], next[position - 1]];
                        return next;
                      })}
                      className="rounded-md p-1 hover:bg-slate-100 disabled:opacity-30"
                    >
                      <ChevronUp size={16} />
                    </button>
                    <button
                      type="button"
                      aria-label={`Move ${step.options?.[optionIndex]} down`}
                      disabled={position === sequenceOrder.length - 1 || showExplanation || saving}
                      onClick={() => setSequenceOrder((order) => {
                        const next = [...order];
                        [next[position], next[position + 1]] = [next[position + 1], next[position]];
                        return next;
                      })}
                      className="rounded-md p-1 hover:bg-slate-100 disabled:opacity-30"
                    >
                      <ChevronDown size={16} />
                    </button>
                  </li>
                ))}
              </ol>
              <button
                type="button"
                onClick={() => void handleSequenceAnswer()}
                disabled={saving || showExplanation || sequenceOrder.length < 2}
                className="mt-3 min-h-10 rounded-lg bg-brand-sky px-4 text-sm font-semibold text-white disabled:opacity-40"
              >
                {saving ? "Checking…" : "Check sequence"}
              </button>
              {showExplanation && answerResult?.correctOrder && (
                <p className="mt-3 text-xs leading-relaxed text-text-secondary">
                  Correct sequence: {answerResult.correctOrder.map((index) => step.options?.[index]).join(" → ")}
                </p>
              )}
            </div>
          )}

          {step.step_type === "code_lab" && (
            <div className="mb-4 rounded-xl border border-slate-200 bg-slate-50 p-4">
              {step.prompt && <p className="mb-3 text-sm font-semibold text-text-primary">{step.prompt}</p>}
              <div className="mb-2 flex items-center justify-between text-[11px] text-text-secondary">
                <span>{codeLabLanguage(step) === "javascript" ? "JavaScript · disposable browser worker" : `${codeLabLanguage(step).toUpperCase()} · isolated browser compiler`}</span>
                <button
                  type="button"
                  disabled={saving}
                  onClick={() => { setCodeDraft(step.starter_code || ""); setCodeLabResult(null); setAnswerResult(null); setShowExplanation(false); setStepError(""); }}
                  className="inline-flex items-center gap-1 rounded-md px-2 py-1 hover:bg-slate-100"
                >
                  <RotateCcw size={12} /> Reset starter
                </button>
              </div>
              <textarea
                aria-label="Edit the exercise code"
                spellCheck={false}
                autoCapitalize="off"
                autoCorrect="off"
                value={codeDraft}
                onChange={(event) => { setCodeDraft(event.target.value); setCodeLabResult(null); setAnswerResult(null); setShowExplanation(false); setStepError(""); }}
                disabled={saving}
                rows={9}
                className="w-full resize-y rounded-lg border border-slate-200 bg-[#101820] p-3 font-mono text-xs leading-6 text-slate-100 outline-none focus:border-brand-sky"
              />
              <div className="mt-3 flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => void handleRunCodeLab()}
                  disabled={saving || !codeDraft.trim()}
                  className="inline-flex min-h-10 items-center gap-2 rounded-lg bg-brand-sky px-4 text-sm font-semibold text-white disabled:opacity-40"
                >
                  <Play size={14} /> {saving ? "Running…" : "Run code"}
                </button>
                <span className="text-[11px] text-text-secondary">No server compiler call for this exercise.</span>
              </div>
              {codeLabResult && (
                <div className={`mt-3 rounded-lg border p-3 ${codeLabResult.passed ? "border-green-500/30 bg-green-500/10" : "border-amber-500/30 bg-amber-500/10"}`}>
                  <p className="mb-2 text-xs font-semibold">
                    {codeLabResult.passed ? "Output check passed" : "Output check not passed"}
                  </p>
                  <p className="text-[11px] text-text-secondary">Your output</p>
                  <pre className="mt-1 overflow-x-auto whitespace-pre-wrap font-mono text-xs text-text-primary">{codeLabResult.stdout || (codeLabResult.stderr ? "" : "(no output)")}</pre>
                  {codeLabResult.stderr && <pre className="mt-2 overflow-x-auto whitespace-pre-wrap text-xs text-red-800">{codeLabResult.stderr}</pre>}
                  <p className="mt-2 text-[11px] text-text-secondary">The expected output stays hidden; use the feedback and hints to revise your code.</p>
                </div>
              )}
              {codeDraft.trim() && <CodeTracer key={lessonSlug+":"+currentStep} code={codeDraft} language={codeLabLanguage(step)} className="mt-4"/>}
            </div>
          )}

          {step.step_type === "sql_lab" && (
            <div className="mb-4 rounded-xl border border-slate-200 bg-slate-50 p-4">
              {step.prompt && <p className="mb-3 text-sm font-semibold text-text-primary">{step.prompt}</p>}
              {step.schema_preview && (
                <div className="mb-3">
                  <p className="mb-1 text-[11px] font-semibold uppercase tracking-wide text-text-secondary">Schema</p>
                  <pre className="overflow-x-auto rounded-lg bg-[#101820] p-3 font-mono text-xs leading-5 text-slate-100">{step.schema_preview}</pre>
                </div>
              )}
              {step.sample_data && (
                <div className="mb-3">
                  <p className="mb-1 text-[11px] font-semibold uppercase tracking-wide text-text-secondary">Sample rows</p>
                  <pre className="overflow-x-auto rounded-lg bg-[#101820] p-3 font-mono text-xs leading-5 text-slate-100">{step.sample_data}</pre>
                </div>
              )}
              <label className="mb-1 block text-[11px] font-semibold uppercase tracking-wide text-text-secondary" htmlFor="lesson-sql-query">Your SQL query</label>
              <textarea
                id="lesson-sql-query"
                aria-label="Write your SQL query"
                spellCheck={false}
                autoCapitalize="off"
                autoCorrect="off"
                value={textAnswer}
                onChange={(event) => setTextAnswer(event.target.value)}
                disabled={showExplanation || saving}
                rows={7}
                maxLength={8000}
                placeholder={step.answer_placeholder || "SELECT ..."}
                className="w-full resize-y rounded-lg border border-slate-200 bg-[#101820] p-3 font-mono text-xs leading-6 text-slate-100 outline-none focus:border-brand-sky disabled:opacity-60"
              />
              <div className="mt-3 flex items-center justify-between gap-2">
                <span className="text-[11px] text-text-secondary">Fresh in-memory SQLite dataset · no paid compiler call</span>
                <button
                  type="button"
                  onClick={() => void handleTextAnswer()}
                  disabled={!textAnswer.trim() || saving || showExplanation}
                  className="min-h-10 rounded-lg bg-brand-sky px-4 text-sm font-semibold text-white disabled:cursor-not-allowed disabled:opacity-40"
                >
                  {saving ? "Checking…" : "Check query"}
                </button>
              </div>
              {answerResult?.sqlResults && answerResult.sqlResults.length > 0 && (
                <pre className="mt-3 overflow-x-auto rounded-lg bg-[#101820] p-3 font-mono text-xs leading-5 text-slate-100">{JSON.stringify(answerResult.sqlResults, null, 2)}</pre>
              )}
            </div>
          )}

          {(step.step_type === "predict_output" || step.step_type === "fill_blank") && (
            <div className="mb-4 rounded-xl border border-slate-200 bg-slate-50 p-4">
              {step.prompt && <p className="mb-3 text-sm font-semibold text-text-primary">{step.prompt}</p>}
              <div className="flex flex-col gap-2 sm:flex-row">
                <input
                  type="text"
                  aria-label="Your answer"
                  value={textAnswer}
                  onChange={(event) => setTextAnswer(event.target.value)}
                  onKeyDown={(event) => {
                    if (event.key === "Enter" && !saving && !showExplanation && textAnswer.trim()) {
                      void handleTextAnswer();
                    }
                  }}
                  placeholder={step.answer_placeholder || "Type your answer"}
                  disabled={showExplanation || saving}
                  maxLength={1000}
                  className="min-h-11 min-w-0 flex-1 rounded-lg border border-slate-200 bg-surface-base px-3 text-sm text-text-primary outline-none focus:border-brand-sky disabled:opacity-60"
                />
                <button
                  type="button"
                  onClick={() => void handleTextAnswer()}
                  disabled={!textAnswer.trim() || saving || showExplanation}
                  className="min-h-11 rounded-lg bg-brand-sky px-4 text-sm font-semibold text-white disabled:cursor-not-allowed disabled:opacity-40"
                >
                  {saving ? "Checking…" : "Check answer"}
                </button>
              </div>
              {showExplanation && answerResult?.correctAnswer && !answerResult.correct && (
                <p className="mt-3 text-xs text-text-secondary">
                  Expected answer: <code className="rounded bg-slate-100 px-1.5 py-0.5 text-brand-sky">{answerResult.correctAnswer}</code>
                </p>
              )}
            </div>
          )}

          {(["interactive", "practice", "debug_choice", "api_scenario"].includes(step.step_type)) &&
            step.options && (
              <div className="space-y-2 mb-4">
                {step.options.map((opt, idx) => {
                  const isSelected = selectedAnswer === idx;
                  const isCorrect = answerResult?.correctIndex === idx;
                  let cls =
                    "w-full text-left rounded-xl border px-4 py-3 text-sm transition-all ";
                  if (showExplanation) {
                    if (isCorrect) {
                      cls += "border-green-500/50 bg-green-500/10 text-green-800";
                    } else if (isSelected && !isCorrect) {
                      cls += "border-red-500/50 bg-red-500/10 text-red-800";
                    } else {
                      cls += "border-slate-200 bg-slate-100 text-text-secondary";
                    }
                  } else {
                    cls += isSelected
                      ? "border-brand-sky/50 bg-brand-sky/10 text-brand-sky"
                      : "border-slate-200 hover:border-white/20 hover:bg-slate-100";
                  }

                  return (
                    <button
                      key={idx}
                      onClick={() => handleAnswer(idx)}
                      disabled={showExplanation}
                      className={cls}
                    >
                      <span className="font-mono mr-2 text-xs">
                        {String.fromCharCode(65 + idx)}.
                      </span>
                      {opt}
                      {showExplanation && isCorrect && (
                        <CheckCircle2 className="inline ml-2 h-4 w-4 text-green-400" />
                      )}
                      {showExplanation && isSelected && !isCorrect && (
                        <XCircle className="inline ml-2 h-4 w-4 text-red-400" />
                      )}
                    </button>
                  );
                })}
              </div>
            )}

            {step.step_id && ["explain", "discover", "intuition", "teach", "demonstrate"].includes(step.step_type as string) && step.content && (
              <LessonExplanation key={lessonSlug + ":" + step.step_id} lessonId={lessonSlug} stepId={step.step_id} content={step.content} example={step.example} reason={step.tip}/>
            )}

            {showExplanation && answerResult && (
              <motion.div
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                className={`rounded-xl border p-4 mb-4 ${
                  answerResult.correct
                    ? "border-green-500/30 bg-green-500/10"
                    : "border-red-500/30 bg-red-500/10"
                }`}
              >
                <p
                  className={`mb-1 text-xs font-bold uppercase tracking-wide ${
                    answerResult.correct ? "text-green-800" : "text-red-800"
                  }`}
                >
                  {answerResult.correct ? "Correct — nice work" : "Not quite — learn from the feedback"}
                </p>
                <p className="text-sm leading-6 text-text-primary">
                  {answerResult.explanation || "Review the worked example and try the concept again."}
                </p>
                {!answerResult.correct && repairTeachingStep?.step_id && (
                  <LessonExplanation key={lessonSlug + ":repair:" + currentStep} lessonId={lessonSlug} stepId={repairTeachingStep.step_id} content={repairTeachingStep.content} example={repairTeachingStep.example} reason={answerResult.explanation} intervention />
                )}
                {!answerResult.correct && step.step_type !== "code_lab" && (
                  <button
                    type="button"
                    onClick={retryCurrentStep}
                    className="mt-3 rounded-lg border border-slate-300 px-3 py-2 text-xs font-semibold text-text-primary hover:bg-slate-100"
                  >
                    Try again
                  </button>
                )}
              </motion.div>
            )}

            {step.step_type === "ct_interactive" && (
              <div className="mb-6 rounded-2xl border border-slate-200 bg-surface-base/80 p-6">
                {step.component_id === "abstraction_builder" && (
                  <AbstractionBuilder
                    task={step.props?.task ?? "identify_irrelevant"}
                    onComplete={(result: any) => {
                      recordInteractionOutcome(activeStepKey, result?.correct === true, result?.explanation ?? "Interaction complete. Continue to the next step.");
                    }}
                  />
                )}
                {step.component_id === "decomposition_builder" && (
                  <DecompositionBuilder
                    task={step.props?.task ?? "split_subtasks"}
                    onComplete={(result: any) => {
                      recordInteractionOutcome(activeStepKey, result?.correct === true, result?.explanation ?? "Interaction complete. Continue to the next step.");
                    }}
                  />
                )}
                {step.component_id === "pattern_matcher" && (
                  <PatternMatcher
                    task={step.props?.task ?? "find_similarities"}
                    onComplete={(result: any) => {
                      recordInteractionOutcome(activeStepKey, result?.correct === true, result?.explanation ?? "Interaction complete. Continue to the next step.");
                    }}
                  />
                )}
                {step.component_id === "truth_table_builder" && (
                  <TruthTableBuilder
                    task={step.props?.task ?? "boolean_logic"}
                    onComplete={(result: any) => {
                      recordInteractionOutcome(activeStepKey, result?.correct === true, result?.explanation ?? "Interaction complete. Continue to the next step.");
                    }}
                  />
                )}
                {step.component_id === "memory_diagram" && (
                  <MemoryDiagram
                    task={step.props?.task ?? "variable_model"}
                    onComplete={(result: any) => {
                      recordInteractionOutcome(activeStepKey, result?.correct === true, result?.explanation ?? "Interaction complete. Continue to the next step.");
                    }}
                  />
                )}
                {step.component_id === "algorithm_designer" && (
                  <AlgorithmDesigner
                    task={step.props?.task ?? "step_by_step"}
                    onComplete={(result: any) => {
                      recordInteractionOutcome(activeStepKey, result?.correct === true, result?.explanation ?? "Interaction complete. Continue to the next step.");
                    }}
                  />
                )}
                {step.component_id === "code_tracer" && (
                  <div className="space-y-3">
                    <CodeTracer code={step.code ?? ""} language={step.language || "python"} className="mt-0" />
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => {
                        recordInteractionOutcome(activeStepKey, true, "Code trace reviewed. Continue to the next step.");
                      }}
                      disabled={ctInteracted}
                    >
                      I've reviewed the trace
                    </Button>
                  </div>
                )}
              </div>
            )}

            {step.page_type && (
              <DynamicLessonPage
                pageType={step.page_type}
                language={lesson?.language || "python"}
                lessonId={lessonSlug}
                lessonData={step}
                onComplete={() => {
                  recordInteractionOutcome(activeStepKey, true, "Page interaction complete. Continue to the next step.");
                }}
              />
            )}
            <div className="flex items-center justify-between mt-4">
              <button
                onClick={goBack}
                disabled={currentStep === 0}
                className="rounded-xl border border-slate-200 px-4 py-2 text-sm disabled:opacity-30 hover:bg-slate-100"
              >
                <ArrowLeft size={14} className="inline mr-1" />
                Back
              </button>

            <div className="flex items-center gap-2 text-xs text-text-secondary">
              <span>
                {correctCount}/{attemptedCount} practice checks correct
              </span>
            </div>

            <button
              onClick={() => void goNext()}
              disabled={saving || (
                ["interactive", "practice", "predict_output", "fill_blank", "order_steps", "debug_choice", "api_scenario"].includes(step.step_type)
                && !answerResult?.correct
               ) || (step.step_type === "code_lab" && !codeLabResult?.passed) || (step.step_type === "sql_lab" && !answerResult?.correct) || (step.step_type === "ct_interactive" && !ctInteracted) || (step.step_type === "visual_lab" && visualNeedsInteraction && !ctInteracted)}
              className="rounded-xl bg-brand-sky px-4 py-2 text-sm text-white hover:bg-brand-sky/90 disabled:opacity-50"
            >
              {saving ? (
                <Loader2 className="inline h-4 w-4 animate-spin" />
              ) : currentStep === lesson.steps.length - 1 ? (
                <>
                  Knowledge check <Trophy size={14} className="inline ml-1" />
                </>
              ) : (
                <>
                  Continue <ChevronRight size={14} className="inline ml-1" />
                </>
              )}
            </button>
          </div>
        </motion.div>
      </AnimatePresence>
      </NotebookWorkspace>
    </div>
  );
}
