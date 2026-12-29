import { useState, useEffect, useCallback, useRef, Suspense } from "react";
import { useParams, useNavigate, Link } from "react-router-dom";
import { motion, AnimatePresence } from "framer-motion";
import {
  ArrowLeft, CheckCircle2, Play, Lightbulb, BookOpen, Terminal,
  Database, RefreshCw, RefreshCw as Refresh
} from "lucide-react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";
import LessonLearningHandoff from "@/components/learning/LessonLearningHandoff";
import api from "@/services/api";
import { WIDGET_REGISTRY, getWidget } from "@/components/widgets/widgetRegistry";
import DecisionCard from "@/components/widgets/DecisionCard";


type LessonStep = {
  id: string;
  step_type: "explain" | "interactive" | "practice" | "assessment" |
    "predict_output" | "fill_blank" | "order_steps" | "code_lab" |
    "sql_lab" | "debug_choice" | "api_scenario";
  title: string;
  content?: string;
  visual?: string;
  instruction?: string;
  prompt?: string;
  options?: Array<{ id: string; text: string; correct?: boolean }>;
  correct_index?: number;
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
  simulation_engine_id?: string;
  widget_id?: string;
  scored?: boolean;
  assessment_ref?: string;
  instructional_intent?: string;
  simulation_parameters?: Record<string, unknown>;
  misconception_feedback?: Record<string, string>;
  expected_assignment?: Record<string, unknown>;
  hints?: string[];
  code?: string;
  buggy_code?: string;
  fix_steps?: string[];
};

type LessonContent = {
  id: string;
  slug: string;
  title: string;
  icon?: string;
  concept: string;
  mental_model: string;
  canonical_skill: string;
  estimated_minutes: number;
  diamonds: number;
  mastery_evidence: string[];
  why_this_matters: string;
  builds_toward: string;
  steps: LessonStep[];
};

type AnswerResult = {
  correct: boolean | null;
  score: number;
  max_score: number;
  feedback: string;
  next_state: string;
  misconception_id: string | null;
} | null;

export default function LessonLab() {
  const { slug } = useParams();
  const navigate = useNavigate();
  const [lesson, setLesson] = useState<LessonContent | null>(null);
  const [loading, setLoading] = useState(true);
  const [currentStepIndex, setCurrentStepIndex] = useState(0);
  const [phase, setPhase] = useState<"learn" | "feedback" | "completed">("learn");
  const [answerResult, setAnswerResult] = useState<AnswerResult>(null);
  const [stepError, setStepError] = useState("");
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [sessionStudentId, setSessionStudentId] = useState<string | null>(null);
  const [simulationView, setSimulationView] = useState<Record<string, unknown> | null>(null);
  const [reviewedTrace, setReviewedTrace] = useState<{ cursor: number; completed: boolean } | null>(null);
  const busyRef = useRef(false);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    let cancelled = false;
    const init = async () => {
      setLoading(true);
      setSimulationView(null);
      setReviewedTrace(null);
      setStepError("");
      try {
        // Load lesson content - try the vertical slice API first
        let lessonData: any = null;
        try {
          const resp = await fetch(`/api/v1/lesson/${slug}`);
          if (resp.ok) {
            lessonData = await resp.json();
          }
        } catch {
          // fall through
        }

        // If not found in vertical slice, try lessons API
        if (!lessonData) {
          try {
            const resp = await api.lessons.get(slug);
            lessonData = resp?.data ?? resp;
          } catch {
            // lesson not found
          }
        }

        if (cancelled || !lessonData) {
          setLoading(false);
          return;
        }

        const lessonContent: LessonContent = {
          id: lessonData.id || slug,
          slug,
          title: lessonData.title || "Untitled Lesson",
          icon: lessonData.icon || "📚",
          concept: lessonData.concept || "concept",
          mental_model: lessonData.mental_model || "",
          canonical_skill: lessonData.canonical_skill || "",
          estimated_minutes: lessonData.estimated_minutes || 15,
          diamonds: lessonData.diamonds || 50,
          mastery_evidence: lessonData.mastery_evidence || [],
          why_this_matters: lessonData.why_this_matters || "",
          builds_toward: lessonData.builds_toward || "",
          steps: (lessonData.steps || []).map((s: any, idx: number) => ({
            id: s.id || `${slug}_step_${idx}`,
            step_type: s.step_type || "explain",
            title: s.title || "Step",
            content: s.content,
            visual: s.visual,
            instruction: s.instruction,
            prompt: s.prompt,
            options: s.options,
            correct_index: s.correct_index,
            correct_order: s.correct_order,
            explanation: s.explanation,
            starter_code: s.starter_code || s.code,
            signature: s.signature,
            description: s.description,
            test_cases: s.test_cases,
            hidden_tests: s.hidden_tests,
            passing_score: s.passing_score,
            max_attempts: s.max_attempts,
            language: s.language,
            answer: s.answer,
            expected_output: s.expected_output,
            simulation_engine_id: s.simulation_engine_id,
            widget_id: s.widget_id,
            scored: s.scored,
            assessment_ref: s.assessment_ref,
            instructional_intent: s.instructional_intent,
            simulation_parameters: s.simulation_parameters,
            misconception_feedback: s.misconception_feedback,
            expected_assignment: s.expected_assignment,
            hints: s.hints,
            code: s.code,
            buggy_code: s.buggy_code,
            fix_steps: s.fix_steps,
          })),
        };

        setLesson(lessonContent);

        // Start/resume the durable runtime session by the canonical module ID.
        // The skill is metadata; using it here creates a different session key.
        if (slug) {
          try {
            const started = await api.lessonRuntime.startSession(slug);
            const maxStepIndex = Math.max(lessonContent.steps.length - 1, 0);
            const resumedStepIndex = Number.isInteger(started.current_step_index)
              ? Math.max(0, Math.min(started.current_step_index, maxStepIndex))
              : 0;
            setCurrentStepIndex(resumedStepIndex);
            setSessionId(started.session_id);
            setSessionStudentId(started.student_id);

            // Rehydrate the public simulation state for the server-owned cursor.
            // The runtime API addresses steps by lesson/index, not by the
            // authored display id used by the notebook payload.
            const resumedStep = lessonContent.steps[resumedStepIndex];
            if (resumedStep?.simulation_engine_id) {
              void (async () => {
                try {
                  const view = await api.lessonRuntime.getSimulationView(
                    started.session_id,
                    started.student_id,
                    `${slug}_step_${resumedStepIndex}`,
                  );
                  if (!cancelled && view?.view) setSimulationView(view.view);
                } catch {
                  // fail-open - the widget can still render its authored state
                }
              })();
            }
            if (started.completed || started.state === "completed") {
              setPhase("completed");
            }
          } catch (error: any) {
            // Keep the lesson readable, but show why durable progression is blocked.
            // In particular, a version conflict must not look like a missing lesson.
            if (!cancelled) setStepError(error?.message || "Your lesson session could not be started. Progress is not being saved.");
          }
        }
      } catch {
        // error handling
      } finally {
        if (!cancelled) setLoading(false);
      }
    };
    init();
    return () => { cancelled = true; };
  }, [slug]);

  const currentStep = lesson?.steps[currentStepIndex];

  const openSavedStep = useCallback(async (cursor: number, completed: boolean) => {
    setReviewedTrace(null);
    setSimulationView(null);
    setAnswerResult(null);
    if (completed) {
      setPhase("completed");
      return;
    }
    setCurrentStepIndex(cursor);
    setPhase("learn");
    if (sessionId && sessionStudentId && lesson?.steps[cursor]?.simulation_engine_id) {
      const next = await api.lessonRuntime.getSimulationView(sessionId, sessionStudentId, `${slug}_step_${cursor}`).catch(() => null);
      if (next?.view) setSimulationView(next.view);
    }
  }, [lesson, sessionId, sessionStudentId, slug]);

  // Handle widget action submission
  const handleWidgetAction = useCallback(
    async (action: string, payload: Record<string, unknown> = {}) => {
      if (!sessionId || !sessionStudentId || busyRef.current || reviewedTrace || action === "run_local") return;
      busyRef.current = true;
      setSaving(true);
      setStepError("");
      try {
        const result = await api.lessonRuntime.submitInteraction(
          sessionId,
          sessionStudentId,
          action,
          { ...payload, submission_id: `lab_${crypto.randomUUID()}` },
          `${slug}_step_${currentStepIndex}`,
        );

        setAnswerResult({
          correct: result.correct,
          score: result.score,
          max_score: result.max_score,
          feedback: result.feedback,
          next_state: result.next_state,
          misconception_id: result.misconception_id,
        });

        // The server persists "presenting" after a successful transition.
        // Use its exact cursor instead of guessing from a state label or timer.
        const cursor = result.current_step_index;
        const completed = result.completed === true || result.next_state === "completed";
        const advanced = typeof cursor === "number" && Number.isInteger(cursor) &&
          cursor > currentStepIndex && cursor < (lesson?.steps.length || 0);
        if (completed || advanced) {
          const nextCursor = cursor ?? currentStepIndex;
          if (currentStep?.simulation_engine_id === "programming_state_v1" && action === "step_forward") {
            const finalView = await api.lessonRuntime.getSimulationView(sessionId, sessionStudentId, `${slug}_step_${currentStepIndex}`).catch(() => null);
            if (finalView?.view.status === "halted") {
              setSimulationView({ ...finalView.view, allowed_actions: [] });
              setReviewedTrace({ cursor: nextCursor, completed });
              return result;
            }
          }
          await openSavedStep(nextCursor, completed);
        } else {
          setPhase("feedback");
          if (currentStep?.simulation_engine_id) {
            const view = await api.lessonRuntime.getSimulationView(
              sessionId, sessionStudentId, `${slug}_step_${currentStepIndex}`
            ).catch(() => null);
            if (view?.view) setSimulationView(view.view);
          }
        }
        return result;
      } catch (err: any) {
        setStepError(err?.message || "Action failed");
      } finally {
        busyRef.current = false;
        setSaving(false);
      }
    },
    [sessionId, sessionStudentId, currentStep, currentStepIndex, slug, lesson, reviewedTrace, openSavedStep]
  );

  // Get the widget component for the current step
  const WidgetComponent = currentStep?.widget_id
    ? WIDGET_REGISTRY[currentStep.widget_id]?.component
    : null;

  const WidgetComponentWithFallback = WidgetComponent ? (
    <Suspense fallback={<div className="h-64 flex items-center justify-center bg-slate-50 rounded-lg text-text-muted">
      Loading widget…
    </div>}>
      <WidgetComponent
        key={currentStep.id}
        {...(currentStep.simulation_parameters || {})}
        scored={currentStep.scored}
        starterCode={currentStep.simulation_parameters?.starter_code ?? currentStep.starter_code}
        onGrade={currentStep.widget_id === "code_sandbox" ? async (code: string) => {
          const result = await handleWidgetAction("run_tests", { code });
          if (!result) throw new Error("Grading unavailable");
          return result;
        } : undefined}
        parameters={currentStep.simulation_parameters}
        simulationView={simulationView}
        sessionId={sessionId}
        sessionStudentId={sessionStudentId}
        skillId={lesson.canonical_skill}
        currentValue={simulationView?.current_value}
        memory={simulationView?.memory}
        pointers={simulationView?.pointers}
        output={simulationView?.output}
        variables={simulationView?.variables}
        current_line={simulationView?.current_line}
        callFrames={simulationView?.call_frames as any}
        runtimeEvent={simulationView?.event as any}
        onAction={handleWidgetAction}
        onComplete={reviewedTrace ? () => void openSavedStep(reviewedTrace.cursor, reviewedTrace.completed) : undefined}
      />
    </Suspense>
  ) : null;

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center min-h-screen">
        <div className="w-10 h-10 rounded-full border-4 border-primary border-t-transparent rounded-full animate-spin mb-4" />
        <p className="text-sm text-text-muted">Loading lesson…</p>
      </div>
    );
  }

  if (!lesson) {
    return (
      <div className="flex flex-col items-center justify-center min-h-screen text-center">
        <h2 className="text-text-primary font-bold">Lesson not found</h2>
        <Button variant="outline" onClick={() => navigate("/today")}>
          Back to Today
        </Button>
      </div>
    );
  }

  const isLastStep = currentStepIndex >= lesson.steps.length - 1;
  const assessmentVersion = currentStep?.simulation_parameters?.assessment_version;
  const assessmentUnavailable = Boolean(currentStep?.scored && currentStep.assessment_ref &&
    (typeof assessmentVersion !== "string" || !assessmentVersion.trim()));
  const isFormativeWidget = currentStep?.scored === false && ["code_sandbox", "decision_card"].includes(currentStep.widget_id || "");
  const isTeachingStep = Boolean(currentStep && [
    "explain",
    "discover",
    "intuition",
    "teach",
    "demonstrate",
  ].includes(currentStep.step_type));

  return (
    <div className="min-h-screen bg-canvas">
      <header className="px-6 py-4 border-b border-border bg-canvas/95 backdrop-blur sticky top-0 z-20">
        <div className="flex items-center justify-between">
          <Button
            variant="ghost"
            size="sm"
            onClick={() => navigate("/today")}
          >
            <ArrowLeft size={16} className="mr-2" /> Back to Today
          </Button>
          <div className="flex items-center gap-4">
            <span className="text-xs font-mono text-text-muted">{lesson.canonical_skill}</span>
            <span className="text-xs font-bold text-text-muted">{currentStepIndex + 1} / {lesson.steps.length}</span>
          </div>
        </div>
      </header>

      <div className="px-6 py-8">
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          className="max-w-3xl mx-auto"
        >
          {/* Lesson header */}
          <Card className="mb-6">
            <div className="p-6">
              <div className="flex items-start gap-3 mb-4">
                <span className="text-2xl">{lesson.icon}</span>
                <div className="flex-1">
                  <h2 className="font-bold text-text-primary text-xl">{lesson.title}</h2>
                  <p className="text-xs text-text-muted">{lesson.concept}</p>
                </div>
              </div>
              <p className="text-sm text-text-secondary mb-4">{lesson.mental_model}</p>
              <div className="flex items-center gap-4 text-xs text-text-muted">
                <span>⏱️ {lesson.estimated_minutes} min</span>
                <span>💎 {lesson.diamonds} XP</span>
                <span>🎯 {lesson.canonical_skill}</span>
              </div>
            </div>
          </Card>

          {/* Current step content */}
          {currentStep && phase !== "completed" && (
            <div className="mb-8">
              <div className="flex items-center justify-between mb-4">
                <h3 className="font-bold text-text-primary text-base">{currentStep.title}</h3>
                <span className="text-xs font-bold text-text-muted uppercase tracking-wider">
                  {currentStep.instructional_intent || currentStep.step_type}
                </span>
              </div>

              {currentStep.content && (
                <div className="mb-4 p-4 rounded-lg bg-white border border-border text-sm text-text-secondary leading-relaxed">
                  {currentStep.content}
                </div>
              )}

              {/* Widget renderer */}
              {assessmentUnavailable ? (
                <div role="status" className="rounded-lg border border-amber-200 bg-amber-50 p-4 text-sm text-amber-950">
                  This check is awaiting a reviewed assessment. Your lesson progress is saved, but no score or mastery can be recorded here yet.
                  <Link to="/today" className="ml-2 font-semibold underline">Return to Today</Link>
                </div>
              ) : WidgetComponentWithFallback}

              {/* Fallback: decision card for steps with options but no widget */}
              {!assessmentUnavailable && !WidgetComponentWithFallback && currentStep.options && currentStep.correct_index !== undefined && (
                <DecisionCard
                  skillId={lesson.canonical_skill}
                  sessionId={sessionId}
                  sessionStudentId={sessionStudentId}
                  question={currentStep.prompt || currentStep.title}
                  options={currentStep.options.map((o) => ({ id: o.id, text: o.text }))}
                  correctIndex={currentStep.correct_index}
                  explanation={currentStep.explanation || ""}
                  misconceptionFeedback={currentStep.misconception_feedback}
                  onAction={(action: string, payload: Record<string, unknown>) => {
                    handleWidgetAction(action, payload);
                  }}
                />
              )}

              {/* Answer result / feedback */}
              {answerResult && phase === "feedback" && (
                <div className="mb-4 p-4 rounded-lg">
                  <div
                    className={`p-3 rounded-lg ${answerResult.correct ? "bg-emerald-500/10 border border-emerald-500/20" : "bg-rose-500/10 border border-rose-400/20"}`}
                  >
                    <span className={`text-xs font-bold ${answerResult.correct ? "text-emerald-600" : "text-rose-600"} flex items-center gap-1`}>
                      {answerResult.correct ? <CheckCircle2 size={14} /> : <Play size={14} />}
                      {answerResult.feedback}
                    </span>
                  </div>
                </div>
              )}

              {stepError && (
                <div role="alert" className="mb-4 p-3 rounded-lg bg-rose-500/10 border border-rose-400/20">
                  <span className="text-xs text-rose-600">{stepError}</span>
                </div>
              )}

              {(isTeachingStep || isFormativeWidget) && (
                <div className="flex items-center justify-between gap-4 rounded-lg border border-border bg-surface-elevated px-4 py-3">
                  <p className="text-xs leading-5 text-text-muted">
                    {isFormativeWidget ? "Finish exploring, then continue when ready." : "Read the explanation, then continue to the next notebook step."}
                  </p>
                  <Button
                    variant="primary"
                    size="sm"
                    onClick={() => void handleWidgetAction("continue")}
                    disabled={saving || !sessionId || !sessionStudentId}
                    aria-label={isLastStep ? "Finish lesson" : "Continue to next lesson step"}
                  >
                    {isLastStep ? "Finish lesson" : "Continue"}
                  </Button>
                </div>
              )}
            </div>
          )}

          {/* Completion */}
          {phase === "completed" && (
            <>
            <Card className="text-center py-12">
              <div className="text-4xl mb-4">🎉</div>
              <h3 className="font-bold text-text-primary text-lg mb-2">Lesson Complete!</h3>
              <p className="text-xs text-text-secondary mb-6">
                This guided lesson is complete. Independent evidence is still needed to demonstrate mastery of {lesson.canonical_skill}.
              </p>
              <Button variant="primary" onClick={() => navigate("/today")}>
                Back to Today
              </Button>
            </Card>
            <LessonLearningHandoff lessonSlug={lesson.slug} entry="teaching" />
            </>
          )}
        </motion.div>
      </div>
    </div>
  );
}
