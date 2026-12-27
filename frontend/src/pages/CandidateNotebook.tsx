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
  RotateCcw,
  Sparkles,
} from "lucide-react";
import api from "../services/api";
import useReducedMotion from "../hooks/useReducedMotion";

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

function display(value: unknown): string {
  if (typeof value === "string") return value;
  if (value === null || value === undefined) return "—";
  return JSON.stringify(value, null, 2);
}

function NotebookVisual({
  params,
  step,
  onReset,
}: {
  params: Record<string, unknown>;
  step: CandidateStep;
  onReset: () => void;
}) {
  const [selected, setSelected] = useState<string | null>(null);
  const [clock, setClock] = useState(0);
  const options = Array.isArray(params.options) ? params.options.map(String) : [];
  const array = Array.isArray(params.array) ? params.array : null;
  const records = Array.isArray(params.records) ? params.records : null;
  const processes = Array.isArray(params.processes) ? params.processes : null;
  const program = Array.isArray(params.program) ? params.program : null;

  useEffect(() => {
    setSelected(null);
    setClock(0);
  }, [step.id]);

  return (
    <section className="rounded-2xl border border-[#e8d6c3] bg-[#fffaf4] p-4 sm:p-6" aria-label="Authored concept visual">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
        <div>
          <p className="text-[10px] font-mono font-bold uppercase tracking-[0.18em] text-[#b34e12]">BountyForge · concept model</p>
          <p className="mt-1 text-sm font-semibold text-[#252b32]">{String(params.topic_key || params.network_scenario || params.system_scenario || params.algorithm || step.widget_id || "State model")}</p>
        </div>
        <button type="button" onClick={() => { onReset(); setSelected(null); setClock(0); }} className="inline-flex min-h-9 items-center gap-1.5 rounded-lg border border-[#e3c9ae] bg-white px-3 text-xs font-semibold text-[#77411f] hover:bg-[#fff3e7]">
          <RotateCcw size={13} /> Reset model
        </button>
      </div>

      {array ? (
        <div className="rounded-xl border border-[#ead9c6] bg-white p-4">
          <p className="mb-3 text-xs text-[#6a5b4d]">Inspect the values, then predict what the next invariant-preserving action should be.</p>
          <div className="flex flex-wrap gap-2" aria-label="Array values">
            {array.map((item, index) => <div key={index} className={`min-w-14 rounded-lg border px-3 py-2 text-center ${index === Number((params.pointers as Record<string, unknown> | undefined)?.left) ? "border-[#e87524] bg-[#fff0e3]" : "border-[#dce2e7] bg-[#fbfcfd]"}`}><span className="block text-[10px] text-[#7a6d61]">[{index}]</span><span className="font-mono text-sm font-semibold text-[#252b32]">{String(item)}</span></div>)}
          </div>
        </div>
      ) : records ? (
        <div className="grid gap-3 sm:grid-cols-2">
          {records.map((record, index) => <pre key={index} className="overflow-x-auto rounded-xl border border-[#ead9c6] bg-white p-3 text-xs leading-5 text-[#252b32]">{display(record)}</pre>)}
        </div>
      ) : processes ? (
        <div className="grid gap-3 sm:grid-cols-3">
          {processes.map((process, index) => <article key={index} className="rounded-xl border border-[#ead9c6] bg-white p-3"><p className="text-xs font-bold text-[#b34e12]">{String((process as Record<string, unknown>)?.id || `P${index + 1}`)}</p><pre className="mt-2 whitespace-pre-wrap text-xs leading-5 text-[#4b5560]">{display(process)}</pre></article>)}
        </div>
      ) : program ? (
        <pre className="max-h-56 overflow-auto rounded-xl border border-[#ead9c6] bg-[#252b32] p-4 text-xs leading-5 text-[#fffaf4]">{display(program)}</pre>
      ) : (
        <pre className="max-h-64 overflow-auto rounded-xl border border-[#ead9c6] bg-white p-4 text-xs leading-5 text-[#4b5560]">{display(params)}</pre>
      )}

      {typeof params.clock_seconds === "number" && <label className="mt-4 block text-xs font-medium text-[#5e5146]">Time in cache: <strong>{clock}s</strong><input aria-label="Advance model time" className="mt-2 w-full accent-[#e87524]" type="range" min="0" max="180" value={clock} onChange={(event) => setClock(Number(event.target.value))} /></label>}
      {options.length > 0 && (
        <div className="mt-5 rounded-xl border border-[#ead9c6] bg-white p-4">
          <p className="mb-3 text-sm font-semibold text-[#252b32]">{String(params.prompt || "What should happen next?")}</p>
          <div className="grid gap-2">
            {options.map((option, index) => <button key={`${option}-${index}`} type="button" onClick={() => setSelected(String(index))} aria-pressed={selected === String(index)} className={`rounded-lg border px-3 py-3 text-left text-sm transition-colors ${selected === String(index) ? "border-[#e87524] bg-[#fff0e3] text-[#7a3a0d]" : "border-[#dce2e7] bg-white text-[#4b5560] hover:border-[#e3a46f]"}`}>{option}</button>)}
          </div>
          {selected !== null && <p role="status" className="mt-3 text-xs text-[#6a5b4d]">Selection recorded locally for review. Candidate grading remains server-side and is not inferred in this preview.</p>}
        </div>
      )}
    </section>
  );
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
    const mapping: Record<string, number> = { discover: 1, predict: 2, construct: 3, debug: 4, transfer: 5, retrieve: 6 };
    return mapping[intent] ?? 0;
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
              <div><p className="text-[10px] font-mono font-bold uppercase tracking-[0.2em] text-[#b34e12]">BountyCode notebook · candidate lab</p><h1 className="mt-2 text-2xl font-bold tracking-tight sm:text-3xl">{lesson.title}</h1><p className="mt-2 max-w-2xl text-sm leading-6 text-[#6a5b4d]">A concise explanation, a manipulable concept model, a prediction moment and a transfer check. This review surface never promotes content or records learner mastery.</p></div>
              <div className="rounded-xl border border-[#ead9c6] bg-white px-4 py-3 text-right text-xs text-[#6a5b4d]"><p>{lesson.canonical_skill || "Canonical skill"}</p><p className="mt-1">{lesson.estimated_minutes || 15} min · {progress}% previewed</p></div>
            </div>
            <div className="mt-5 h-1.5 overflow-hidden rounded-full bg-[#f1e5da]"><div className="h-full rounded-full bg-[#e87524] transition-[width] duration-300" style={{ width: `${progress}%` }} /></div>
            <nav aria-label="Notebook stages" className="mt-5 grid grid-cols-4 gap-2 sm:grid-cols-7">{BEATS.map((beat, index) => <button key={beat} type="button" onClick={() => { const target = lesson.steps.findIndex((candidate) => ({ discover: 1, predict: 2, construct: 3, debug: 4, transfer: 5, retrieve: 6 } as Record<string, number>)[String(candidate.instructional_intent)] === index); if (target >= 0) setStepIndex(target); }} className={`rounded-lg border px-2 py-2 text-left text-[11px] font-semibold ${beatIndex === index ? "border-[#e87524] bg-[#fff0e3] text-[#7a3a0d]" : "border-[#ead9c6] bg-white text-[#6a5b4d]"}`}><span className="block text-[9px] font-mono text-[#a58f7d]">0{index + 1}</span>{beat}</button>)}</nav>
          </header>
          <div className="grid gap-5 p-4 sm:p-8 lg:grid-cols-[220px_minmax(0,1fr)]">
            <aside className="lg:border-r lg:border-[#f0e3d5] lg:pr-5"><p className="text-[10px] font-mono font-bold uppercase tracking-[0.18em] text-[#a58f7d]">Notebook pages</p><div className="mt-3 grid gap-2">{lesson.steps.map((item, index) => <button key={item.id} type="button" onClick={() => setStepIndex(index)} className={`rounded-xl border px-3 py-3 text-left text-xs ${index === stepIndex ? "border-[#e87524] bg-[#fff0e3] font-semibold text-[#7a3a0d]" : "border-[#ead9c6] bg-white text-[#6a5b4d]"}`}><span className="mr-2 font-mono text-[10px] text-[#a58f7d]">{String(index + 1).padStart(2, "0")}</span>{item.title}</button>)}</div></aside>
            <div className="min-w-0">
              <div className="mb-5 flex flex-wrap items-center justify-between gap-3"><div><p className="text-[10px] font-mono font-bold uppercase tracking-[0.18em] text-[#b34e12]">{BEATS[beatIndex]} · {step.widget_id || "lesson page"}</p><h2 className="mt-1 text-xl font-bold">{step.title}</h2></div><div className="flex items-center gap-2"><button type="button" onClick={() => setPlaying((current) => !current)} className="inline-flex min-h-10 items-center gap-2 rounded-lg bg-[#e87524] px-3 text-xs font-bold text-white hover:bg-[#c85f17]">{playing ? <Pause size={14} /> : <Play size={14} />}{playing ? "Pause" : "Play"}</button><label className="flex min-h-10 items-center gap-2 rounded-lg border border-[#ead9c6] bg-white px-3 text-xs text-[#6a5b4d]">Speed<select value={speed} onChange={(event) => setSpeed(Number(event.target.value) as 1 | 1.5)} className="bg-transparent font-semibold text-[#252b32] outline-none"><option value={1}>1×</option><option value={1.5}>1.5×</option></select></label></div></div>
              <div className="grid gap-5 xl:grid-cols-[minmax(0,1fr)_260px]"><div><p className="mb-5 text-sm leading-7 text-[#4b5560]">{step.content || "Manipulate the model, make a prediction, and explain the invariant you used."}</p><NotebookVisual key={step.id} params={params} step={step} onReset={() => setStepIndex((current) => current)} /></div><aside className="space-y-4"><div className="rounded-2xl border border-[#ead9c6] bg-[#fffaf4] p-4"><div className="flex items-center gap-2 text-xs font-bold text-[#77411f]"><Sparkles size={14} /> Progressive hints</div><ol className="mt-3 space-y-3">{(step.hints || []).map((hint, index) => <li key={index} className="flex gap-2 text-xs leading-5 text-[#6a5b4d]"><span className="font-mono text-[#e87524]">0{index + 1}</span>{hint}</li>)}</ol></div><div className="rounded-2xl border border-[#ead9c6] bg-white p-4 text-xs leading-5 text-[#6a5b4d]"><div className="flex items-center gap-2 font-bold text-[#252b32]"><CircleHelp size={14} className="text-[#e87524]" /> Evidence boundary</div><p className="mt-2">This candidate is visualized from authored parameters. No runtime trace, grade, mastery or publication status is inferred here.</p></div></aside></div>
              <div className="mt-6 flex items-center justify-between border-t border-[#f0e3d5] pt-4"><button type="button" onClick={() => advance(-1)} disabled={stepIndex === 0} className="inline-flex items-center gap-1 rounded-lg border border-[#ead9c6] px-3 py-2 text-xs font-semibold text-[#6a5b4d] disabled:opacity-40"><ChevronLeft size={14} /> Previous</button><span className="text-xs text-[#a58f7d]">Page {stepIndex + 1} of {lesson.steps.length}</span><button type="button" onClick={() => advance(1)} disabled={stepIndex >= lesson.steps.length - 1} className="inline-flex items-center gap-1 rounded-lg bg-[#252b32] px-3 py-2 text-xs font-semibold text-white disabled:opacity-40">Next <ChevronRight size={14} /></button></div>
            </div>
          </div>
        </section>
      </div>
    </main>
  );
}
