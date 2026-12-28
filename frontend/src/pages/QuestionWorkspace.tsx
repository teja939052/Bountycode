import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";
import { motion } from "framer-motion";
import {
  AlertCircle,
  ArrowLeft,
  ArrowRight,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  CircleHelp,
  Clock3,
  Eye,
  LockKeyhole,
  Pause,
  Play,
  RotateCcw,
  ShieldCheck,
  Sparkles,
  TimerReset,
  XCircle,
} from "lucide-react";
import { Button } from "../design-system/Button";
import { Card, SectionHeader } from "../design-system/Card";
import LeetCodeEditorPanel from "../components/leetcode/LeetCodeEditorPanel";
import QuestionExperienceStage from "../components/question-intelligence/QuestionExperienceStage";
import { usePageMeta } from "../hooks/usePageMeta";
import useReducedMotion from "../hooks/useReducedMotion";
import {
  questionIntelligenceApi,
  type QuestionIntelligenceResult,
  type QuestionWorkspaceQuestion,
  type QuestionWorkspaceSubmission,
} from "../services/api/questionIntelligence";
import type {
  QuestionVisualizationRequest,
  QuestionVisualizationResponse,
} from "../services/api/questionVisualization";

type RecordValue = Record<string, unknown>;

const asRecord = (value: unknown): RecordValue =>
  value && typeof value === "object" && !Array.isArray(value)
    ? (value as RecordValue)
    : {};

const asArray = (value: unknown): unknown[] => (Array.isArray(value) ? value : []);

const text = (value: unknown, fallback = "") =>
  typeof value === "string" && value.trim() ? value.trim() : fallback;

const numberValue = (value: unknown, fallback = 0) =>
  typeof value === "number" && Number.isFinite(value) ? value : fallback;

const humanize = (value: string) =>
  value
    .replace(/^[a-z]+\./i, "")
    .replace(/[_.-]+/g, " ")
    .replace(/\b\w/g, (character) => character.toUpperCase());

const badgeClass = (value: string) => {
  const normalized = value.toLowerCase();
  if (normalized.includes("hard") || normalized.includes("expert")) {
    return "border-subject-boss/20 bg-subject-boss/10 text-subject-boss";
  }
  if (normalized.includes("medium")) {
    return "border-subject-aptitude/20 bg-subject-aptitude/10 text-subject-aptitude";
  }
  return "border-subject-verbal/20 bg-subject-verbal/10 text-subject-verbal";
};

function getQuestionId(params: Record<string, string | undefined>, searchParams: URLSearchParams) {
  return (
    text(params.questionId) ||
    text(params.id) ||
    text(searchParams.get("question_id"))
  );
}

function renderValue(value: unknown): string {
  if (typeof value === "string") return value;
  if (typeof value === "number" || typeof value === "boolean") return String(value);
  try {
    return JSON.stringify(value);
  } catch {
    return "Unavailable";
  }
}

function conceptualVisualization(binding: RecordValue): QuestionVisualizationResponse | null {
  if (binding.visualization_kind !== "conceptual_model" && binding.status !== "conceptual") return null;
  const steps = asArray(binding.steps).map(asRecord).filter((step) => Object.keys(step).length > 0);
  if (steps.length === 0) return null;
  const provenance = asRecord(binding.provenance);
  const playback = asRecord(binding.playback);
  return {
    version: "question-visualization-conceptual-v1",
    kind: "question_visualization",
    status: "ok",
    canonical_topic: text(binding.canonical_topic, text(binding.experience_id, "question.concept")),
    engine: text(binding.engine, "learning_studio_conceptual"),
    algorithm: text(binding.title, "Concept model"),
    provenance: {
      engine: text(provenance.engine, text(binding.engine, "learning_studio_conceptual")),
      engine_version: text(provenance.engine_version, "concept-model-v1"),
      source: text(provenance.source, "app.services.question_visual_experience"),
      trace_kind: text(provenance.trace_kind, "conceptual_model") as QuestionVisualizationResponse["provenance"]["trace_kind"],
      execution_verified: provenance.execution_verified === true,
      runtime_state_inferred: provenance.runtime_state_inferred === true,
    },
    inputs: asRecord(binding.context),
    manipulation: { applied: false, parameters: {} },
    initial: {},
    steps,
    playback: {
      mode: playback.mode === "autoplay" ? "autoplay" : "manual",
      loop: playback.loop === true,
      start_step: numberValue(playback.start_step, 0),
      speed: numberValue(playback.speed, 1),
      speed_bounds: { min: 0.5, max: 2 },
      step_count: steps.length,
      controls: asArray(playback.controls).map((control) => String(control)),
    },
  };
}

function QuestionMeta({ question }: { question: QuestionWorkspaceQuestion }) {
  const companyValues = Array.isArray(question.company)
    ? question.company
    : question.company
      ? [question.company]
      : [];
  const values = [
    text(question.type),
    text(question.difficulty),
    text(question.topic),
    text(question.pattern),
    ...companyValues.map((value) => text(value)),
  ].filter(Boolean);

  return (
    <div className="flex flex-wrap gap-2">
      {values.length > 0 ? (
        values.map((value, index) => (
          <span
            key={`${value}-${index}`}
            className={`rounded-full border px-2.5 py-1 text-[10px] font-semibold uppercase tracking-[0.14em] ${
              index === 1 ? badgeClass(value) : "border-border bg-surface-hover text-text-muted"
            }`}
          >
            {value}
          </span>
        ))
      ) : (
        <span className="rounded-full border border-border bg-surface-hover px-2.5 py-1 text-[10px] font-semibold uppercase tracking-[0.14em] text-text-muted">
          Metadata unavailable
        </span>
      )}
    </div>
  );
}

function EmptyEvidence({ message, action }: { message: string; action?: React.ReactNode }) {
  return (
    <div className="rounded-2xl border border-border bg-surface-hover p-5" role="status">
      <div className="flex items-start gap-3">
        <LockKeyhole size={18} className="mt-0.5 shrink-0 text-text-muted" />
        <div>
          <p className="font-semibold text-text">Evidence is server-owned</p>
          <p className="mt-1 text-sm leading-6 text-text-muted">{message}</p>
          {action}
        </div>
      </div>
    </div>
  );
}

export default function QuestionWorkspace() {
  const reduced = useReducedMotion();
  const { id, questionId: routeQuestionId } = useParams<{ id?: string; questionId?: string }>();
  const [searchParams] = useSearchParams();
  const questionId = useMemo(
    () => getQuestionId({ id, questionId: routeQuestionId }, searchParams),
    [id, routeQuestionId, searchParams],
  );
  const initialAttemptId = text(searchParams.get("attempt_id"));
  const startedAt = useRef(Date.now());

  const [question, setQuestion] = useState<QuestionWorkspaceQuestion | null>(null);
  const [questionLoading, setQuestionLoading] = useState(true);
  const [questionError, setQuestionError] = useState("");
  const [answer, setAnswer] = useState("");
  const [submission, setSubmission] = useState<QuestionWorkspaceSubmission | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [submissionError, setSubmissionError] = useState("");
  const [hints, setHints] = useState<string[]>([]);
  const [hintLoading, setHintLoading] = useState(false);
  const [hintError, setHintError] = useState("");
  const [attemptId, setAttemptId] = useState(initialAttemptId);
  const [analysis, setAnalysis] = useState<QuestionIntelligenceResult | null>(null);
  const [analysisLoading, setAnalysisLoading] = useState(Boolean(initialAttemptId));
  const [analysisError, setAnalysisError] = useState("");
  const [visualization, setVisualization] = useState<QuestionVisualizationResponse | null>(null);
  const [visualizationLoading, setVisualizationLoading] = useState(false);
  const [visualizationError, setVisualizationError] = useState("");
  const [visualStep, setVisualStep] = useState(0);
  const [isPlaying, setIsPlaying] = useState(false);
  const [playbackSpeed, setPlaybackSpeed] = useState(1);

  usePageMeta(
    text(question?.title, question?.question_title || "Question Workspace"),
    "Solve a server-backed placement question with deterministic visual guidance and evidence-based repair.",
  );

  useEffect(() => {
    let active = true;
    setQuestionLoading(true);
    setQuestionError("");
      setQuestion(null);
    setSubmission(null);
    setAnswer("");
    setHints([]);
    setAttemptId(initialAttemptId);
    startedAt.current = Date.now();

    if (!questionId) {
      setQuestionLoading(false);
      setQuestionError("A question identifier is required to open this workspace.");
      return () => {
        active = false;
      };
    }

    void questionIntelligenceApi
      .getWorkspace(questionId)
      .then(async (result) => {
        if (!active) return;
        setQuestion(result.question);
        const binding = asRecord(result.visualization);
        const request = asRecord(binding.request);
        const conceptual = conceptualVisualization(binding);
        if (conceptual) {
          setVisualization(conceptual);
          setVisualStep(0);
          setPlaybackSpeed(conceptual.playback.speed || 1);
        } else if (binding.available === true && Object.keys(asRecord(request.input_data)).length > 0) {
          setVisualizationLoading(true);
          try {
            const trace = await questionIntelligenceApi.generateVisualization(
              request as QuestionVisualizationRequest,
            );
            if (active && trace.steps.length > 0) {
              setVisualization(trace);
              setVisualStep(0);
              setPlaybackSpeed(trace.playback.speed || 1);
            }
          } catch (error) {
            if (active) setVisualizationError(error instanceof Error ? error.message : "Visual trace unavailable.");
          } finally {
            if (active) setVisualizationLoading(false);
          }
        } else if (active) {
          setVisualizationError(text(binding.reason, "No question-bound deterministic trace is available yet."));
        }
      })
      .catch((error) => {
        if (active) setQuestionError(error instanceof Error ? error.message : "Question unavailable.");
      })
      .finally(() => {
        if (active) setQuestionLoading(false);
      });

    return () => {
      active = false;
    };
  }, [initialAttemptId, questionId]);

  const loadAnalysis = useCallback(async (serverAttemptId: string) => {
    if (!serverAttemptId) return;
    setAnalysisLoading(true);
    setAnalysisError("");
    setVisualization(null);
    setVisualizationError("");
    setVisualStep(0);
    setIsPlaying(false);

    try {
      const result = await questionIntelligenceApi.analyzeIncorrectAttempt(serverAttemptId);
      setAnalysis(result);

      const binding = asRecord(result.visualization);
      const boundQuestionId = text(binding.question_id);
      const request = asRecord(binding.request);
      const inputData = asRecord(request.input_data);
      const conceptual = conceptualVisualization(binding);
      const available = binding.status === "available" || binding.available === true;

      if (!available && !conceptual) {
        setVisualizationError(text(binding.reason, "No deterministic visual trace is available for this evidence."));
      } else if (boundQuestionId && boundQuestionId !== questionId) {
        setVisualizationError("The server returned a trace for a different question; it was not shown.");
      } else if (conceptual) {
        setVisualization(conceptual);
        setVisualStep(Math.min(conceptual.playback.start_step, conceptual.steps.length - 1));
        setPlaybackSpeed(conceptual.playback.speed || 1);
      } else if (Object.keys(inputData).length === 0) {
        setVisualizationError("The server did not provide bound input data for this trace.");
      } else {
        setVisualizationLoading(true);
        try {
          const trace = await questionIntelligenceApi.generateVisualization(
            request as QuestionVisualizationRequest,
          );
          if (trace.steps.length > 0) {
            setVisualization(trace);
            setVisualStep(Math.min(trace.playback.start_step, trace.steps.length - 1));
            setPlaybackSpeed(trace.playback.speed || 1);
          } else {
            setVisualizationError("The server returned no trace steps; nothing was invented for display.");
          }
        } catch (error) {
          setVisualizationError(error instanceof Error ? error.message : "Visual trace unavailable.");
        } finally {
          setVisualizationLoading(false);
        }
      }
    } catch (error) {
      setAnalysisError(error instanceof Error ? error.message : "Unable to load server diagnosis.");
    } finally {
      setAnalysisLoading(false);
    }
  }, [questionId]);

  useEffect(() => {
    setAnalysis(null);
    setAnalysisError("");
    setVisualization(null);
    setVisualizationError("");
    if (initialAttemptId) void loadAnalysis(initialAttemptId);
  }, [initialAttemptId, loadAnalysis, questionId]);

  useEffect(() => {
    if (!visualization || !isPlaying || visualization.steps.length < 2) return undefined;
    const delay = Math.max(250, 1100 / Math.max(playbackSpeed, 0.25));
    const timer = window.setInterval(() => {
      setVisualStep((current) => {
        if (current >= visualization.steps.length - 1) {
          setIsPlaying(false);
          return current;
        }
        return current + 1;
      });
    }, delay);
    return () => window.clearInterval(timer);
  }, [isPlaying, playbackSpeed, visualization]);

  const requestHint = async () => {
    if (!questionId || hintLoading || hints.length >= 3) return;
    setHintLoading(true);
    setHintError("");
    try {
      const result = await questionIntelligenceApi.getHint(questionId, hints.length + 1);
      const nextHint = text(result.hint);
      if (nextHint) setHints((current) => [...current, nextHint]);
      else setHintError("The server did not return a hint for this question.");
    } catch (error) {
      setHintError(error instanceof Error ? error.message : "Hint unavailable.");
    } finally {
      setHintLoading(false);
    }
  };

  const submit = async () => {
    if (!questionId || !answer.trim() || submitting) return;
    setSubmitting(true);
    setSubmissionError("");
    try {
      const result = await questionIntelligenceApi.submitAnswer(
        questionId,
        answer.trim(),
        Math.floor((Date.now() - startedAt.current) / 1000),
      );
      setSubmission(result);
      const returnedAttemptId = text(result.attempt_id);
      if (returnedAttemptId) {
        setAttemptId(returnedAttemptId);
        await loadAnalysis(returnedAttemptId);
      } else if (result.passed === false) {
        setAnalysis(null);
        setAnalysisError("The server marked this response incorrect but did not return an attempt ID. Diagnosis remains unavailable.");
      }
    } catch (error) {
      setSubmissionError(error instanceof Error ? error.message : "Submission failed.");
    } finally {
      setSubmitting(false);
    }
  };

  const currentStep = visualization?.steps[visualStep] || null;
  const diagnosis = asRecord(analysis?.diagnosis);
  const repair = asRecord(analysis?.repair);
  const repairPlan = asRecord(repair.plan);
  const repairSteps = asArray(repairPlan.steps).map(asRecord);
  const retest = asRecord(analysis?.retest);
  const missionId = text(repair.mission_id);
  const subject = text(diagnosis.subject, "coding");
  const retestReady = retest.status === "ready" && Boolean(missionId);
  const retestHref = retestReady
    ? `/repair/${encodeURIComponent(subject)}?mission=${encodeURIComponent(missionId)}`
    : null;

  if (questionLoading) {
    return (
      <div className="min-h-screen bg-canvas px-4 py-12" role="status">
        <div className="mx-auto max-w-6xl animate-pulse space-y-5">
          <div className="h-5 w-32 rounded bg-surface-hover" />
          <div className="h-12 w-3/4 rounded bg-surface-hover" />
          <div className="grid gap-5 lg:grid-cols-[1.1fr_0.9fr]"><div className="h-96 rounded-2xl bg-surface-hover" /><div className="h-96 rounded-2xl bg-surface-hover" /></div>
        </div>
      </div>
    );
  }

  if (!question) {
    return (
      <div className="min-h-screen bg-canvas px-4 py-12">
        <div className="mx-auto max-w-xl">
          <Card className="text-center" role="alert">
            <AlertCircle size={28} className="mx-auto text-subject-boss" />
            <h1 className="mt-4 text-xl font-bold text-text">Question workspace unavailable</h1>
            <p className="mt-2 text-sm leading-6 text-text-muted">{questionError || "The server did not return a question."}</p>
            <Link to="/question-bank" className="mt-5 inline-flex items-center gap-2 text-sm font-semibold text-primary hover:underline"><ArrowLeft size={15} /> Back to Question Bank</Link>
          </Card>
        </div>
      </div>
    );
  }

  const title = text(question.title, text(question.question_title, "Untitled question"));
  const isCodingQuestion = text(question.type).toLowerCase() === "coding";
  const statement = text(question.question || question.description);
  const examples = asArray(question.examples).map(asRecord);
  const constraints = asArray(question.constraints).map((value) => text(value)).filter(Boolean);
  const stepCount = visualization?.steps.length || 0;
  const traceBinding = asRecord(analysis?.visualization);
  const traceQuestionId = text(traceBinding.question_id, questionId);
  const traceVersion = text(traceBinding.content_version, "version unavailable");

  return (
    <motion.main
      initial={reduced ? {} : { opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      className="min-h-screen bg-canvas px-4 py-6 md:px-8"
    >
      <div className="mx-auto max-w-7xl">
        <div className="mb-6 flex flex-wrap items-center justify-between gap-4">
          <Link to="/question-bank" className="inline-flex items-center gap-2 text-sm font-semibold text-text-muted transition-colors hover:text-primary"><ArrowLeft size={16} /> Question Bank</Link>
          <div className="flex items-center gap-2 text-xs text-text-muted"><ShieldCheck size={15} className="text-subject-verbal" /> Server-graded workspace</div>
        </div>

        <div className="mb-7 flex flex-col justify-between gap-4 md:flex-row md:items-end">
          <div className="min-w-0">
            <div className="mb-3 flex flex-wrap items-center gap-2"><span className="rounded-full bg-primary/10 px-2.5 py-1 text-[10px] font-bold uppercase tracking-[0.16em] text-primary">Question workspace</span>{question.content_version && <span className="text-xs text-text-muted">{question.content_version}</span>}</div>
            <h1 className="max-w-4xl font-display text-2xl font-extrabold leading-tight text-text sm:text-3xl">{title}</h1>
            <div className="mt-3"><QuestionMeta question={question} /></div>
          </div>
          <div className="flex shrink-0 items-center gap-2 rounded-2xl border border-border bg-surface px-4 py-3 text-xs text-text-muted shadow-card"><Clock3 size={15} className="text-primary" /> {question.estimated_minutes ? `${question.estimated_minutes} min suggested` : "Solve at your pace"}</div>
        </div>

        {(submissionError || analysisError) && <div className="mb-5 rounded-2xl border border-subject-boss/20 bg-subject-boss/10 p-4 text-sm text-subject-boss" role="alert"><div className="flex items-start gap-2"><AlertCircle size={17} className="mt-0.5 shrink-0" /><span>{submissionError || analysisError}</span></div></div>}

        <div className="grid items-start gap-5 lg:grid-cols-[1.05fr_0.95fr]">
          <div className="space-y-5">
            <Card>
              <SectionHeader eyebrow="Solve" title="Read the problem" description="Use the released statement and examples. The answer key stays server-side until grading is complete." />
              <div className="space-y-5">
                {statement ? <p className="whitespace-pre-wrap text-[15px] leading-7 text-text">{statement}</p> : <EmptyEvidence message="The released statement is unavailable, so this question is not shown as solvable." />}
                {constraints.length > 0 && <div><h2 className="mb-2 text-xs font-bold uppercase tracking-[0.16em] text-text-muted">Constraints</h2><ul className="space-y-2">{constraints.map((constraint, index) => <li key={`${constraint}-${index}`} className="flex gap-2 text-sm leading-6 text-text-muted"><span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-primary" />{constraint}</li>)}</ul></div>}
                {examples.length > 0 && <div><h2 className="mb-2 text-xs font-bold uppercase tracking-[0.16em] text-text-muted">Examples</h2><div className="space-y-3">{examples.map((example, index) => <div key={index} className="rounded-2xl border border-border bg-surface-hover p-4"><div className="grid gap-3 sm:grid-cols-2"><div><div className="text-[10px] font-mono uppercase tracking-[0.14em] text-text-muted">Input</div><pre className="mt-1 whitespace-pre-wrap font-mono text-sm text-text">{renderValue(example.input)}</pre></div><div><div className="text-[10px] font-mono uppercase tracking-[0.14em] text-text-muted">Expected output</div><pre className="mt-1 whitespace-pre-wrap font-mono text-sm text-text">{renderValue(example.output)}</pre></div></div>{text(example.explanation) && <p className="mt-3 border-t border-border pt-3 text-xs leading-5 text-text-muted">{text(example.explanation)}</p>}</div>)}</div></div>}
              </div>
            </Card>

            <Card>
              <div className="mb-5 flex flex-wrap items-start justify-between gap-3"><div><div className="flex items-center gap-2 text-xs font-bold uppercase tracking-[0.16em] text-primary"><Eye size={15} /> Concept-specific visual</div><h2 className="mt-1 text-xl font-bold text-text">See the reasoning, step by step</h2></div>{visualization && <span className="rounded-full border border-subject-verbal/20 bg-subject-verbal/10 px-2.5 py-1 text-[10px] font-bold uppercase tracking-[0.12em] text-subject-verbal">{visualization.provenance.trace_kind.includes("runtime") && visualization.provenance.execution_verified ? "Runtime evidence" : "Concept trace · server-provided"}</span>}</div>
              {visualizationLoading && <div className="rounded-2xl border border-border bg-surface-hover p-5 text-sm text-text-muted" role="status">Loading the question-bound visual trace…</div>}
              {!visualizationLoading && visualization && currentStep && <div className="rounded-2xl border border-border bg-surface-hover p-4"><div className="flex flex-wrap items-start justify-between gap-3"><div><div className="text-xs font-mono uppercase tracking-[0.16em] text-text-muted">{text(currentStep.action, "Trace step")}</div><p className="mt-1 text-sm text-text">Question {traceQuestionId} · {traceVersion}</p></div><span className="text-xs font-semibold tabular-nums text-text-muted">Step {visualStep + 1} / {stepCount}</span></div><div className="mt-4"><QuestionExperienceStage visualization={visualization} step={asRecord(currentStep)} stepIndex={visualStep} /></div><div className="mt-4 flex flex-wrap items-center justify-between gap-3 border-t border-border pt-3"><span className="text-xs text-text-muted">Only server-provided trace state is displayed.</span><div className="flex items-center gap-2"><label className="sr-only" htmlFor="trace-speed">Trace speed</label><select id="trace-speed" value={playbackSpeed} onChange={(event) => setPlaybackSpeed(Number(event.target.value))} className="rounded-lg border border-border bg-surface px-2 py-1.5 text-xs text-text"><option value="0.5">0.5×</option><option value="1">1×</option><option value="1.5">1.5×</option><option value="2">2×</option></select><button type="button" aria-label={isPlaying ? "Pause visual trace" : "Play visual trace"} onClick={() => setIsPlaying((current) => !current)} disabled={stepCount < 2} className="rounded-lg border border-border p-2 text-text-muted transition-colors hover:border-primary hover:text-primary disabled:opacity-40">{isPlaying ? <Pause size={15} /> : <Play size={15} />}</button><button type="button" aria-label="Previous visual step" onClick={() => { setIsPlaying(false); setVisualStep((current) => Math.max(0, current - 1)); }} disabled={visualStep === 0} className="rounded-lg border border-border p-2 text-text-muted transition-colors hover:border-primary hover:text-primary disabled:opacity-40"><ChevronLeft size={15} /></button><button type="button" aria-label="Next visual step" onClick={() => { setIsPlaying(false); setVisualStep((current) => Math.min(stepCount - 1, current + 1)); }} disabled={visualStep >= stepCount - 1} className="rounded-lg border border-border p-2 text-text-muted transition-colors hover:border-primary hover:text-primary disabled:opacity-40"><ChevronRight size={15} /></button></div></div></div>}
              {!visualizationLoading && !visualization && <EmptyEvidence message={visualizationError || "A trace will appear only when the server binds a deterministic engine to this released question and evidence."} />}
            </Card>

            <Card>
              <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-[0.16em] text-text-muted"><RotateCcw size={15} /> Diagnosis and repair</div>
              <h2 className="mt-1 text-xl font-bold text-text">Turn a wrong answer into your next step</h2>
              {analysisLoading && <p className="mt-4 text-sm text-text-muted" role="status">Loading server diagnosis, repair steps, and retest gate…</p>}
              {!analysisLoading && !analysis && <div className="mt-4"><EmptyEvidence message={attemptId ? "No diagnosis is available yet for this attempt." : "Complete a server-recorded attempt to unlock diagnosis. We do not infer a misconception from unfinished text."} /></div>}
              {!analysisLoading && analysis?.status === "insufficient_evidence" && <div className="mt-4 rounded-2xl border border-subject-aptitude/20 bg-subject-aptitude/10 p-4" role="status"><div className="flex items-center gap-2 font-semibold text-subject-aptitude"><CircleHelp size={17} /> Insufficient evidence</div><p className="mt-2 text-sm leading-6 text-text-muted">{text(analysis.reason, "The persisted attempt did not meet the evidence gate for a deterministic diagnosis.")}</p></div>}
              {!analysisLoading && analysis?.status === "not_incorrect" && <div className="mt-4 rounded-2xl border border-subject-verbal/20 bg-subject-verbal/10 p-4" role="status"><div className="flex items-center gap-2 font-semibold text-subject-verbal"><CheckCircle2 size={17} /> Server marked this attempt correct</div><p className="mt-2 text-sm leading-6 text-text-muted">No repair was created from this attempt. Mastery and revision state remain server-owned.</p></div>}
              {!analysisLoading && analysis?.status === "not_found" && <div className="mt-4"><EmptyEvidence message="This attempt is not available for your account. No diagnosis or private question evidence was loaded." /></div>}
              {!analysisLoading && analysis?.status === "repair_pending" && <div className="mt-4 space-y-4"><div className="rounded-2xl border border-border bg-surface-hover p-4"><div className="text-[10px] font-mono uppercase tracking-[0.16em] text-primary">Server-confirmed misconception</div><h3 className="mt-1 text-lg font-bold text-text">{text(asRecord(asArray(diagnosis.misconceptions)[0]).name, humanize(subject))}</h3><p className="mt-2 text-sm leading-6 text-text-muted">{text(diagnosis.reason, "Derived from persisted, trusted independent failure evidence.")}</p>{asArray(diagnosis.codes).length > 0 && <div className="mt-3 flex flex-wrap gap-2">{asArray(diagnosis.codes).map((code) => <span key={String(code)} className="rounded-full border border-border bg-surface px-2 py-1 text-[10px] font-mono text-text-muted">{String(code)}</span>)}</div>}</div><div className="rounded-2xl border border-border bg-surface-hover p-4"><div className="flex items-center gap-2 font-semibold text-text"><Sparkles size={16} className="text-primary" /> Repair path</div>{repairSteps.length > 0 ? <ol className="mt-3 space-y-3">{repairSteps.map((step, index) => <li key={`${text(step.title, String(index))}-${index}`} className="flex gap-3"><span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-primary text-xs font-bold text-primary-text">{numberValue(step.step, index + 1)}</span><div><div className="text-sm font-semibold text-text">{text(step.title, "Targeted repair step")}</div><p className="mt-1 text-sm leading-6 text-text-muted">{text(step.description, "Follow the canonical repair activity selected by the server.")}</p></div></li>)}</ol> : <p className="mt-2 text-sm text-text-muted">The server has an open repair mission, but no step details were returned.</p>}</div><div className="rounded-2xl border border-primary/20 bg-primary/5 p-4"><div className="flex items-center gap-2 font-semibold text-text"><TimerReset size={16} className="text-primary" /> Independent retest</div><p className="mt-2 text-sm leading-6 text-text-muted">Mastery stays gated until a fresh released question is completed without hints.</p><div className="mt-3 flex flex-wrap items-center gap-3">{retestHref ? <Link to={retestHref} className="inline-flex items-center gap-2 rounded-xl bg-primary px-4 py-2.5 text-sm font-semibold text-primary-text shadow-primary hover:bg-primary-dark">Start independent retest <ArrowRight size={15} /></Link> : <span className="text-sm font-semibold text-subject-boss">Retest unavailable until the server verifies a fresh question.</span>}<span className="text-xs text-text-muted">Status: {text(retest.status, "unknown")}</span></div></div></div>}
            </Card>
          </div>

          <div className="space-y-5 lg:sticky lg:top-5">
            <Card tone="coding">
              <div className="flex items-start justify-between gap-3"><div><div className="flex items-center gap-2 text-xs font-bold uppercase tracking-[0.16em] text-subject-coding"><CircleHelp size={15} /> Progressive help</div><h2 className="mt-1 text-xl font-bold text-text">One hint at a time</h2></div><span className="text-xs font-semibold text-text-muted">{hints.length} / 3 used</span></div>
              <p className="mt-2 text-sm leading-6 text-text-muted">Hints guide your reasoning without revealing the answer key. They are disabled only after the server enters independent assessment.</p>
              {hints.length > 0 && <div className="mt-4 space-y-2">{hints.map((hint, index) => <div key={`${hint}-${index}`} className="rounded-xl border border-subject-coding/20 bg-surface p-3 text-sm leading-6 text-text"><span className="mr-2 font-mono text-[10px] uppercase tracking-[0.14em] text-subject-coding">Hint {index + 1}</span>{hint}</div>)}</div>}
              {hintError && <p className="mt-3 text-sm text-subject-boss" role="alert">{hintError}</p>}
              <Button className="mt-4" variant="ocean" size="md" fullWidth loading={hintLoading} disabled={hints.length >= 3} onClick={() => void requestHint()} leftIcon={<Sparkles size={16} />}>{hints.length >= 3 ? "All available hints shown" : `Reveal hint ${hints.length + 1}`}</Button>
            </Card>

            <Card>
              <div className="flex items-start justify-between gap-3"><div><div className="flex items-center gap-2 text-xs font-bold uppercase tracking-[0.16em] text-primary"><ShieldCheck size={15} /> Your attempt</div><h2 className="mt-1 text-xl font-bold text-text">Submit for server grading</h2></div><span className="text-xs text-text-muted">{answer.length} chars</span></div>
              {isCodingQuestion ? (
                <div className="mt-4 overflow-hidden rounded-2xl border border-border">
                  <LeetCodeEditorPanel
                    problemId={questionId}
                    problem={question}
                    onResult={(result) => {
                      setSubmission(result);
                      const returnedAttemptId = text(result?.attempt_id);
                      if (returnedAttemptId) {
                        setAttemptId(returnedAttemptId);
                        void loadAnalysis(returnedAttemptId);
                      }
                    }}
                  />
                </div>
              ) : (
                <textarea value={answer} onChange={(event) => setAnswer(event.target.value)} disabled={Boolean(submission)} placeholder="Write your answer here…" className="mt-4 min-h-[210px] w-full resize-y rounded-2xl border border-border bg-surface-hover p-4 text-sm leading-6 text-text outline-none transition-colors placeholder:text-text-muted focus:border-primary focus:ring-2 focus:ring-primary/20" aria-label="Your answer" />
              )}
              <div className="mt-3 flex items-start gap-2 text-xs leading-5 text-text-muted"><LockKeyhole size={14} className="mt-0.5 shrink-0" /> Private tests and answer keys never render in this workspace.</div>
              {!isCodingQuestion && (!submission ? <Button className="mt-4" fullWidth size="lg" loading={submitting} disabled={!answer.trim()} onClick={() => void submit()} rightIcon={<ArrowRight size={17} />}>Submit answer</Button> : <div className={`mt-4 rounded-2xl border p-4 ${submission.passed === true ? "border-subject-verbal/20 bg-subject-verbal/10" : "border-subject-boss/20 bg-subject-boss/10"}`} role="status"><div className="flex items-center gap-2 font-semibold text-text">{submission.passed === true ? <CheckCircle2 size={18} className="text-subject-verbal" /> : <XCircle size={18} className="text-subject-boss" />}{submission.passed === true ? "Server accepted this answer" : "Server marked this answer incorrect"}</div>{typeof submission.score === "number" && <p className="mt-1 text-sm text-text-muted">Score: {submission.score}</p>}{text(submission.feedback) && <p className="mt-2 text-sm leading-6 text-text-muted">{text(submission.feedback)}</p>}<Link to="/question-bank" className="mt-3 inline-flex items-center gap-2 rounded-xl border border-border px-3 py-2 text-sm font-semibold text-text transition-colors hover:border-primary hover:text-primary">Choose another question <ArrowRight size={14} /></Link></div>)}
            </Card>

            <Card pad="sm" className="bg-surface-hover">
              <div className="flex items-start gap-3"><ShieldCheck size={17} className="mt-0.5 shrink-0 text-subject-verbal" /><div><p className="text-sm font-semibold text-text">Evidence, not assumptions</p><p className="mt-1 text-xs leading-5 text-text-muted">Diagnosis, repair, mastery, and revision status appear only when the server has persisted enough trusted evidence for your account.</p></div></div>
            </Card>
          </div>
        </div>
      </div>
    </motion.main>
  );
}
