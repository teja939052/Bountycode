import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { motion } from "framer-motion";
import {
  AlertCircle,
  ArrowRight,
  BarChart3,
  Bot,
  CheckCircle,
  ChevronLeft,
  ChevronRight,
  RotateCcw,
  Sparkles,
  WifiOff,
} from "lucide-react";
import {
  questionAnalyticsApi,
  type QuestionAnalyticsResponse,
} from "../services/api/questionAnalytics";
import {
  questionIntelligenceApi,
  type QuestionIntelligenceResult,
} from "../services/api/questionIntelligence";
import {
  generateQuestionVisualization,
  type QuestionVisualizationRequest,
  type QuestionVisualizationResponse,
} from "../services/api/questionVisualization";
import { requestWithRetry as request } from "../services/api/request";
import { Button } from "../design-system/Button";
import { Card } from "../design-system/Card";
import useAuthStore from "../store/authStore";
import {
  enqueueOfflineQuestionEvent,
  flushOfflineQuestionEvents,
  getOfflineQuestionEventState,
  type QuestionEventServerEnvelope,
} from "../utils/offlineQuestionEvents";
import useReducedMotion from "../hooks/useReducedMotion";

type Metric = Record<string, unknown>;

type MistakeRow = {
  id: string;
  title: string;
  detail: string;
  kind: "misconception" | "question";
  code?: string;
  questionId?: string;
};

const asRecord = (value: unknown): Metric =>
  value && typeof value === "object" && !Array.isArray(value)
    ? (value as Metric)
    : {};

const asArray = (value: unknown): unknown[] => (Array.isArray(value) ? value : []);

const text = (value: unknown, fallback = "") =>
  typeof value === "string" && value.trim() ? value : fallback;

const numberValue = (value: unknown) =>
  typeof value === "number" && Number.isFinite(value) ? value : null;

const humanize = (value: string) =>
  value
    .replace(/^[a-z]+\./i, "")
    .replace(/[_.-]+/g, " ")
    .replace(/\b\w/g, (character) => character.toUpperCase());

function metric(response: QuestionAnalyticsResponse | null, key: string): Metric {
  return asRecord(response?.metrics?.[key]);
}

function metricIsInsufficient(value: Metric) {
  return value.status === "insufficient_data";
}

function buildMistakes(response: QuestionAnalyticsResponse | null): MistakeRow[] {
  const rows: MistakeRow[] = [];
  const repeated = asArray(metric(response, "repeated_misconceptions").misconceptions);
  repeated.forEach((item, index) => {
    const row = asRecord(item);
    const code = text(row.code, `misconception-${index + 1}`);
    const occurrences = numberValue(row.occurrences);
    const questions = numberValue(row.questions);
    rows.push({
      id: `misconception:${code}`,
      title: humanize(code),
      detail: `${occurrences ?? "Observed"} repeated failure${occurrences === 1 ? "" : "s"}${questions === null ? "" : ` across ${questions} question${questions === 1 ? "" : "s"}`}.`,
      kind: "misconception",
      code,
    });
  });

  const difficult = asArray(metric(response, "difficult_questions").questions);
  difficult.forEach((item) => {
    const row = asRecord(item);
    const questionId = text(row.question_id);
    if (!questionId) return;
    const attempts = numberValue(row.attempts);
    const accuracy = numberValue(row.accuracy);
    rows.push({
      id: `question:${questionId}`,
      title: `Question ${questionId}`,
      detail: `${attempts ?? "Repeated"} persisted attempts · ${accuracy === null ? "accuracy unavailable" : `${Math.round(accuracy * 100)}% accuracy`}.`,
      kind: "question",
      questionId,
    });
  });
  return rows;
}

function analyticsConsent(): "granted" | "denied" {
  return typeof window !== "undefined" && window.localStorage.getItem("cookie_consent") === "accepted"
    ? "granted"
    : "denied";
}

function sendQuestionEvent(event: QuestionEventServerEnvelope) {
  return request<{ accepted?: boolean }>("/api/v1/analytics/track", {
    method: "POST",
    body: JSON.stringify({
      event: event.event_type,
      path: "/mistake-notebook",
      properties: { ...event.payload, question_id: event.question_id },
      timestamp: event.occurred_at,
      analytics_consent: event.analytics_consent,
      idempotency_key: event.idempotency_key,
    }),
  }, 0).then((response) => ({
    accepted: response.accepted === true,
    recorded: response.accepted === true,
  }));
}

export default function MistakeNotebook() {
  const reduced = useReducedMotion();
  const { user } = useAuthStore();
  const [searchParams] = useSearchParams();
  const attemptId = searchParams.get("attempt_id")?.trim() || "";
  const [analytics, setAnalytics] = useState<QuestionAnalyticsResponse | null>(null);
  const [analyticsLoading, setAnalyticsLoading] = useState(true);
  const [analyticsError, setAnalyticsError] = useState("");
  const [analysis, setAnalysis] = useState<QuestionIntelligenceResult | null>(null);
  const [analysisLoading, setAnalysisLoading] = useState(false);
  const [analysisError, setAnalysisError] = useState("");
  const [visualization, setVisualization] = useState<QuestionVisualizationResponse | null>(null);
  const [visualizationLoading, setVisualizationLoading] = useState(false);
  const [visualizationError, setVisualizationError] = useState("");
  const [visualStep, setVisualStep] = useState(0);
  const [queueTotal, setQueueTotal] = useState(0);
  const eventRecorded = useRef(false);

  const refreshQueueState = useCallback(async (owner: string) => {
    if (!owner) return;
    try {
      const state = await getOfflineQuestionEventState(owner);
      setQueueTotal(state.total);
    } catch {
      // The queue is observational infrastructure; it must not block the notebook.
    }
  }, []);

  const flushQueue = useCallback(async (owner: string) => {
    if (!owner || analyticsConsent() !== "granted") return;
    try {
      await flushOfflineQuestionEvents(owner, sendQuestionEvent);
    } catch {
      // Pending events stay durable in the queue and will retry on the next online event.
    }
    await refreshQueueState(owner);
  }, [refreshQueueState]);

  const recordNotebookEvent = useCallback(async (owner: string, eventType: string) => {
    if (!owner || analyticsConsent() !== "granted") return;
    try {
      await enqueueOfflineQuestionEvent(owner, {
        kind: "question",
        eventType,
        payload: { surface: "mistake_notebook" },
        // The queue owns event identity: it creates a fresh key per visit and
        // persists that key so reconnect retries remain idempotent.
        analyticsConsent: "granted",
      });
      await flushQueue(owner);
    } catch {
      // Analytics must never turn a working student surface into an error state.
    }
  }, [flushQueue]);

  const loadAnalytics = useCallback(async () => {
    setAnalyticsLoading(true);
    setAnalyticsError("");
    try {
      const result = await questionAnalyticsApi.getMine(30, analyticsConsent());
      setAnalytics(result);
    } catch (error) {
      setAnalyticsError(error instanceof Error ? error.message : "Unable to load question evidence.");
    } finally {
      setAnalyticsLoading(false);
    }
  }, []);

  const loadIntelligence = useCallback(async () => {
    if (!attemptId) {
      setAnalysis(null);
      return;
    }
    setAnalysisLoading(true);
    setAnalysisError("");
    setVisualization(null);
    setVisualizationError("");
    try {
      const result = await questionIntelligenceApi.analyzeIncorrectAttempt(attemptId);
      setAnalysis(result);
      const visualizationBinding = asRecord(result.visualization);
      const visualizationRequest = asRecord(visualizationBinding.request);
      const inputData = asRecord(visualizationRequest.input_data);
      if (
        result.status === "repair_pending" &&
        visualizationBinding.status === "available" &&
        Object.keys(inputData).length > 0
      ) {
        setVisualizationLoading(true);
        try {
          const trace = await generateQuestionVisualization(
            visualizationRequest as QuestionVisualizationRequest,
          );
          setVisualization(trace);
          setVisualStep(Math.min(trace.playback.start_step, Math.max(trace.steps.length - 1, 0)));
        } catch (error) {
          setVisualizationError(error instanceof Error ? error.message : "Visual trace unavailable for this diagnosis.");
        } finally {
          setVisualizationLoading(false);
        }
      } else if (result.status === "repair_pending") {
        setVisualizationError(
          text(
            visualizationBinding.reason,
            "The released question has no deterministic visual trace available.",
          ),
        );
      }
      if (user?.id) void recordNotebookEvent(user.id, "question_intelligence_opened");
    } catch (error) {
      setAnalysisError(error instanceof Error ? error.message : "Unable to analyze this failed attempt.");
    } finally {
      setAnalysisLoading(false);
    }
  }, [attemptId, recordNotebookEvent, user?.id]);

  useEffect(() => {
    void loadAnalytics();
    void loadIntelligence();
    if (user?.id && !eventRecorded.current) {
      eventRecorded.current = true;
      void recordNotebookEvent(user.id, "mistake_notebook_viewed");
      void refreshQueueState(user.id);
      const onOnline = () => void flushQueue(user.id);
      window.addEventListener("online", onOnline);
      return () => window.removeEventListener("online", onOnline);
    }
  }, [flushQueue, loadAnalytics, loadIntelligence, recordNotebookEvent, refreshQueueState, user?.id]);

  const mistakes = useMemo(() => buildMistakes(analytics), [analytics]);
  const hasAttemptEvidence = Boolean(analytics && metric(analytics, "attempts").status === "ready");
  const insufficientEvidence = Boolean(
    analytics &&
    (metricIsInsufficient(metric(analytics, "accuracy")) || metricIsInsufficient(metric(analytics, "attempts"))) &&
    mistakes.length === 0,
  );
  const diagnosis = asRecord(analysis?.diagnosis);
  const repair = asRecord(analysis?.repair);
  const retest = asRecord(analysis?.retest);
  const repairPlan = asRecord(repair.plan);
  const repairSteps = asArray(repairPlan.steps) as Metric[];
  const missionId = text(repair.mission_id);
  const subject = text(diagnosis.subject, "coding");
  const retestReady = retest.status === "ready" && Boolean(missionId);
  const retestHref = retestReady
    ? `/repair/${encodeURIComponent(subject)}?mission=${encodeURIComponent(missionId)}`
    : null;
  const currentVisualStep = visualization?.steps[visualStep] || null;
  const visualizationBinding = asRecord(analysis?.visualization);
  const visualizationContext = asRecord(visualizationBinding.context);
  const observedFailure = asRecord(visualizationContext.observed_failure);

  return (
    <motion.div
      initial={reduced ? {} : { opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      className="min-h-screen bg-canvas py-6 px-4 md:px-8"
    >
      <div className="max-w-5xl mx-auto">
        <div className="flex items-center justify-between mb-8 gap-4">
          <div>
            <h1 className="text-2xl font-bold text-text-primary mb-1">Mistake Notebook</h1>
            <p className="text-sm text-text-muted">
              Review server-confirmed gaps, repair the cause, and prove the repair with an independent retest.
            </p>
          </div>
          <Button variant="outline" size="sm" onClick={() => { void loadAnalytics(); void loadIntelligence(); }}>
            <RotateCcw size={14} className="mr-2" /> Refresh
          </Button>
        </div>

        {analyticsError && (
          <div className="mb-6 p-4 rounded-xl border border-brand-coral/20 bg-brand-coral-pale text-sm text-brand-coral" role="alert">
            <strong>Unable to load question evidence.</strong> {analyticsError}
          </div>
        )}
        {analysisError && (
          <div className="mb-6 p-4 rounded-xl border border-brand-coral/20 bg-brand-coral-pale text-sm text-brand-coral" role="alert">
            <strong>Unable to analyze this failed attempt.</strong> {analysisError}
          </div>
        )}
        {queueTotal > 0 && (
          <div className="mb-6 flex items-center gap-2 rounded-xl border border-brand-primary/10 bg-brand-bg p-3 text-xs text-text-muted" role="status">
            <WifiOff size={14} /> {queueTotal} offline question event{queueTotal === 1 ? "" : "s"} pending; they will sync when you reconnect.
          </div>
        )}

        {attemptId && analysisLoading && (
          <Card interactive={false} className="mb-6" role="status">
            <div className="p-5 text-sm text-text-muted">Loading diagnosis, repair steps, and retest gate…</div>
          </Card>
        )}

        {analysis && !analysisLoading && (
          <Card interactive={false} className="mb-6">
            <div className="p-6">
              {analysis.status === "insufficient_evidence" && (
                <div className="rounded-xl border border-amber-500/20 bg-amber-500/5 p-4" role="status">
                  <div className="flex items-center gap-2 text-amber-700 font-semibold"><AlertCircle size={16} /> Insufficient evidence</div>
                  <p className="mt-2 text-sm text-text-muted">{text(analysis.reason, "This attempt does not meet the evidence gate for a deterministic diagnosis.")}</p>
                  <Link to="/question-bank" className="mt-3 inline-flex items-center text-sm font-medium text-brand-primary hover:underline">
                    Build independent evidence <ArrowRight size={14} className="ml-1" />
                  </Link>
                </div>
              )}
              {analysis.status === "not_incorrect" && (
                <div className="rounded-xl border border-emerald-500/20 bg-emerald-500/5 p-4" role="status">
                  <div className="flex items-center gap-2 text-emerald-700 font-semibold"><CheckCircle size={16} /> No repair needed for this attempt</div>
                  <p className="mt-2 text-sm text-text-muted">The server marked this attempt as passed, so it cannot create a mistake diagnosis.</p>
                </div>
              )}
              {analysis.status === "repair_pending" && (
                <>
                  <div className="flex items-start justify-between gap-4">
                    <div>
                      <div className="text-[10px] font-mono uppercase tracking-[0.24em] text-brand-muted">Server diagnosis</div>
                      <h2 className="mt-1 text-xl font-bold text-text-primary">
                        {asArray(diagnosis.misconceptions).length > 0
                          ? text(asRecord(diagnosis.misconceptions[0]).name, "Observed misconception")
                          : text(diagnosis.subject, "Observed learning gap")}
                      </h2>
                      <p className="mt-1 text-sm text-text-muted">{text(diagnosis.reason, "Derived from trusted, independent failure evidence.")}</p>
                    </div>
                    <span className="shrink-0 text-xs font-mono text-brand-secondary">TRUSTED · INDEPENDENT</span>
                  </div>
                  {asArray(diagnosis.codes).length > 0 && (
                    <div className="mt-4 flex flex-wrap gap-2">
                      {asArray(diagnosis.codes).map((code) => (
                        <span key={String(code)} className="rounded-full border border-brand-primary/10 bg-brand-bg px-2.5 py-1 text-[10px] font-mono text-brand-muted">{String(code)}</span>
                      ))}
                    </div>
                  )}
                  <div className="mt-5 rounded-xl border border-brand-primary/10 bg-brand-bg p-4">
                    <div className="flex items-center gap-2 text-sm font-semibold text-text-primary"><Bot size={15} /> Repair plan</div>
                    {repairSteps.length > 0 ? (
                      <ol className="mt-3 space-y-3">
                        {repairSteps.map((step, index) => (
                          <li key={`${String(step.step ?? index + 1)}-${String(step.title ?? index)}`} className="flex items-start gap-3">
                            <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-brand-primary text-xs font-bold text-white">{String(step.step ?? index + 1)}</span>
                            <div>
                              <div className="text-sm font-semibold text-text-primary">{text(step.title, "Targeted practice")}</div>
                              <p className="mt-1 text-sm text-text-muted">{text(step.description, "Complete the next repair step using the canonical lesson or practice flow.")}</p>
                            </div>
                          </li>
                        ))}
                      </ol>
                    ) : (
                      <p className="mt-2 text-sm text-text-muted">The repair mission is open; use the canonical repair flow to continue.</p>
                    )}
                  </div>
                  <div className="mt-5 rounded-xl border border-brand-coral/20 bg-brand-coral-pale p-4">
                    <div className="flex items-center gap-2 text-sm font-semibold text-text-primary"><Sparkles size={15} className="text-brand-coral" /> Independent retest</div>
                    <p className="mt-2 text-sm text-text-muted">Mastery stays gated until a fresh released question is completed without hints.</p>
                    <div className="mt-3 flex flex-wrap items-center gap-3">
                      {retestHref ? (
                        <Link to={retestHref} className="inline-flex items-center rounded-lg bg-brand-primary px-3 py-2 text-sm font-medium text-white hover:opacity-90">
                          Start independent retest <ArrowRight size={14} className="ml-1" />
                        </Link>
                      ) : (
                        <span className="text-sm font-medium text-brand-coral">Retest unavailable until the repair mission is ready.</span>
                      )}
                      <span className="text-xs text-text-muted">Status: {text(retest.status, "unknown")}</span>
                    </div>
                  </div>
                </>
              )}
            </div>
          </Card>
        )}

        {visualizationLoading && (
          <Card interactive={false} className="mb-6" role="status">
            <div className="p-5 text-sm text-text-muted">Loading the deterministic visual trace…</div>
          </Card>
        )}
        {visualizationError && (
          <div className="mb-6 rounded-xl border border-amber-500/20 bg-amber-500/5 p-4 text-sm text-amber-700" role="status">
            Visual trace unavailable for this diagnosis: {visualizationError}
          </div>
        )}
        {visualization && currentVisualStep && (
          <Card interactive={false} className="mb-6">
            <div className="p-5">
              <div className="flex items-center justify-between gap-3">
                <div>
                  <div className="flex items-center gap-2 text-[10px] font-mono uppercase tracking-[0.24em] text-brand-muted"><BarChart3 size={13} /> Deterministic visual trace</div>
                  <h2 className="mt-1 text-lg font-bold text-text-primary">{visualization.algorithm}</h2>
                  <p className="mt-1 text-xs text-text-muted">
                    Bound to released question {text(visualizationBinding.question_id, "unknown")} · {text(visualizationBinding.content_version, "version unavailable")}
                  </p>
                </div>
                <span className="text-xs text-text-muted">Step {visualStep + 1} of {visualization.steps.length}</span>
              </div>
              <pre className="mt-4 max-h-64 overflow-auto rounded-xl border border-brand-primary/10 bg-brand-bg p-4 text-xs text-text-primary whitespace-pre-wrap">{JSON.stringify(currentVisualStep, null, 2)}</pre>
              <div className="mt-3 flex items-center justify-between">
               <span className="text-[10px] text-text-muted">
                 {visualization.provenance.execution_verified ? "Execution verified" : "Deterministic trace"}
                 {text(observedFailure.error_type) ? ` · observed ${text(observedFailure.error_type)}` : ""}
               </span>
                <div className="flex gap-2">
                  <button type="button" className="rounded-lg border border-brand-primary/10 p-2 text-brand-muted disabled:opacity-40" disabled={visualStep === 0} onClick={() => setVisualStep((step) => Math.max(0, step - 1))} aria-label="Previous visual step"><ChevronLeft size={15} /></button>
                  <button type="button" className="rounded-lg border border-brand-primary/10 p-2 text-brand-muted disabled:opacity-40" disabled={visualStep >= visualization.steps.length - 1} onClick={() => setVisualStep((step) => Math.min(visualization.steps.length - 1, step + 1))} aria-label="Next visual step"><ChevronRight size={15} /></button>
                </div>
              </div>
            </div>
          </Card>
        )}

        <Card interactive={false}>
          <div className="p-5">
            <div className="flex items-center justify-between gap-3 mb-4">
              <div>
                <div className="flex items-center gap-2 text-[10px] font-mono uppercase tracking-[0.24em] text-brand-muted"><BarChart3 size={13} /> Server evidence</div>
                <h2 className="mt-1 text-lg font-bold text-text-primary">Observed mistakes</h2>
              </div>
              <span className="text-xs text-text-muted">Last 30 days</span>
            </div>
            {analyticsLoading && <p role="status" className="py-6 text-center text-sm text-text-muted">Loading mistake evidence…</p>}
            {!analyticsLoading && !analyticsError && insufficientEvidence && (
              <div className="rounded-xl border border-amber-500/20 bg-amber-500/5 p-4" role="status">
                <div className="flex items-center gap-2 font-semibold text-amber-700"><AlertCircle size={16} /> Insufficient evidence</div>
                <p className="mt-2 text-sm text-text-muted">The server has not observed enough persisted attempts to label a mistake pattern. Keep practicing independently; unknown is not the same as weak.</p>
                <Link to="/question-bank" className="mt-3 inline-flex items-center text-sm font-medium text-brand-primary hover:underline">Continue practice <ArrowRight size={14} className="ml-1" /></Link>
              </div>
            )}
            {!analyticsLoading && !analyticsError && !insufficientEvidence && mistakes.length === 0 && (
              <div className="rounded-xl border border-brand-primary/10 bg-brand-bg p-4 text-center" role="status">
                <CheckCircle size={28} className="mx-auto mb-2 text-emerald-600" />
                <p className="text-sm font-semibold text-text-primary">No repeated mistake pattern is currently recorded.</p>
                <p className="mt-1 text-sm text-text-muted">The notebook will update from new server-persisted question attempts.</p>
              </div>
            )}
            {!analyticsLoading && mistakes.length > 0 && (
              <div className="space-y-3">
                {mistakes.map((mistake) => (
                  <div key={mistake.id} className="rounded-xl border border-brand-primary/10 p-4">
                    <div className="flex items-start justify-between gap-4">
                      <div>
                        <div className="text-[10px] font-mono uppercase tracking-[0.2em] text-brand-secondary">{mistake.kind === "misconception" ? "Repeated diagnosis" : "Difficult question"}</div>
                        <h3 className="mt-1 font-bold text-text-primary">{mistake.title}</h3>
                        <p className="mt-1 text-sm text-text-muted">{mistake.detail}</p>
                      </div>
                      <span className="shrink-0 text-xs text-brand-muted">Server observed</span>
                    </div>
                    {mistake.questionId && <Link to={`/question-bank?search=${encodeURIComponent(mistake.questionId)}`} className="mt-3 inline-flex items-center text-sm font-medium text-brand-primary hover:underline">Review question <ArrowRight size={14} className="ml-1" /></Link>}
                  </div>
                ))}
              </div>
            )}
            {!attemptId && mistakes.length > 0 && (
              <p className="mt-4 text-xs text-text-muted">Open a failed attempt from the practice flow with its server attempt ID to see the full diagnosis → repair → independent retest gate here.</p>
            )}
            {hasAttemptEvidence && !attemptId && <Link to="/question-bank" className="mt-3 inline-flex items-center text-sm font-medium text-brand-primary hover:underline">Return to practice <ArrowRight size={14} className="ml-1" /></Link>}
          </div>
        </Card>
      </div>
    </motion.div>
  );
}
