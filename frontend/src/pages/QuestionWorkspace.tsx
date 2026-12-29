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

  usePageMeta(
    text(question?.title, question?.question_title || "Question Workspace"),
    "Solve a server-backed placement question with deterministic visual guidance and evidence-based repair.",
  );

  useEffect(() => {
    let active = true;
    setQuestionLoading(true);
    setQuestionError("");
      setQuestion(null);
    setVisualizationRequest(null);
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
          setVisualizationRequest(request as QuestionVisualizationRequest);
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
    setVisualizationRequest(null);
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
        setVisualizationRequest(request as QuestionVisualizationRequest);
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

  const replayVisualization = useCallback(async (manipulation: QuestionVisualizationManipulation) => {
    if (!visualizationRequest) return;
    setVisualizationLoading(true);
    setVisualizationError("");
    setIsPlaying(false);
    try {
      const trace = await questionIntelligenceApi.generateVisualization({
        ...visualizationRequest,
        manipulation,
        playback: { mode: "manual", start_step: 0, loop: false },
      });
      if (trace.steps.length === 0) throw new Error("The server returned no trace steps; nothing was invented for display.");
      setVisualization(trace);
      setVisualStep(0);
      setPlaybackSpeed(trace.playback.speed || 1);
    } catch (error) {
      setVisualizationError(error instanceof Error ? error.message : "Visible input replay failed.");
    } finally {
      setVisualizationLoading(false);
    }
  }, [visualizationRequest]);

  useEffect(() => {
    setAnalysis(null);
    setAnalysisError("");
    setVisualization(null);
    setVisualizationRequest(null);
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

  const diagnosis = asRecord(analysis?.diagnosis);
  const repair = asRecord(analysis?.repair);
  const retest = asRecord(analysis?.retest);
  const missionId = text(repair.mission_id);
  const subject = text(diagnosis.subject, "coding");
  const retestHref = retest.status === "ready" && missionId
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
          onEditorResult={(result) => {
            const returnedAttemptId = text(
              result.attempt_id,
              text(result.learning?.event_id),
            );
            setSubmission(
              returnedAttemptId && !result.attempt_id
                ? { ...result, attempt_id: returnedAttemptId }
                : result,
            );
            if (returnedAttemptId) {
              setAttemptId(returnedAttemptId);
              void loadAnalysis(returnedAttemptId);
            }
          }}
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
