import { useEffect, useState, type ReactNode } from "react";
import {
  Activity,
  AlertCircle,
  ArrowRight,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  CircleHelp,
  Code2,
  Eye,
  FileCode2,
  Flag,
  GitBranch,
  Info,
  LockKeyhole,
  Pause,
  Play,
  RotateCcw,
  ShieldCheck,
  Sparkles,
  TimerReset,
  XCircle,
} from "lucide-react";
import { Link } from "react-router-dom";
import { Button } from "../../design-system/Button";
import { Card } from "../../design-system/Card";
import LeetCodeEditorPanel from "../leetcode/LeetCodeEditorPanel";
import QuestionExperienceStage, { getVisualizationEvidenceMode } from "./QuestionExperienceStage";
import type {
  QuestionIntelligenceResult,
  QuestionWorkspaceQuestion,
  QuestionWorkspaceSubmission,
} from "../../services/api/questionIntelligence";
import type { QuestionVisualizationManipulation, QuestionVisualizationResponse } from "../../services/api/questionVisualization";

type RecordValue = Record<string, unknown>;
type WorkspaceTab = "solve" | "visualize" | "ast" | "debug" | "submit";

export interface QuestionWorkspacePanelsProps {
  question: QuestionWorkspaceQuestion;
  questionId: string;
  isCodingQuestion: boolean;
  statement: string;
  constraints: string[];
  examples: RecordValue[];
  answer: string;
  setAnswer: (value: string) => void;
  submission: QuestionWorkspaceSubmission | null;
  submitting: boolean;
  onSubmitAnswer: () => void;
  onEditorResult: (result: QuestionWorkspaceSubmission) => void;
  hints: string[];
  hintLoading: boolean;
  hintError: string;
  requestHint: () => void;
  visualization: QuestionVisualizationResponse | null;
  visualizationLoading: boolean;
  visualizationError: string;
  visualStep: number;
  setVisualStep: (step: number) => void;
  isPlaying: boolean;
  setIsPlaying: (playing: boolean) => void;
  playbackSpeed: number;
  setPlaybackSpeed: (speed: number) => void;
  onManipulateVisualization?: (manipulation: QuestionVisualizationManipulation) => void;
  visualizationManipulationLoading?: boolean;
  traceQuestionId: string;
  traceVersion: string;
  analysis: QuestionIntelligenceResult | null;
  analysisLoading: boolean;
  analysisError: string;
  attemptId: string;
  retestHref: string | null;
  submissionError: string;
}

const asRecord = (value: unknown): RecordValue =>
  value && typeof value === "object" && !Array.isArray(value) ? (value as RecordValue) : {};

const asArray = (value: unknown): unknown[] => (Array.isArray(value) ? value : []);

const text = (value: unknown, fallback = "") =>
  typeof value === "string" && value.trim() ? value.trim() : fallback;

const numberValue = (value: unknown, fallback = 0) =>
  typeof value === "number" && Number.isFinite(value) ? value : fallback;

const renderValue = (value: unknown): string => {
  if (value === null) return "NULL";
  if (typeof value === "string") return value;
  if (typeof value === "number" || typeof value === "boolean") return String(value);
  try {
    return JSON.stringify(value);
  } catch {
    return "Unavailable";
  }
};

const isSensitiveKey = (value: unknown) =>
  /^(answer|expected|solution|hidden|private|test(?:_case)?|correct_answer)$/i.test(String(value));

const humanize = (value: string) =>
  value
    .replace(/^[a-z]+\./i, "")
    .replace(/[_.-]+/g, " ")
    .replace(/\b\w/g, (character) => character.toUpperCase());

function PanelHeader({ eyebrow, title, description, icon }: { eyebrow: string; title: string; description: string; icon: ReactNode }) {
  return (
    <div className="mb-5 flex items-start gap-3">
      <div className="mt-0.5 rounded-xl border border-primary/20 bg-primary/10 p-2 text-primary">{icon}</div>
      <div className="min-w-0">
        <div className="text-[10px] font-bold uppercase tracking-[0.18em] text-primary">{eyebrow}</div>
        <h2 className="mt-1 text-xl font-bold text-text">{title}</h2>
        <p className="mt-1 max-w-2xl text-sm leading-6 text-text-muted">{description}</p>
      </div>
    </div>
  );
}

function EvidenceBoundary({ visualization }: { visualization: QuestionVisualizationResponse }) {
  const traceKind = text(visualization.provenance.trace_kind, "conceptual trace");
  const evidenceMode = getVisualizationEvidenceMode(visualization);
  const label = evidenceMode === "runtime"
    ? "Runtime-verified evidence"
    : evidenceMode === "conceptual"
      ? "Conceptual teaching model"
      : "Static deterministic trace";

  return (
    <div className={`question-visual-evidence question-visual-evidence-${evidenceMode} flex items-start gap-2 rounded-xl px-3 py-2.5 text-xs leading-5`} role="note">
      <Info size={15} className="question-visual-evidence-icon mt-0.5 shrink-0" />
      <span><strong className="text-text">{label}.</strong>{" "}{evidenceMode === "runtime" ? `Recorded by the server · ${humanize(traceKind)}.` : `Server-provided learning evidence · ${humanize(traceKind)}. This is not execution of your code.`}</span>
    </div>
  );
}

function EmptyEvidence({ title, message, icon = <LockKeyhole size={17} /> }: { title: string; message: string; icon?: ReactNode }) {
  return (
    <div className="rounded-2xl border border-border bg-surface-hover p-5" role="status">
      <div className="flex items-start gap-3">
        <div className="mt-0.5 shrink-0 text-text-muted">{icon}</div>
        <div>
          <p className="font-semibold text-text">{title}</p>
          <p className="mt-1 text-sm leading-6 text-text-muted">{message}</p>
        </div>
      </div>
    </div>
  );
}

function ProblemBrief({ statement, constraints, examples }: Pick<QuestionWorkspacePanelsProps, "statement" | "constraints" | "examples">) {
  return (
    <div className="space-y-6">
      {statement ? <p className="whitespace-pre-wrap text-[15px] leading-7 text-text">{statement}</p> : <EmptyEvidence title="Statement unavailable" message="This released question has no visible statement, so it is not presented as solvable." />}
      {constraints.length > 0 && (
        <section aria-labelledby="workspace-constraints">
          <h3 id="workspace-constraints" className="mb-2 text-xs font-bold uppercase tracking-[0.16em] text-text-muted">Constraints</h3>
          <ul className="space-y-2">{constraints.map((constraint, index) => <li key={`${constraint}-${index}`} className="flex gap-2 text-sm leading-6 text-text-muted"><span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-primary" />{constraint}</li>)}</ul>
        </section>
      )}
      {examples.length > 0 && (
        <section aria-labelledby="workspace-examples">
          <h3 id="workspace-examples" className="mb-2 text-xs font-bold uppercase tracking-[0.16em] text-text-muted">Visible examples</h3>
          <div className="space-y-3">
            {examples.map((example, index) => (
              <div key={index} className="rounded-2xl border border-border bg-surface-hover p-4">
                <div className="grid gap-4 sm:grid-cols-2">
                  <div><div className="text-[10px] font-mono uppercase tracking-[0.14em] text-text-muted">Input</div><pre className="mt-1 whitespace-pre-wrap font-mono text-sm text-text">{renderValue(example.input)}</pre></div>
                  <div><div className="text-[10px] font-mono uppercase tracking-[0.14em] text-text-muted">Expected output</div><pre className="mt-1 whitespace-pre-wrap font-mono text-sm text-text">{renderValue(example.output)}</pre></div>
                </div>
                {text(example.explanation) && <p className="mt-3 border-t border-border pt-3 text-xs leading-5 text-text-muted">{text(example.explanation)}</p>}
              </div>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}

function VisualQuestionContext({ statement, constraints, examples }: Pick<QuestionWorkspacePanelsProps, "statement" | "constraints" | "examples">) {
  return (
    <section className="question-visual-context" aria-labelledby="question-visual-context-title">
      <div className="flex items-start gap-3">
        <div className="question-visual-context-mark" aria-hidden="true"><Code2 size={17} /></div>
        <div className="min-w-0 flex-1">
          <div className="text-[10px] font-bold uppercase tracking-[0.18em] text-primary">Question anchor</div>
          <h3 id="question-visual-context-title" className="mt-1 text-base font-bold text-text">Keep the prompt in view while you trace</h3>
          <p className="mt-2 whitespace-pre-wrap text-sm leading-6 text-text">{statement || "The released question statement is unavailable."}</p>
        </div>
      </div>
      {(constraints.length > 0 || examples.length > 0) && (
        <div className="question-visual-context-footer">
          {constraints.length > 0 && <span><strong>Constraints:</strong> {constraints.length} visible</span>}
          {examples.length > 0 && <span><strong>Examples:</strong> {examples.length} visible in Solve / Run</span>}
        </div>
      )}
    </section>
  );
}

function VisualizePanel({
  visualization,
  visualizationLoading,
  visualizationError,
  visualStep,
  setVisualStep,
  isPlaying,
  setIsPlaying,
  playbackSpeed,
  setPlaybackSpeed,
  traceQuestionId,
  traceVersion,
  statement,
  constraints,
  examples,
  onManipulateVisualization,
  visualizationManipulationLoading,
}: Pick<QuestionWorkspacePanelsProps, "visualization" | "visualizationLoading" | "visualizationError" | "visualStep" | "setVisualStep" | "isPlaying" | "setIsPlaying" | "playbackSpeed" | "setPlaybackSpeed" | "traceQuestionId" | "traceVersion" | "statement" | "constraints" | "examples" | "onManipulateVisualization" | "visualizationManipulationLoading">) {
  const currentStep = visualization?.steps[visualStep] || null;
  const stepCount = visualization?.steps.length || 0;

  return (
    <Card>
      <PanelHeader eyebrow="Visualize" title="See the concept, then predict the next move" description="Every frame is bound to this question. Runtime, static, and conceptual evidence are labeled separately." icon={<Eye size={18} />} />
      {visualizationLoading && <div className="rounded-2xl border border-border bg-surface-hover p-5 text-sm text-text-muted" role="status">Loading the question-bound visual evidence…</div>}
      {!visualizationLoading && visualization && currentStep && (
        <div className="space-y-4">
          <VisualQuestionContext statement={statement} constraints={constraints} examples={examples} />
          <EvidenceBoundary visualization={visualization} />
          <VisualManipulationTray visualization={visualization} onApply={onManipulateVisualization} loading={visualizationManipulationLoading === true} />
          <div className="rounded-2xl border border-border bg-surface-hover p-4 sm:p-5">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div><div className="text-xs font-mono uppercase tracking-[0.16em] text-text-muted">{text(currentStep.action, text(currentStep.event, "Trace step"))}</div><p className="mt-1 text-sm text-text">Question {traceQuestionId} · {traceVersion}</p></div>
              <span className="question-visual-step-status text-xs font-semibold tabular-nums text-text-muted" role="status" aria-live="polite">Step {visualStep + 1} of {stepCount}</span>
            </div>
            <div className="mt-5"><QuestionExperienceStage visualization={visualization} step={asRecord(currentStep)} stepIndex={visualStep} questionContext={statement} /></div>
            <div className="question-visual-timeline mt-4 rounded-xl border border-border bg-surface p-3" aria-label="Visual step timeline">
              <div className="mb-2 flex items-center justify-between gap-3 text-[10px] font-bold uppercase tracking-[0.14em] text-text-muted">
                <span>Trace timeline</span>
                <span>{stepCount} deterministic stages</span>
              </div>
              <div className="question-visual-progress" role="progressbar" aria-label="Visual trace progress" aria-valuemin={1} aria-valuemax={stepCount} aria-valuenow={visualStep + 1} aria-valuetext={`Step ${visualStep + 1} of ${stepCount}`}><span style={{ width: `${((visualStep + 1) / stepCount) * 100}%` }} /></div>
              <ol className="question-visual-timeline-list flex gap-1.5 overflow-x-auto pb-1" aria-label="Trace steps">
                {Array.from({ length: stepCount }, (_, index) => {
                  const step = asRecord(visualization.steps[index]);
                  const label = text(step.action, text(step.event, text(step.kind, `Step ${index + 1}`)));
                  return (
                    <li key={`visual-step-${index}`} className="min-w-[7.5rem]">
                      <button
                        type="button"
                        aria-label={`Go to visual step ${index + 1}: ${label}`}
                        aria-current={visualStep === index ? "step" : undefined}
                        onClick={() => { setIsPlaying(false); setVisualStep(index); }}
                        className={`question-visual-timeline-step w-full rounded-lg border px-2.5 py-2 text-left transition-colors ${visualStep === index ? "question-visual-timeline-step-active border-primary bg-primary/10 text-text shadow-sm" : "border-border bg-surface-hover text-text-muted hover:border-primary/40 hover:text-text"}`}
                      >
                        <span className="block text-[10px] font-mono font-bold tabular-nums">{String(index + 1).padStart(2, "0")}</span>
                        <span className="mt-1 block truncate text-xs font-semibold">{label}</span>
                      </button>
                    </li>
                  );
                })}
              </ol>
            </div>
            <div className="question-visual-controls mt-5 flex flex-col gap-3 border-t border-border pt-4 sm:flex-row sm:items-center sm:justify-between">
              <span className="text-xs text-text-muted">Only state returned by the selected evidence source is displayed.</span>
              <div className="flex flex-wrap items-center gap-2" aria-label="Visual trace playback controls">
                <label className="text-xs font-semibold text-text-muted" htmlFor="trace-speed">Speed</label>
                <select id="trace-speed" value={playbackSpeed} onChange={(event) => setPlaybackSpeed(Number(event.target.value))} aria-describedby="trace-speed-help" className="question-visual-speed rounded-lg border border-border bg-surface px-2 py-2 text-xs text-text"><option value="0.5">0.5×</option><option value="1">1×</option><option value="1.5">1.5×</option><option value="2">2×</option></select>
                <span id="trace-speed-help" className="sr-only">Playback speed for the visual trace.</span>
                <button type="button" aria-label={isPlaying ? "Pause visual trace" : "Play visual trace"} aria-pressed={isPlaying} onClick={() => setIsPlaying(!isPlaying)} disabled={stepCount < 2} className="question-visual-control rounded-lg border border-border p-2.5 text-text-muted transition-colors hover:border-primary hover:text-primary disabled:opacity-40">{isPlaying ? <Pause size={15} aria-hidden="true" /> : <Play size={15} aria-hidden="true" />}</button>
                <button type="button" aria-label="Replay visual trace" onClick={() => { setIsPlaying(false); setVisualStep(0); }} disabled={stepCount < 1} className="question-visual-control rounded-lg border border-border p-2.5 text-text-muted transition-colors hover:border-primary hover:text-primary disabled:opacity-40"><RotateCcw size={15} aria-hidden="true" /></button>
                <button type="button" aria-label="Previous visual step" onClick={() => { setIsPlaying(false); setVisualStep(Math.max(0, visualStep - 1)); }} disabled={visualStep === 0} className="question-visual-control rounded-lg border border-border p-2.5 text-text-muted transition-colors hover:border-primary hover:text-primary disabled:opacity-40"><ChevronLeft size={15} aria-hidden="true" /></button>
                <button type="button" aria-label="Next visual step" onClick={() => { setIsPlaying(false); setVisualStep(Math.min(stepCount - 1, visualStep + 1)); }} disabled={visualStep >= stepCount - 1} className="question-visual-control rounded-lg border border-border p-2.5 text-text-muted transition-colors hover:border-primary hover:text-primary disabled:opacity-40"><ChevronRight size={15} aria-hidden="true" /></button>
              </div>
            </div>
          </div>
        </div>
      )}
      {!visualizationLoading && !visualization && <EmptyEvidence title="Visual evidence is unavailable" message={visualizationError || "The server did not bind a released question to an evidence source. Nothing was invented for display."} icon={<Eye size={17} />} />}
    </Card>
  );
}

function VisualManipulationTray({
  visualization,
  onApply,
  loading,
}: {
  visualization: QuestionVisualizationResponse;
  onApply?: (manipulation: QuestionVisualizationManipulation) => void;
  loading: boolean;
}) {
  const runtime = getVisualizationEvidenceMode(visualization) === "runtime";
  const inputs = asRecord(visualization.inputs);
  const supportsArray = Array.isArray(inputs.array) && inputs.array.every((value) => Number.isInteger(value));
  const supportsTarget = typeof inputs.target === "number" && Number.isInteger(inputs.target);
  const supportsK = typeof inputs.k === "number" && Number.isInteger(inputs.k);
  const [arrayText, setArrayText] = useState(() => supportsArray ? (inputs.array as number[]).join(", ") : "");
  const [target, setTarget] = useState(() => supportsTarget ? String(inputs.target) : "");
  const [k, setK] = useState(() => supportsK ? String(inputs.k) : "");
  const [error, setError] = useState("");

  useEffect(() => {
    setArrayText(supportsArray ? (inputs.array as number[]).join(", ") : "");
    setTarget(supportsTarget ? String(inputs.target) : "");
    setK(supportsK ? String(inputs.k) : "");
    setError("");
  }, [visualization.canonical_topic, visualization.inputs, supportsArray, supportsTarget, supportsK]);

  if (!runtime || !onApply || (!supportsArray && !supportsTarget && !supportsK)) return null;

  const apply = () => {
    const manipulation: QuestionVisualizationManipulation = {};
    if (supportsArray) {
      const values = arrayText.split(/[\s,]+/).filter(Boolean).map(Number);
      if (values.length < 1 || values.length > 32 || values.some((value) => !Number.isInteger(value))) {
        setError("Use 1–32 comma-separated integers.");
        return;
      }
      manipulation.array = values;
    }
    if (supportsTarget) {
      const value = Number(target);
      if (!Number.isInteger(value)) { setError("Target must be an integer."); return; }
      manipulation.target = value;
    }
    if (supportsK) {
      const value = Number(k);
      if (!Number.isInteger(value) || value < 1 || value > 32) { setError("Window size must be an integer from 1 to 32."); return; }
      manipulation.k = value;
    }
    setError("");
    onApply(manipulation);
  };

  return (
    <div className="rounded-2xl border border-primary/20 bg-primary/5 p-4" aria-label="Visible input manipulation">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <div className="text-[10px] font-bold uppercase tracking-[0.16em] text-primary">Explore the visible input</div>
          <p className="mt-1 text-sm leading-5 text-text-muted">Change released inputs and replay the same deterministic engine. Grading and hidden tests are untouched.</p>
        </div>
        <span className="rounded-full border border-primary/20 bg-surface px-2.5 py-1 text-[10px] font-semibold uppercase tracking-[0.12em] text-primary">Safe replay</span>
      </div>
      <div className="mt-3 grid gap-3 sm:grid-cols-[minmax(0,1fr)_8rem_8rem_auto] sm:items-end">
        {supportsArray && <label className="text-xs font-semibold text-text-muted sm:col-span-1">Array<input value={arrayText} onChange={(event) => setArrayText(event.target.value)} className="mt-1 w-full rounded-lg border border-border bg-surface px-3 py-2 font-mono text-xs text-text outline-none focus:border-primary focus:ring-2 focus:ring-primary/20" aria-label="Visible array values" /></label>}
        {supportsTarget && <label className="text-xs font-semibold text-text-muted">Target<input value={target} onChange={(event) => setTarget(event.target.value)} inputMode="numeric" className="mt-1 w-full rounded-lg border border-border bg-surface px-3 py-2 font-mono text-xs text-text outline-none focus:border-primary focus:ring-2 focus:ring-primary/20" aria-label="Visible target" /></label>}
        {supportsK && <label className="text-xs font-semibold text-text-muted">Window k<input value={k} onChange={(event) => setK(event.target.value)} inputMode="numeric" className="mt-1 w-full rounded-lg border border-border bg-surface px-3 py-2 font-mono text-xs text-text outline-none focus:border-primary focus:ring-2 focus:ring-primary/20" aria-label="Visible window size" /></label>}
        <Button size="sm" loading={loading} onClick={apply}>Replay input</Button>
      </div>
      {error && <p className="mt-2 text-xs font-semibold text-subject-boss" role="alert">{error}</p>}
    </div>
  );
}

function SourceDiagnostics({ submission }: { submission: QuestionWorkspaceSubmission | null }) {
  const diagnostic = asRecord(submission?.diagnostic);
  const fields = ["compile_error", "stderr", "error", "message", "error_type", "source_line", "line", "column"]
    .map((key) => [key, submission?.[key] ?? diagnostic[key]] as const)
    .filter(([, value]) => value !== undefined && value !== null && String(value).trim());

  if (fields.length === 0) {
    return <EmptyEvidence title="No source diagnostic yet" message="Run or submit the current source. Line and column details appear only when the server returns them." icon={<FileCode2 size={17} />} />;
  }

  return (
    <div className="rounded-2xl border border-subject-boss/20 bg-subject-boss/10 p-4" role="status">
      <div className="flex items-center gap-2 font-semibold text-text"><AlertCircle size={17} className="text-subject-boss" /> Source-linked diagnostic</div>
      <p className="mt-1 text-xs leading-5 text-text-muted">Returned by the compiler or grader; this workspace does not infer a failing line.</p>
      <dl className="mt-3 grid gap-2 sm:grid-cols-2">
        {fields.map(([key, value]) => <div key={key} className="rounded-xl border border-subject-boss/15 bg-surface/60 p-3"><dt className="text-[10px] font-mono uppercase tracking-[0.14em] text-text-muted">{key.replace(/_/g, " ")}</dt><dd className="mt-1 whitespace-pre-wrap break-words font-mono text-xs leading-5 text-text">{renderValue(value)}</dd></div>)}
      </dl>
    </div>
  );
}

function AstPanel({ submission }: { submission: QuestionWorkspaceSubmission | null }) {
  const diagnostic = asRecord(submission?.diagnostic);
  const landmarks = asArray(diagnostic.landmarks).filter((landmark) => !isSensitiveKey(asRecord(landmark).key));
  return (
    <Card>
      <PanelHeader eyebrow="AST" title="Inspect source landmarks" description="Static inspection is separate from runtime execution. The server may return landmarks, but the workspace never fabricates an AST or values." icon={<GitBranch size={18} />} />
      {landmarks.length > 0 ? (
        <div className="space-y-2">{landmarks.map((landmark, index) => { const item = asRecord(landmark); return <div key={index} className="rounded-xl border border-border bg-surface-hover p-3"><div className="flex items-center justify-between gap-3"><span className="text-sm font-semibold text-text">{text(item.kind, "Source landmark")}</span>{item.line !== undefined && <span className="font-mono text-xs text-text-muted">line {renderValue(item.line)}</span>}</div>{text(item.message) && <p className="mt-1 text-sm leading-5 text-text-muted">{text(item.message)}</p>}</div>; })}</div>
      ) : (
        <EmptyEvidence title="Static source inspection is waiting" message="Use Run or Submit in the editor. AST landmarks will appear here only when the existing source-analysis service returns them." icon={<GitBranch size={17} />} />
      )}
      <div className="mt-4 rounded-xl border border-primary/15 bg-primary/5 px-3 py-2.5 text-xs leading-5 text-text-muted"><Info size={14} className="mr-2 inline text-primary" />AST evidence is diagnostic context, never grading evidence and never a replacement for a server result.</div>
    </Card>
  );
}

function RepairPanel({ analysis, analysisLoading, analysisError, attemptId, retestHref }: Pick<QuestionWorkspacePanelsProps, "analysis" | "analysisLoading" | "analysisError" | "attemptId" | "retestHref">) {
  const diagnosis = asRecord(analysis?.diagnosis);
  const repair = asRecord(analysis?.repair);
  const repairPlan = asRecord(repair.plan);
  const repairSteps = asArray(repairPlan.steps).map(asRecord);
  const retest = asRecord(analysis?.retest);
  const subject = text(diagnosis.subject, "the observed skill");

  return (
    <Card>
      <PanelHeader eyebrow="Debug" title="Understand the miss and repair it" description="Diagnosis is account-scoped and evidence-gated. A wrong answer is not converted into a misconception on the client." icon={<RotateCcw size={18} />} />
      {analysisLoading && <p className="text-sm text-text-muted" role="status">Loading persisted diagnosis, repair, and retest state…</p>}
      {!analysisLoading && analysisError && <div className="rounded-xl border border-subject-boss/20 bg-subject-boss/10 p-4 text-sm text-subject-boss" role="alert">{analysisError}</div>}
      {!analysisLoading && !analysis && <EmptyEvidence title="Diagnosis is locked" message={attemptId ? "No diagnosis is available for this attempt yet." : "Submit a server-recorded attempt to unlock diagnosis. Unfinished text is not treated as evidence."} />}
      {!analysisLoading && analysis?.status === "insufficient_evidence" && <StatusBlock tone="sand" icon={<CircleHelp size={17} />} title="Insufficient evidence" message={text(analysis.reason, "The persisted attempt did not meet the evidence gate for deterministic diagnosis.")} />}
      {!analysisLoading && analysis?.status === "not_found" && <EmptyEvidence title="Attempt unavailable" message="This attempt is not available for your account. No diagnosis or private question evidence was loaded." />}
      {!analysisLoading && analysis?.status === "not_incorrect" && <StatusBlock tone="mint" icon={<CheckCircle2 size={17} />} title="Server marked this attempt correct" message="No repair was created. Mastery, revision, and readiness remain server-owned and are shown below when returned." />}
      {!analysisLoading && analysis?.status === "repair_pending" && (
        <div className="space-y-4">
          <div className="rounded-2xl border border-border bg-surface-hover p-4">
            <div className="text-[10px] font-mono uppercase tracking-[0.16em] text-primary">Observed misconception</div>
            <h3 className="mt-1 text-lg font-bold text-text">{text(asRecord(asArray(diagnosis.misconceptions)[0]).name, humanize(subject))}</h3>
            <p className="mt-2 text-sm leading-6 text-text-muted">{text(diagnosis.reason, "Derived from persisted failure evidence selected by the server.")}</p>
            {asArray(diagnosis.codes).length > 0 && <div className="mt-3 flex flex-wrap gap-2">{asArray(diagnosis.codes).map((code) => <span key={String(code)} className="rounded-full border border-border bg-surface px-2 py-1 text-[10px] font-mono text-text-muted">{String(code)}</span>)}</div>}
          </div>
          <div className="rounded-2xl border border-border bg-surface-hover p-4">
            <div className="flex items-center gap-2 font-semibold text-text"><Sparkles size={16} className="text-primary" /> Targeted repair mission</div>
            {repairSteps.length > 0 ? <ol className="mt-3 space-y-3">{repairSteps.map((step, index) => <li key={`${text(step.title, String(index))}-${index}`} className="flex gap-3"><span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-primary text-xs font-bold text-primary-text">{numberValue(step.step, index + 1)}</span><div><div className="text-sm font-semibold text-text">{text(step.title, "Repair step")}</div><p className="mt-1 text-sm leading-6 text-text-muted">{text(step.description, "Follow the server-selected repair activity.")}</p></div></li>)}</ol> : <p className="mt-2 text-sm text-text-muted">The server has an open repair mission but did not return step details.</p>}
          </div>
          <div className="rounded-2xl border border-primary/20 bg-primary/5 p-4">
            <div className="flex items-center gap-2 font-semibold text-text"><TimerReset size={16} className="text-primary" /> Independent retest gate</div>
            <p className="mt-2 text-sm leading-6 text-text-muted">Mastery stays gated until a fresh released question is completed independently.</p>
            <div className="mt-3 flex flex-wrap items-center gap-3">{retestHref ? <Link to={retestHref} className="inline-flex items-center gap-2 rounded-xl bg-primary px-4 py-2.5 text-sm font-semibold text-primary-text shadow-primary hover:bg-primary-dark">Start independent retest <ArrowRight size={15} /></Link> : <span className="text-sm font-semibold text-subject-boss">Retest unavailable until the server verifies a fresh question.</span>}<span className="text-xs text-text-muted">Status: {text(retest.status, "unknown")}</span></div>
          </div>
        </div>
      )}
      {analysis && <OutcomeStates analysis={analysis} />}
    </Card>
  );
}

function StatusBlock({ tone, icon, title, message }: { tone: "sand" | "mint" | "boss"; icon: ReactNode; title: string; message: string }) {
  const classes = tone === "mint" ? "border-subject-verbal/20 bg-subject-verbal/10 text-subject-verbal" : tone === "boss" ? "border-subject-boss/20 bg-subject-boss/10 text-subject-boss" : "border-subject-aptitude/20 bg-subject-aptitude/10 text-subject-aptitude";
  return <div className={`rounded-2xl border p-4 ${classes}`} role="status"><div className="flex items-center gap-2 font-semibold">{icon}{title}</div><p className="mt-2 text-sm leading-6 text-text-muted">{message}</p></div>;
}

function OutcomeStates({ analysis }: { analysis: QuestionIntelligenceResult }) {
  const states = [
    ["Mastery", analysis.mastery],
    ["Revision", analysis.srs],
    ["Readiness", analysis.readiness],
  ] as const;
  const present = states.filter(([, value]) => Object.keys(asRecord(value)).length > 0);
  if (present.length === 0) return null;
  return <div className="mt-4 grid gap-3 sm:grid-cols-3">{present.map(([label, value]) => { const state = asRecord(value); return <div key={label} className="rounded-xl border border-border bg-surface-hover p-3"><div className="text-[10px] font-bold uppercase tracking-[0.14em] text-text-muted">{label}</div><div className="mt-1 text-sm font-semibold text-text">{text(state.status, text(state.state, "Server state returned"))}</div>{text(state.next_review_at, text(state.due_at)) && <div className="mt-1 text-xs text-text-muted">Next review: {text(state.next_review_at, text(state.due_at))}</div>}{typeof state.score === "number" && <div className="mt-1 text-xs text-text-muted">Score: {state.score}</div>}</div>; })}</div>;
}

function SubmissionPanel({ submission, submissionError, onSubmitAnswer, submitting, isCodingQuestion }: Pick<QuestionWorkspacePanelsProps, "submission" | "submissionError" | "onSubmitAnswer" | "submitting" | "isCodingQuestion">) {
  const passed = submission?.passed === true;
  const failed = submission?.passed === false;
  return (
    <Card>
      <PanelHeader eyebrow="Submit" title="Commit an evidence-backed attempt" description="Visible samples are for practice. Submit sends the current answer to the authoritative grader; private tests and answer keys stay server-side." icon={<Flag size={18} />} />
      {submissionError && <div className="mb-4 rounded-xl border border-subject-boss/20 bg-subject-boss/10 p-3 text-sm text-subject-boss" role="alert">{submissionError}</div>}
      {submission ? (
        <div className="space-y-4">
          <StatusBlock tone={passed ? "mint" : failed ? "boss" : "sand"} icon={passed ? <CheckCircle2 size={17} /> : failed ? <XCircle size={17} /> : <Info size={17} />} title={passed ? "Server accepted this attempt" : failed ? "Server marked this attempt incorrect" : "Server recorded the attempt"} message={text(submission.feedback, passed ? "The authoritative grader accepted this response." : failed ? "Use Debug to inspect the persisted diagnosis and repair state." : "The server has recorded the attempt; the final assessment state is not available yet.")} />
          {typeof submission.score === "number" && <div className="rounded-xl border border-border bg-surface-hover p-3 text-sm text-text">Server score <strong className="ml-1">{submission.score}</strong></div>}
          <Link to="/question-bank" className="inline-flex items-center gap-2 rounded-xl border border-border px-3 py-2 text-sm font-semibold text-text transition-colors hover:border-primary hover:text-primary">Choose another released question <ArrowRight size={14} /></Link>
        </div>
      ) : (
        <div className="space-y-4">
          <div className="rounded-xl border border-border bg-surface-hover p-4 text-sm leading-6 text-text-muted"><ShieldCheck size={16} className="mr-2 inline text-subject-verbal" />{isCodingQuestion ? "Use Submit in the editor to create the authoritative assessment record." : "Return to Solve, finish your response, then submit it for server grading."}</div>
          {!isCodingQuestion && <Button fullWidth size="lg" loading={submitting} onClick={onSubmitAnswer} rightIcon={<ArrowRight size={17} />}>Submit answer</Button>}
        </div>
      )}
    </Card>
  );
}

function HintRail({ hints, hintLoading, hintError, requestHint }: Pick<QuestionWorkspacePanelsProps, "hints" | "hintLoading" | "hintError" | "requestHint">) {
  return <Card tone="coding"><div className="flex items-start justify-between gap-3"><div><div className="flex items-center gap-2 text-xs font-bold uppercase tracking-[0.16em] text-subject-coding"><CircleHelp size={15} /> Progressive help</div><h2 className="mt-1 text-lg font-bold text-text">One hint at a time</h2></div><span className="text-xs font-semibold text-text-muted">{hints.length} / 3</span></div><p className="mt-2 text-sm leading-6 text-text-muted">Hints guide the next decision without revealing the answer key.</p>{hints.length > 0 && <div className="mt-4 space-y-2">{hints.map((hint, index) => <div key={`${hint}-${index}`} className="rounded-xl border border-subject-coding/20 bg-surface p-3 text-sm leading-6 text-text"><span className="mr-2 font-mono text-[10px] uppercase tracking-[0.14em] text-subject-coding">Hint {index + 1}</span>{hint}</div>)}</div>}{hintError && <p className="mt-3 text-sm text-subject-boss" role="alert">{hintError}</p>}<Button className="mt-4" variant="ocean" size="md" fullWidth loading={hintLoading} disabled={hints.length >= 3} onClick={requestHint} leftIcon={<Sparkles size={16} />}>{hints.length >= 3 ? "All hints shown" : `Reveal hint ${hints.length + 1}`}</Button></Card>;
}

function StateRail({ analysis, attemptId }: Pick<QuestionWorkspacePanelsProps, "analysis" | "attemptId">) {
  const status = analysis?.status || (attemptId ? "attempt recorded" : "not started");
  return <Card pad="sm" className="bg-surface-hover"><div className="flex items-start gap-3"><Activity size={17} className="mt-0.5 shrink-0 text-primary" /><div><p className="text-sm font-semibold text-text">Learning state</p><p className="mt-1 text-xs leading-5 text-text-muted">{attemptId ? `Server status: ${status.replace(/_/g, " ")}` : "No attempt has been recorded yet."}</p><div className="mt-3 flex flex-wrap gap-1.5"><span className="rounded-full border border-border bg-surface px-2 py-1 text-[10px] text-text-muted">Answer private</span><span className="rounded-full border border-border bg-surface px-2 py-1 text-[10px] text-text-muted">Grading server-owned</span></div></div></div></Card>;
}

const TABS: Array<{ id: WorkspaceTab; label: string; icon: ReactNode }> = [
  { id: "solve", label: "Solve / Run", icon: <Code2 size={15} /> },
  { id: "visualize", label: "Visualize", icon: <Eye size={15} /> },
  { id: "ast", label: "AST", icon: <GitBranch size={15} /> },
  { id: "debug", label: "Debug", icon: <RotateCcw size={15} /> },
  { id: "submit", label: "Submit", icon: <Flag size={15} /> },
];

export default function QuestionWorkspacePanels(props: QuestionWorkspacePanelsProps) {
  const [activeTab, setActiveTab] = useState<WorkspaceTab>("solve");
  const { question, questionId, isCodingQuestion, statement, constraints, examples, answer, setAnswer, submission, submitting, onSubmitAnswer, onEditorResult, hints, hintLoading, hintError, requestHint, analysis, attemptId } = props;

  return (
    <section aria-label="Question-solving experience" className="space-y-5">
      <div className="rounded-2xl border border-border bg-surface/95 p-2 shadow-card sm:p-3">
        <div className="flex gap-1 overflow-x-auto" role="tablist" aria-label="Question workflow">
          {TABS.map((tab) => <button key={tab.id} type="button" role="tab" aria-selected={activeTab === tab.id} onClick={() => setActiveTab(tab.id)} className={`inline-flex min-w-max items-center gap-2 rounded-xl px-3 py-2.5 text-xs font-bold transition-colors sm:flex-1 sm:justify-center sm:px-4 ${activeTab === tab.id ? "bg-primary text-primary-text shadow-primary" : "text-text-muted hover:bg-surface-hover hover:text-text"}`}>{tab.icon}{tab.label}</button>)}
        </div>
        <div className="mt-3 flex items-center gap-2 px-2 text-[10px] font-semibold uppercase tracking-[0.14em] text-text-muted sm:px-3"><span className="h-px flex-1 bg-border" /><span>{activeTab === "solve" ? "Build your reasoning" : activeTab === "visualize" ? "Predict from evidence" : activeTab === "ast" ? "Inspect source" : activeTab === "debug" ? "Repair the misconception" : "Commit the attempt"}</span><span className="h-px flex-1 bg-border" /></div>
      </div>

      <div className="grid items-start gap-5 xl:grid-cols-[minmax(0,1fr)_320px]">
        <div className="min-w-0">
          {activeTab === "solve" && (
            <div className="space-y-5">
              <Card><PanelHeader eyebrow="Solve" title="Read the problem before touching the editor" description="Use only the released statement and visible examples. The assessment key stays server-side." icon={<Code2 size={18} />} /><ProblemBrief statement={statement} constraints={constraints} examples={examples} /></Card>
              <Card tone={isCodingQuestion ? "coding" : "default"}>
                <div className="mb-4 flex flex-wrap items-start justify-between gap-3"><div><div className="text-[10px] font-bold uppercase tracking-[0.18em] text-primary">{isCodingQuestion ? "Solve / Run" : "Solve"}</div><h2 className="mt-1 text-xl font-bold text-text">{isCodingQuestion ? "Build, run visible samples, then submit" : "Write your response"}</h2></div><span className="inline-flex items-center gap-1.5 text-xs text-text-muted"><LockKeyhole size={14} /> Private tests stay hidden</span></div>
                {isCodingQuestion ? <div className="overflow-hidden rounded-2xl border border-border"><LeetCodeEditorPanel problemId={questionId} problem={question} onResult={onEditorResult} /></div> : <><textarea value={answer} onChange={(event) => setAnswer(event.target.value)} disabled={Boolean(submission)} placeholder="Write your answer here…" className="min-h-[220px] w-full resize-y rounded-2xl border border-border bg-surface-hover p-4 text-sm leading-6 text-text outline-none transition-colors placeholder:text-text-muted focus:border-primary focus:ring-2 focus:ring-primary/20" aria-label="Your answer" /><div className="mt-3 flex items-start gap-2 text-xs leading-5 text-text-muted"><LockKeyhole size={14} className="mt-0.5 shrink-0" /> The server grades the response; answer keys never render.</div></>}
              </Card>
            </div>
          )}
          {activeTab === "visualize" && <VisualizePanel {...props} />}
          {activeTab === "ast" && <AstPanel submission={submission} />}
          {activeTab === "debug" && <div className="space-y-5"><SourceDiagnostics submission={submission} /><RepairPanel {...props} /></div>}
          {activeTab === "submit" && <SubmissionPanel {...props} />}
        </div>
        <aside className="space-y-5 xl:sticky xl:top-5">
          <HintRail hints={hints} hintLoading={hintLoading} hintError={hintError} requestHint={requestHint} />
          <StateRail analysis={analysis} attemptId={attemptId} />
          {activeTab !== "submit" && <SubmissionPanel submission={submission} submissionError={props.submissionError} onSubmitAnswer={onSubmitAnswer} submitting={submitting} isCodingQuestion={isCodingQuestion} />}
        </aside>
      </div>
    </section>
  );
}
