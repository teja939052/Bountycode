import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  AlertTriangle,
  ArrowLeft,
  ChevronLeft,
  ChevronRight,
  CircleHelp,
  LockKeyhole,
  Pause,
  Play,
  Sparkles,
} from "lucide-react";
import api from "../services/api";
import useReducedMotion from "../hooks/useReducedMotion";
import ConceptSimulation from "../components/learning/ConceptSimulation";
import CodeSandbox from "../components/widgets/CodeSandbox";
import DecisionCard from "../components/widgets/DecisionCard";

type CandidateStep = {
  id: string;
  title: string;
  content?: string;
  instructional_intent?: string;
  widget_id?: string;
  simulation_engine_id?: string | null;
  simulation_parameters?: Record<string, unknown>;
  hints?: string[];
  assessment_ref?: string | null;
  scored?: boolean;
};

type CandidateLesson = {
  id: string;
  title: string;
  canonical_skill?: string;
  estimated_minutes?: number;
  steps: CandidateStep[];
  lesson_beats?: Array<{ id: string; label?: string; covered?: boolean }>;
  prerequisites?: string[];
  preview_only?: boolean;
  trust_status?: string;
  publication_status?: string;
};

const BEATS = ["Feel", "Discover", "Predict", "Build", "Break", "Transfer", "Return"];
const INTENT_BEAT: Record<string, number> = { feel: 0, discover: 1, predict: 2, construct: 3, debug: 4, transfer: 5, retrieve: 6 };

function NotebookVisual({
  params,
  step,
}: {
  params: Record<string, unknown>;
  step: CandidateStep;
}) {
  const reducedMotion = useReducedMotion();
  if (step.widget_id === "decision_card") {
    const rawOptions = Array.isArray(params.options) ? params.options : [];
    const options = rawOptions.filter((option): option is string | { id: string; text: string } =>
      typeof option === "string" || Boolean(option && typeof option === "object" && typeof option.id === "string" && typeof option.text === "string"));
    if (options.length < 2 || options.length !== rawOptions.length) return <p role="status">This decision needs valid authored options before it can be reviewed.</p>;
    return <DecisionCard question={String(params.question || params.prompt || step.content || step.title)} options={options} scored={false} formativeOnly />;
  }
  if (step.widget_id === "code_sandbox") {
    return <CodeSandbox
      starterCode={String(params.starter_code || "")}
      language={String(params.language || "python")}
      description={String(params.description || step.content || "Run this code to inspect its output.")}
      testCases={[]}
      scored={false}
    />;
  }
  return <ConceptSimulation params={params} widgetId={step.widget_id} engineId={step.simulation_engine_id} reducedMotion={reducedMotion} />;
}

export default function CandidateNotebook() {
  const { slug = "" } = useParams();
  const reducedMotion = useReducedMotion();
  const [lesson, setLesson] = useState<CandidateLesson | null>(null);
  const [stepIndex, setStepIndex] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [speed, setSpeed] = useState<1 | 1.5>(1);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let live = true;
    setLoading(true);
    setError("");
    setStepIndex(0);
    setPlaying(false);
    api.lessonRuntime.getCandidateContent(slug)
      .then((payload) => { if (live) setLesson(payload as CandidateLesson); })
      .catch((reason: any) => { if (live) setError(reason?.message || "Candidate preview is unavailable. Reviewer access is required."); })
      .finally(() => { if (live) setLoading(false); });
    return () => { live = false; };
  }, [slug]);

  const step = lesson?.steps[stepIndex];
  const progress = lesson?.steps.length ? Math.round(((stepIndex + 1) / lesson.steps.length) * 100) : 0;
  const beatIndex = useMemo(() => {
    const intent = String(step?.instructional_intent || "").toLowerCase();
    return INTENT_BEAT[intent] ?? 0;
  }, [step]);

  const advance = useCallback((direction: 1 | -1) => {
    setStepIndex((current) => Math.max(0, Math.min((lesson?.steps.length || 1) - 1, current + direction)));
  }, [lesson]);

  useEffect(() => {
    if (!playing || !lesson || lesson.steps.length < 2) return;
    const timer = window.setInterval(() => {
      setStepIndex((current) => {
        if (current >= lesson.steps.length - 1) { setPlaying(false); return current; }
        return current + 1;
      });
    }, reducedMotion ? 4500 : 2200 / speed);
    return () => window.clearInterval(timer);
  }, [playing, lesson, reducedMotion, speed]);

  if (loading) return <div className="mx-auto max-w-3xl px-4 py-16 text-center text-sm text-[#5e5146]">Opening the protected lesson notebook…</div>;
  if (error || !lesson || !step) return <div className="mx-auto max-w-2xl px-4 py-16"><div className="rounded-2xl border border-[#edc8a7] bg-[#fff8f0] p-6 text-center"><AlertTriangle className="mx-auto text-[#b34e12]" size={24} /><h1 className="mt-3 text-lg font-semibold text-[#252b32]">Candidate preview unavailable</h1><p className="mt-2 text-sm leading-6 text-[#6a5b4d]">{error || "This candidate could not be loaded."}</p><Link to="/academy" className="mt-4 inline-flex items-center gap-2 text-sm font-semibold text-[#b34e12]"><ArrowLeft size={14} /> Back to learning</Link></div></div>;

  const params = step.simulation_parameters || {};
  return (
    <main className="min-h-screen bg-[#faf8f4] px-3 py-5 text-[#252b32] sm:px-6 sm:py-8">
      <div className="mx-auto max-w-6xl">
        <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
          <Link to="/academy" className="inline-flex items-center gap-2 text-xs font-semibold text-[#77411f] hover:text-[#b34e12]"><ArrowLeft size={14} /> Learning workspace</Link>
          <span className="inline-flex items-center gap-1.5 rounded-full border border-[#e3c9ae] bg-white px-3 py-1.5 text-[11px] font-semibold text-[#77411f]"><LockKeyhole size={13} /> Protected reviewer preview · UNVERIFIED</span>
        </div>
        <section className="overflow-hidden rounded-[1.75rem] border border-[#e8d6c3] bg-white shadow-[0_16px_48px_rgba(109,75,45,0.10)]">
          <header className="border-b border-[#f0e3d5] bg-[#fffaf4] px-4 py-5 sm:px-8">
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div><p className="text-[10px] font-mono font-bold uppercase tracking-[0.2em] text-[#b34e12]">BountyCode notebook · candidate lab</p><h1 className="mt-2 font-serif text-3xl font-bold tracking-tight sm:text-4xl">{lesson.title}</h1><p className="mt-2 max-w-2xl text-sm leading-6 text-[#6a5b4d]">A concise explanation, a manipulable concept model, a prediction moment and a transfer check. This review surface never promotes content or records learner mastery.</p></div>
              <div className="rounded-xl border border-[#ead9c6] bg-white px-4 py-3 text-right text-xs text-[#6a5b4d]"><p>{lesson.canonical_skill || "Canonical skill"}</p><p className="mt-1">{lesson.estimated_minutes || 15} min · {progress}% previewed</p></div>
            </div>
            <div className="mt-5 h-1.5 overflow-hidden rounded-full bg-[#f1e5da]"><div className="h-full rounded-full bg-[#e87524] transition-[width] duration-300" style={{ width: `${progress}%` }} /></div>
            <nav aria-label="Notebook stages" className="mt-5 flex gap-2 overflow-x-auto pb-2 sm:grid sm:grid-cols-7 sm:overflow-visible sm:pb-0">{BEATS.map((beat, index) => <button key={beat} type="button" onClick={() => { const target = lesson.steps.findIndex((candidate) => INTENT_BEAT[String(candidate.instructional_intent || "").toLowerCase()] === index); if (target >= 0) setStepIndex(target); }} className={`min-w-24 shrink-0 rounded-lg border px-2 py-2 text-left text-[11px] font-semibold sm:min-w-0 ${beatIndex === index ? "border-[#e87524] bg-[#fff0e3] text-[#7a3a0d]" : "border-[#ead9c6] bg-white text-[#6a5b4d]"}`}><span className="block text-[9px] font-mono text-[#a58f7d]">0{index + 1}</span>{beat}</button>)}</nav>
          </header>
          <div className="grid gap-5 p-4 sm:p-8 lg:grid-cols-[220px_minmax(0,1fr)]">
            <aside className="self-start lg:sticky lg:top-24 lg:border-r lg:border-[#f0e3d5] lg:pr-5"><p className="text-[10px] font-mono font-bold uppercase tracking-[0.18em] text-[#a58f7d]">Notebook pages</p><div className="mt-3 grid gap-2">{lesson.steps.map((item, index) => <button key={item.id} type="button" onClick={() => setStepIndex(index)} className={`rounded-xl border px-3 py-3 text-left text-xs ${index === stepIndex ? "border-[#e87524] bg-[#fff0e3] font-semibold text-[#7a3a0d]" : "border-[#ead9c6] bg-white text-[#6a5b4d]"}`}><span className="mr-2 font-mono text-[10px] text-[#a58f7d]">{String(index + 1).padStart(2, "0")}</span>{item.title}</button>)}</div></aside>
            <div className="min-w-0">
              <div className="mb-5 flex flex-wrap items-center justify-between gap-3"><div><p className="text-[10px] font-mono font-bold uppercase tracking-[0.18em] text-[#b34e12]">{BEATS[beatIndex]} · {step.widget_id || "lesson page"}</p><h2 className="mt-1 font-serif text-2xl font-bold">{step.title}</h2></div><div className="flex items-center gap-2"><button type="button" onClick={() => setPlaying((current) => !current)} className="inline-flex min-h-10 items-center gap-2 rounded-lg bg-[#e87524] px-3 text-xs font-bold text-white hover:bg-[#c85f17]">{playing ? <Pause size={14} /> : <Play size={14} />}{playing ? "Pause" : "Play"}</button><label className="flex min-h-10 items-center gap-2 rounded-lg border border-[#ead9c6] bg-white px-3 text-xs text-[#6a5b4d]">Speed<select value={speed} onChange={(event) => setSpeed(Number(event.target.value) as 1 | 1.5)} className="bg-transparent font-semibold text-[#252b32] outline-none"><option value={1}>1×</option><option value={1.5}>1.5×</option></select></label></div></div>
              <div className="grid gap-5 xl:grid-cols-[minmax(0,1fr)_260px]"><div><p className="mb-5 text-sm leading-7 text-[#4b5560]">{step.content || "Manipulate the model, make a prediction, and explain the invariant you used."}</p><NotebookVisual key={step.id} params={params} step={step} /></div><aside className="space-y-4"><div className="rounded-2xl border border-[#ead9c6] bg-[#fffaf4] p-4"><div className="flex items-center gap-2 text-xs font-bold text-[#77411f]"><Sparkles size={14} /> Progressive hints</div><ol className="mt-3 space-y-3">{(step.hints || []).map((hint, index) => <li key={index} className="flex gap-2 text-xs leading-5 text-[#6a5b4d]"><span className="font-mono text-[#e87524]">0{index + 1}</span>{hint}</li>)}</ol></div><div className="rounded-2xl border border-[#ead9c6] bg-white p-4 text-xs leading-5 text-[#6a5b4d]"><div className="flex items-center gap-2 font-bold text-[#252b32]"><CircleHelp size={14} className="text-[#e87524]" /> Evidence boundary</div><p className="mt-2">This candidate is visualized from authored parameters. No runtime trace, grade, mastery or publication status is inferred here.</p></div></aside></div>
              <div className="mt-6 flex items-center justify-between border-t border-[#f0e3d5] pt-4"><button type="button" onClick={() => advance(-1)} disabled={stepIndex === 0} className="inline-flex items-center gap-1 rounded-lg border border-[#ead9c6] px-3 py-2 text-xs font-semibold text-[#6a5b4d] disabled:opacity-40"><ChevronLeft size={14} /> Previous</button><span className="text-xs text-[#a58f7d]">Page {stepIndex + 1} of {lesson.steps.length}</span><button type="button" onClick={() => advance(1)} disabled={stepIndex >= lesson.steps.length - 1} className="inline-flex items-center gap-1 rounded-lg bg-[#252b32] px-3 py-2 text-xs font-semibold text-white disabled:opacity-40">Next <ChevronRight size={14} /></button></div>
            </div>
          </div>
        </section>
      </div>
    </main>
  );
}
