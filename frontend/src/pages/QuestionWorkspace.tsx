import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";
import { motion } from "framer-motion";
import {
  AlertCircle,
  ArrowLeft,
  Clock3,
  ShieldCheck,
} from "lucide-react";
import { Card } from "../design-system/Card";
import QuestionWorkspacePanels from "../components/question-intelligence/QuestionWorkspacePanels";
import { usePageMeta } from "../hooks/usePageMeta";
import useReducedMotion from "../hooks/useReducedMotion";
import { requestWithRetry } from "../services/api/request";
import {
  questionIntelligenceApi,
  type QuestionIntelligenceResult,
  type QuestionWorkspaceQuestion,
  type QuestionWorkspaceSubmission,
} from "../services/api/questionIntelligence";
import type {
  QuestionVisualizationRequest,
  QuestionVisualizationResponse,
  QuestionVisualizationManipulation,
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
    interaction: asRecord(binding.interaction) as QuestionVisualizationResponse["interaction"],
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
  const questionIdRef = useRef(questionId);
  const workspaceRequestRef = useRef(0);
  const analysisRequestRef = useRef(0);
  const visualizationRequestRef = useRef(0);
  const hintRequestRef = useRef(0);
  const submissionRequestRef = useRef(0);
  const mountedRef = useRef(true);
  const [workspaceRetry, setWorkspaceRetry] = useState(0);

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
  const [visualizationRequest, setVisualizationRequest] = useState<QuestionVisualizationRequest | null>(null);
  const [visualizationLoading, setVisualizationLoading] = useState(false);
  const [visualizationError, setVisualizationError] = useState("");
  const [visualStep, setVisualStep] = useState(0);
  const [isPlaying, setIsPlaying] = useState(false);
  const [playbackSpeed, setPlaybackSpeed] = useState(1);

  questionIdRef.current = questionId;

  useEffect(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
    };
  }, []);

  usePageMeta(
    text(question?.title, question?.question_title || "Question Workspace"),
    "Solve a server-backed placement question with deterministic visual guidance and evidence-based repair.",
  );

  useEffect(() => {
    const requestId = ++workspaceRequestRef.current;
    // Invalidate every child request from the previous question before the
    // new release is loaded. The API wrapper does not expose AbortSignals, so
    // generation checks are the authoritative stale-response guard here.
    ++analysisRequestRef.current;
    ++visualizationRequestRef.current;
    ++hintRequestRef.current;
    ++submissionRequestRef.current;
    const isCurrent = () =>
      mountedRef.current && workspaceRequestRef.current === requestId && questionIdRef.current === questionId;

    setQuestionLoading(true);
    setQuestionError("");
    setQuestion(null);
    setVisualizationRequest(null);
    setVisualization(null);
    setVisualizationLoading(false);
    setVisualizationError("");
    setVisualStep(0);
    setIsPlaying(false);
    setSubmission(null);
    setSubmissionError("");
    setAnswer("");
    setHints([]);
    setHintError("");
    setAttemptId(initialAttemptId);
    setAnalysis(null);
    setAnalysisError("");
    setAnalysisLoading(Boolean(initialAttemptId));
    startedAt.current = Date.now();

    if (!questionId) {
      setQuestionLoading(false);
      setQuestionError("A question identifier is required to open this workspace.");
      return;
    }

    const loadWorkspace = async () => {
      try {
        const result = await questionIntelligenceApi.getWorkspace(questionId);
        if (!isCurrent()) return;

        setQuestion(result.question);
        setQuestionLoading(false);
        const binding = asRecord(result.visualization);
        const request = asRecord(binding.request);
        const conceptual = conceptualVisualization(binding);
        if (conceptual) {
          setVisualization(conceptual);
          setVisualStep(0);
          setPlaybackSpeed(conceptual.playback.speed || 1);
        } else if (binding.available === true && Object.keys(asRecord(request.input_data)).length > 0) {
          setVisualizationRequest(request as QuestionVisualizationRequest);
          setVisualizationLoading(true);
          try {
            const trace = await questionIntelligenceApi.generateVisualization(request as QuestionVisualizationRequest);
            if (!isCurrent()) return;
            if (trace.steps.length > 0) {
              setVisualization(trace);
              setVisualStep(0);
              setPlaybackSpeed(trace.playback.speed || 1);
            } else {
              setVisualizationError("The server returned no trace steps; nothing was invented for display.");
            }
          } catch (error) {
            if (isCurrent()) setVisualizationError(error instanceof Error ? error.message : "Visual trace unavailable.");
          } finally {
            if (isCurrent()) setVisualizationLoading(false);
          }
        } else {
          setVisualizationError(text(binding.reason, "No question-bound deterministic trace is available yet."));
        }
      } catch (error) {
        if (!isCurrent()) return;
        setQuestionError(error instanceof Error ? error.message : "Question unavailable.");
        setQuestionLoading(false);
      }
    };

    void loadWorkspace();

    return () => {
      // The monotonically increasing request ID and mounted guard make late
      // promises inert, even when the API wrapper cannot cancel a request.
    };
  }, [initialAttemptId, questionId, workspaceRetry]);

  const loadAnalysis = useCallback(async (serverAttemptId: string, knownPassed?: boolean) => {
    if (!serverAttemptId) return;
    const requestId = ++analysisRequestRef.current;
    const isCurrent = () =>
      mountedRef.current && analysisRequestRef.current === requestId && questionIdRef.current === questionId;

    setAnalysisLoading(true);
    setAnalysisError("");
    setIsPlaying(false);

    try {
      let passed = knownPassed;
      if (passed === undefined) {
        const evidence = await questionIntelligenceApi.getAttemptEvidence(serverAttemptId);
        if (!isCurrent()) return;
        const attempt = asRecord(evidence.attempt);
        const evidencePassed = attempt.passed ?? evidence.passed;
        passed = typeof evidencePassed === "boolean" ? evidencePassed : undefined;
      }

      // The diagnosis endpoint accepts incorrect attempts only. A successful
      // compiler/answer submission gets a neutral state backed by the
      // authoritative verdict; the UI never invents a diagnosis or mastery.
      if (passed === true) {
        setAnalysis({
          user_id: "",
          attempt_id: serverAttemptId,
          status: "not_incorrect",
          reason: "The authoritative grader accepted this attempt. Diagnosis was not requested.",
        });
        setAnalysisLoading(false);
        return;
      }

      if (passed !== false) {
        setAnalysis(null);
        setAnalysisError("The persisted attempt has no authoritative pass/fail outcome. Diagnosis was not requested.");
        setAnalysisLoading(false);
        return;
      }

      setVisualization(null);
      setVisualizationRequest(null);
      setVisualizationError("");
      setVisualStep(0);

      const result = await questionIntelligenceApi.analyzeIncorrectAttempt(serverAttemptId);
      if (!isCurrent()) return;
      setAnalysis(result);
      setAnalysisLoading(false);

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
        setVisualizationRequest(request as QuestionVisualizationRequest);
        const visualRequestId = ++visualizationRequestRef.current;
        setVisualizationLoading(true);
        try {
          const trace = await questionIntelligenceApi.generateVisualization(request as QuestionVisualizationRequest);
          if (!isCurrent() || visualizationRequestRef.current !== visualRequestId) return;
          if (trace.steps.length > 0) {
            setVisualization(trace);
            setVisualStep(Math.min(trace.playback.start_step, trace.steps.length - 1));
            setPlaybackSpeed(trace.playback.speed || 1);
          } else {
            setVisualizationError("The server returned no trace steps; nothing was invented for display.");
          }
        } catch (error) {
          if (isCurrent() && visualizationRequestRef.current === visualRequestId) {
            setVisualizationError(error instanceof Error ? error.message : "Visual trace unavailable.");
          }
        } finally {
          if (isCurrent() && visualizationRequestRef.current === visualRequestId) setVisualizationLoading(false);
        }
      }
    } catch (error) {
      if (!isCurrent()) return;
      setAnalysisError(error instanceof Error ? error.message : "Unable to load persisted attempt evidence.");
      setAnalysisLoading(false);
    }
  }, [questionId]);

  const replayVisualization = useCallback(async (manipulation: QuestionVisualizationManipulation) => {
    if (!visualizationRequest) return;
    const requestId = ++visualizationRequestRef.current;
    const expectedQuestionId = questionId;
    const isCurrent = () =>
      mountedRef.current && visualizationRequestRef.current === requestId && questionIdRef.current === expectedQuestionId;
    setVisualizationLoading(true);
    setVisualizationError("");
    setIsPlaying(false);
    try {
      const trace = await questionIntelligenceApi.generateVisualization({
        ...visualizationRequest,
        manipulation,
        playback: { mode: "manual", start_step: 0, loop: false },
      });
      if (!isCurrent()) return;
      if (trace.steps.length === 0) throw new Error("The server returned no trace steps; nothing was invented for display.");
      setVisualization(trace);
      setVisualStep(0);
      setPlaybackSpeed(trace.playback.speed || 1);
    } catch (error) {
      if (isCurrent()) setVisualizationError(error instanceof Error ? error.message : "Visible input replay failed.");
    } finally {
      if (isCurrent()) setVisualizationLoading(false);
    }
  }, [questionId, visualizationRequest]);

  useEffect(() => {
    setAnalysis(null);
    setAnalysisError("");
    setAnalysisLoading(Boolean(initialAttemptId));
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
    const requestId = ++hintRequestRef.current;
    const isCurrent = () =>
      mountedRef.current && hintRequestRef.current === requestId && questionIdRef.current === questionId;
    setHintLoading(true);
    setHintError("");
    try {
      const result = await questionIntelligenceApi.getHint(questionId, hints.length + 1);
      if (!isCurrent()) return;
      const nextHint = text(result.hint);
      if (nextHint) setHints((current) => [...current, nextHint]);
      else setHintError("The server did not return a hint for this question.");
    } catch (error) {
      if (isCurrent()) setHintError(error instanceof Error ? error.message : "Hint unavailable.");
    } finally {
      if (isCurrent()) setHintLoading(false);
    }
  };

  const submit = async () => {
    if (!questionId || !answer.trim() || submitting) return;
    const requestId = ++submissionRequestRef.current;
    const isCurrent = () =>
      mountedRef.current && submissionRequestRef.current === requestId && questionIdRef.current === questionId;
    setSubmitting(true);
    setSubmissionError("");
    try {
      const result = await questionIntelligenceApi.submitAnswer(
        questionId,
        answer.trim(),
        Math.floor((Date.now() - startedAt.current) / 1000),
      );
      if (!isCurrent()) return;
      setSubmission(result);
      const returnedAttemptId = text(result.attempt_id);
      const knownPassed = typeof result.passed === "boolean"
        ? result.passed
        : typeof result.all_passed === "boolean" ? result.all_passed : undefined;
      if (returnedAttemptId) {
        setAttemptId(returnedAttemptId);
        await loadAnalysis(returnedAttemptId, knownPassed);
      } else {
        setAnalysis(null);
        setAnalysisError("The server response did not include a persisted attempt ID. No diagnosis or mastery state was inferred.");
      }
    } catch (error) {
      if (isCurrent()) setSubmissionError(error instanceof Error ? error.message : "Submission failed.");
    } finally {
      if (isCurrent()) setSubmitting(false);
    }
  };

  const handleEditorResult = useCallback(async (result: QuestionWorkspaceSubmission) => {
    const requestId = ++submissionRequestRef.current;
    const expectedQuestionId = questionId;
    const isCurrent = () =>
      mountedRef.current && submissionRequestRef.current === requestId && questionIdRef.current === expectedQuestionId;

    setSubmission(result);
    setSubmissionError("");
    setAnalysisError("");

    const directAttemptId = text(result.attempt_id);
    const knownPassed = typeof result.passed === "boolean"
      ? result.passed
      : typeof result.all_passed === "boolean"
        ? result.all_passed
        : typeof result.solved === "boolean" ? result.solved : undefined;

    if (directAttemptId) {
      setAttemptId(directAttemptId);
      await loadAnalysis(directAttemptId, knownPassed);
      return;
    }

    // Coding submissions expose a submission row first. Resolve that row
    // through the canonical learning adapter before using any attempt ID.
    // `learning.event_id` is deliberately not accepted as a substitute: it is
    // an event identifier, not the owned attempt contract used by diagnosis.
    const submissionId = text(result.submission_id);
    if (!submissionId) {
      setAttemptId("");
      setAnalysis(null);
      setAnalysisError("The grader returned no persisted submission or attempt ID. No diagnosis or mastery state was inferred.");
      return;
    }

    setAnalysisLoading(true);
    try {
      const projection = await requestWithRetry<Record<string, unknown>>(
        "/api/v1/question-learning/attempts",
        {
          method: "POST",
          body: JSON.stringify({ submission_id: submissionId }),
        },
      );
      if (!isCurrent()) return;

      const projectedAttempt = asRecord(projection.attempt);
      const persistedAttemptId = text(projectedAttempt.attempt_id, text(projection.attempt_id));
      if (!persistedAttemptId) {
        setAttemptId("");
        setAnalysis(null);
        setAnalysisLoading(false);
        setAnalysisError("The grader saved a submission but did not return its owned attempt ID. No diagnosis or mastery state was inferred.");
        return;
      }

      const projectedPassed = projectedAttempt.passed ?? asRecord(projection.learning).passed;
      const persistedPassed = typeof projectedPassed === "boolean" ? projectedPassed : knownPassed;
      setAttemptId(persistedAttemptId);
      await loadAnalysis(persistedAttemptId, persistedPassed);
    } catch (error) {
      if (!isCurrent()) return;
      setAnalysisLoading(false);
      setAnalysisError(error instanceof Error ? error.message : "The submitted code could not be linked to a persisted attempt.");
    }
  }, [loadAnalysis, questionId]);

  const diagnosis = asRecord(analysis?.diagnosis);
  const repair = asRecord(analysis?.repair);
  const retest = asRecord(analysis?.retest);
  const missionId = text(repair.mission_id);
  const subject = text(diagnosis.subject, "coding");
  const retestHref = retest.status === "ready" && missionId
    ? `/repair/${encodeURIComponent(subject)}?mission=${encodeURIComponent(missionId)}`
    : null;
  const retryAnalysis = () => {
    if (attemptId) void loadAnalysis(attemptId);
  };
  const retryVisual = () => {
    if (visualizationRequest) {
      void replayVisualization({});
    } else {
      setWorkspaceRetry((current) => current + 1);
    }
  };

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
            <div className="mt-5 flex flex-wrap items-center justify-center gap-3">
              <button type="button" onClick={() => setWorkspaceRetry((current) => current + 1)} className="rounded-xl bg-primary px-4 py-2.5 text-sm font-semibold text-primary-text shadow-primary hover:bg-primary-dark">Retry</button>
              <Link to="/question-bank" className="inline-flex items-center gap-2 text-sm font-semibold text-primary hover:underline"><ArrowLeft size={15} /> Back to Question Bank</Link>
            </div>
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

        {submissionError && <div className="mb-3 rounded-2xl border border-subject-boss/20 bg-subject-boss/10 p-4 text-sm text-subject-boss" role="alert"><div className="flex items-start gap-2"><AlertCircle size={17} className="mt-0.5 shrink-0" /><span>{submissionError}</span></div></div>}
        {analysisError && <div className="mb-3 flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-subject-boss/20 bg-subject-boss/10 p-4 text-sm text-subject-boss" role="alert"><div className="flex items-start gap-2"><AlertCircle size={17} className="mt-0.5 shrink-0" /><span>{analysisError}</span></div>{attemptId && <button type="button" onClick={retryAnalysis} className="shrink-0 rounded-lg border border-subject-boss/30 bg-surface px-3 py-2 text-xs font-semibold text-subject-boss hover:bg-subject-boss/10">Retry diagnosis</button>}</div>}
        {visualizationError && <div className="mb-5 flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-subject-aptitude/20 bg-subject-aptitude/10 p-4 text-sm text-text-muted" role="status"><span>Visual evidence is temporarily unavailable: {visualizationError}</span><button type="button" onClick={retryVisual} className="shrink-0 rounded-lg border border-border bg-surface px-3 py-2 text-xs font-semibold text-text hover:border-primary hover:text-primary">Retry visual evidence</button></div>}

        <QuestionWorkspacePanels
          question={question}
          questionId={questionId}
          isCodingQuestion={isCodingQuestion}
          statement={statement}
          constraints={constraints}
          examples={examples}
          answer={answer}
          setAnswer={setAnswer}
          submission={submission}
          submitting={submitting}
          onSubmitAnswer={() => void submit()}
          onEditorResult={(result) => void handleEditorResult(result)}
          hints={hints}
          hintLoading={hintLoading}
          hintError={hintError}
          requestHint={() => void requestHint()}
          visualization={visualization}
          visualizationLoading={visualizationLoading}
          visualizationError={visualizationError}
          visualStep={visualStep}
          setVisualStep={setVisualStep}
          isPlaying={isPlaying}
          setIsPlaying={setIsPlaying}
          playbackSpeed={playbackSpeed}
          setPlaybackSpeed={setPlaybackSpeed}
          onManipulateVisualization={(manipulation) => void replayVisualization(manipulation)}
          visualizationManipulationLoading={visualizationLoading}
          traceQuestionId={traceQuestionId}
          traceVersion={traceVersion}
          analysis={analysis}
          analysisLoading={analysisLoading}
          analysisError={analysisError}
          attemptId={attemptId}
          retestHref={retestHref}
          submissionError={submissionError}
        />
      </div>
    </motion.main>
  );
}
