import { useState, useEffect, useCallback, Suspense } from "react";
import { useParams, useNavigate, Link } from "react-router-dom";
import { motion, AnimatePresence } from "framer-motion";
import {
  ArrowLeft, CheckCircle2, Play, Lightbulb, BookOpen, Terminal,
  Database, RefreshCw, RefreshCw as Refresh
} from "lucide-react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";
import api from "@/services/api";
import { WIDGET_REGISTRY, getWidget } from "@/components/widgets/widgetRegistry";
import { loadLessonPackage } from "@/services/lessonPackage";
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
  options?: Array<{ id: string; text: string }>;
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

const WIDGET_MAP: Record<string, React.ComponentType<any>> = {
  memory_pointer: MemoryPointer,
  execution_stepper: ExecutionStepper,
  mathematical: MathSlider,
  constraint_puzzle: ConstraintArranger,
  table_manipulation: TableManipulator,
  numerical_entry: NumericalEntry,
  decision_card: DecisionCard,
  code_sandbox: CodeSandbox,
  parsons_puzzle: ParsonsPuzzle,
  cloze_tokens: ClozeTokens,
};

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

  useEffect(() => {
    let cancelled = false;
    const init = async () => {
      setLoading(true);
      try {
        // 1. Try loading a versioned lesson package (data-driven path).
        //    Any schema-conformant package renders through the shared widget
        //    registry without lesson-specific TypeScript.
        const pkg = await loadLessonPackage(slug);
        if (pkg && !cancelled) {
          setLesson(pkg);
          if (pkg.canonical_skill) {
            try {
              const started = await api.lessonRuntime.startSession(pkg.canonical_skill);
              setSessionId(started.session_id);
              setSessionStudentId(started.student_id);
            } catch {
              // fail-open
            }
          }
          setLoading(false);
          return;
        }

        // 2. Fall back to the legacy vertical-slice lesson content.
        let lessonData: any = null;
        try {
          const resp = await fetch(`/api/v1/lesson/${slug}`);
          if (resp.ok) {
            lessonData = await resp.json();
          }
        } catch {
          // fall through
        }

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
            options: (s.options || []).map(({ id, text }) => ({ id, text })),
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

        // Start a runtime session for this lesson.
        // Scored activities MUST fail closed when an authorized server session
        // cannot be established; unscored teaching activities may run locally.
        const hasScored = lessonContent.steps.some((s) => s.step_type === "assessment");
        if (lessonContent.canonical_skill) {
          try {
            const started = await api.lessonRuntime.startSession(lessonContent.canonical_skill);
            setSessionId(started.session_id);
            setSessionStudentId(started.student_id);
          } catch {
            if (hasScored) {
              setStepError("Unable to start a secure session for this assessed lesson. Try again.");
            }
            // fail-open only for explicitly unscored teaching activities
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

  // Handle widget action submission
  const handleWidgetAction = useCallback(
    async (action: string, payload: Record<string, unknown> = {}) => {
      if (!sessionId || !sessionStudentId) return;

      setStepError("");
      try {
        const result = await api.lessonRuntime.submitInteraction(
          sessionId,
          sessionStudentId,
          action,
          { ...payload, submission_id: `lab_${Date.now()}` }
        );

        setAnswerResult({
          correct: result.correct,
          score: result.score,
          max_score: result.max_score,
          feedback: result.feedback,
          next_state: result.next_state,
          misconception_id: result.misconception_id,
        });

        // Refresh simulation view
        if (currentStep && currentStep.simulation_engine_id) {
          try {
            const view = await api.lessonRuntime.getSimulationView(
              sessionId,
              sessionStudentId,
              currentStep.id
            );
            setSimulationView(view.view);
          } catch {
            // fail-open
          }
        }

        // Handle progression
        if (result.next_state === "transitioning") {
          setPhase("feedback");
          setTimeout(() => {
            setCurrentStepIndex((i) => i + 1);
            setPhase("learn");
            setAnswerResult(null);
            setSimulationView(null);
          }, 2000);
        } else if (result.next_state === "completed") {
          setPhase("completed");
        }
      } catch (err: any) {
        setStepError(err?.message || "Action failed");
      }
    },
    [sessionId, sessionStudentId, currentStep?.id]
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
        skillId={lesson.canonical_skill}
        sessionId={sessionId}
        sessionStudentId={sessionStudentId}
        currentValue={simulationView?.current_value}
        memory={simulationView?.memory}
        pointers={simulationView?.pointers}
        output={simulationView?.output}
        variables={simulationView?.variables}
        current_line={simulationView?.current_line}
        onAction={handleWidgetAction}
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

  const skillPrefix = String(lesson.canonical_skill || "").split(".")[0];
  const subjectColor = ({
    coding: "text-subject-coding",
    aptitude: "text-subject-aptitude",
    reasoning: "text-subject-reasoning",
    verbal: "text-subject-verbal",
    interview: "text-subject-interview",
    dsa: "text-subject-coding",
    os: "text-subject-coding",
    networking: "text-subject-coding",
    sql: "text-subject-coding",
    git: "text-subject-coding",
    computational: "text-subject-reasoning",
    pseudocode: "text-subject-reasoning",
  } as Record<string, string>)[skillPrefix] || "text-brand-primary";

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
            <span className={`text-xs font-mono ${subjectColor}`}>{lesson.canonical_skill}</span>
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
          <Card interactive={false} className="mb-6">
            <div className="p-6">
              <div className="flex items-start gap-3 mb-4">
                <div className="flex-1">
                  <h2 className="font-bold text-text-primary text-xl">{lesson.title}</h2>
                  <p className="text-xs text-text-muted">{lesson.concept}</p>
                </div>
              </div>
              <p className="text-sm text-text-secondary mb-4">{lesson.mental_model}</p>
              <div className="flex items-center gap-4 text-xs text-text-muted">
                <span>{lesson.estimated_minutes} min</span>
                <span>·</span>
                <span>{lesson.canonical_skill}</span>
              </div>
            </div>
          </Card>

          {/* Current step content */}
          {currentStep && (
            <div className="mb-8">
              <div className="flex items-center justify-between mb-4">
                <h3 className="font-bold text-text-primary text-base">{currentStep.title}</h3>
                <span
                  className={`text-xs font-bold uppercase tracking-wired px-2 py-0.5 rounded border border-white/5 ${
                    currentStep.instructional_intent === "discover"
                      ? "bg-subject-coding/10 text-subject-coding"
                      : currentStep.instructional_intent === "predict"
                        ? "bg-subject-reasoning/10 text-subject-reasoning"
                        : currentStep.instructional_intent === "construct"
                          ? "bg-subject-verbal/10 text-subject-verbal"
                          : "bg-white/5 text-text-muted"
                  }`}
                >
                  {currentStep.instructional_intent || currentStep.step_type}
                </span>
              </div>

              {currentStep.content && (
                <div className="mb-4 p-4 rounded-lg bg-white/5 border border-white/10 text-sm text-text-secondary leading-relaxed">
                  {currentStep.content}
                </div>
              )}

              {/* Widget renderer */}
              {currentStep.step_type === "assessment" && !sessionId ? (
                <div className="mb-4 p-4 rounded-lg bg-white/5 border border-white/10 text-sm text-text-secondary">
                  This activity is scored and requires an authorized server session.
                  {stepError && <span className="block mt-1 text-xs text-semantic-error-text">{stepError}</span>}
                </div>
              ) : WidgetComponentWithFallback ? (
                <WidgetComponentWithFallback
                  skillId={lesson.canonical_skill}
                  currentValue={simulationView?.current_value}
                  memory={simulationView?.memory}
                  pointers={simulationView?.pointers}
                  output={simulationView?.output}
                  variables={simulationView?.variables}
                  current_line={simulationView?.current_line}
                />
              ) : null}

              {/* Fallback: decision card for steps with options but no widget.
                   Correctness is resolved server-authoritatively; no answer key
                   is sent to the client. */}
              {!WidgetComponentWithFallback && currentStep.options && (
                <DecisionCard
                  skillId={lesson.canonical_skill}
                  sessionId={sessionId}
                  sessionStudentId={sessionStudentId}
                  question={currentStep.prompt || currentStep.title}
                  options={currentStep.options.map((o) => ({ id: o.id, text: o.text }))}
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
                    className={`p-3 rounded-lg ${
                      answerResult.correct
                        ? "bg-semantic-success-soft border border-semantic-success-soft"
                        : "bg-semantic-error-soft border border-semantic-error-soft"
                    }`}
                  >
                    <span className={`text-xs font-bold flex items-center gap-1 ${
                      answerResult.correct ? "text-semantic-success-text" : "text-semantic-error-text"
                    }`}>
                      {answerResult.correct ? <CheckCircle2 size={14} /> : <Play size={14} />}
                      {answerResult.feedback}
                    </span>
                  </div>
                </div>
              )}

              {stepError && (
                <div className="mb-4 p-3 rounded-lg bg-semantic-error-soft border border-semantic-error-soft">
                  <span className="text-xs text-semantic-error-text">{stepError}</span>
                </div>
              )}
            </div>
          )}

          {/* Completion */}
          {phase === "completed" && (
            <Card interactive={false} className="text-center py-12 border border-white/10 bg-white/5">
              <h3 className="font-bold text-text-primary text-lg mb-2">Lesson Complete</h3>
              <p className="text-xs text-text-secondary mb-6">
                You've mastered {lesson.canonical_skill}. Your progress has been recorded.
              </p>
              <Button variant="primary" onClick={() => navigate("/today")}>
                Back to Today
              </Button>
            </Card>
          )}
        </motion.div>
      </div>
    </div>
  );
}
