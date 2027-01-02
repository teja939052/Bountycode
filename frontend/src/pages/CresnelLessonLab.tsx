import { useEffect, useRef, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { ArrowLeft, BookOpen, RefreshCw } from "lucide-react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";
import api from "@/services/api";
import { requestWithRetry } from "@/services/api/request";
import type { LessonRuntimeStartResponse, LessonRuntimeInteractResponse } from "@/services/api/lessonRuntime";
import MathSlider from "@/components/widgets/MathSlider";
import ConstraintArranger from "@/components/widgets/ConstraintArranger";
import { validateLessonPackage, packageToLessonSteps } from "@/types/lesson-package";
import ExecutionStepper, { supportsProgrammingTrace } from "@/components/widgets/ExecutionStepper";
import ConceptExperiment from "@/components/learning/ConceptExperiment";
import {experimentDraftKey} from "@/components/learning/experimentDraft";
import {capabilityBinding} from "@/components/learning/teachingCapabilityRegistry";
import {rollingWindowLessonId} from "@/components/learning/fixedWindowCapability";

type Step = { title: string; content?: string; prompt?: string; question?: string; instruction?: string; code?: string; visual?: string; step_type?: string; type?: string; widget_id?: string; instructional_intent?: string; simulation_engine_id?: string; simulation_parameters?: Record<string, unknown>; options?: unknown[] };
type Lesson = { id?: string; slug?: string; title: string; concept?: string; mental_model?: string; description?: string; canonical_skill?: string; skill_id?: string; estimated_minutes?: number; content_version?: string | number; version?: string | number; steps: Step[] };
type Session = LessonRuntimeStartResponse;
type Status = "loading" | "ready" | "reference" | "finished" | "error";
const teachingKinds = new Set(["explain", "discover", "intuition", "teach", "demonstrate"]);
const choiceKinds = new Set(["predict_output", "fill_blank", "debug_choice", "practice", "predict", "quiz", "assessment", "retrieve", "transfer", "numerical_entry"]);
const text = (value: unknown) => typeof value === "string" ? value : "";
const message = (error: unknown) => error instanceof Error ? error.message : "The lesson service is unavailable.";
const statusCode = (error: unknown) => (error as {status?: number} | null)?.status;

export function validCursor(session: Session, count: number): number | null {
  const i = session.current_step_index;
  return typeof i === "number" && Number.isInteger(i) && i >= 0 && i < count && session.completed !== true && Number.isInteger(session.revision) && session.revision >= 0 ? i : null;
}
function validLesson(raw: unknown): raw is Lesson {
  if (!raw || typeof raw !== "object") return false;
  const item = raw as Lesson;
  return typeof item.title === "string" && Array.isArray(item.steps) && item.steps.length > 0 &&
    item.steps.every(step => !!step && typeof step.title === "string" && (step.options == null || Array.isArray(step.options)));
}
function hasModel(step: Step): boolean {
  if (step.options?.length) return false;
  return ["mathematical_v1", "constraint_v1"].includes(step.simulation_engine_id ?? "") || step.simulation_engine_id === "programming_state_v1" && supportsProgrammingTrace(step.simulation_parameters?.program);
}
function optionText(value: unknown): string {
  return typeof value === "string" ? value : value && typeof value === "object" ? text((value as {text?: unknown}).text) : "";
}

export default function LessonLab() {
  const { slug } = useParams();
  // A route change replaces the entire state owner, including in-flight actions.
  return <LessonSession key={slug ?? ""} slug={slug ?? ""} />;
}

function LessonSession({ slug }: { slug: string }) {
  const navigate = useNavigate();
  const [lesson, setLesson] = useState<Lesson | null>(null);
  const [status, setStatus] = useState<Status>("loading");
  const [reason, setReason] = useState("");
  const [session, setSession] = useState<Session | null>(null);
  const [index, setIndex] = useState(0);
  const [view, setView] = useState<Record<string, unknown> | null>(null);
  const [feedback, setFeedback] = useState<LessonRuntimeInteractResponse | null>(null);
  const [pending, setPending] = useState(false);
  const [retry, setRetry] = useState(0);
  const [guideVisible, setGuideVisible] = useState(true);
  const [choice, setChoice] = useState<number | null>(null);
  const [response, setResponse] = useState("");
  const [windowPredictionCommitted,setWindowPredictionCommitted]=useState(false);
  const heading = useRef<HTMLHeadingElement>(null);
  const generation = useRef(0);
  const actionLock = useRef(false);

  useEffect(() => {
    const epoch = ++generation.current;
    const controller = new AbortController();
    const current = () => generation.current === epoch && !controller.signal.aborted;
    setStatus("loading"); setReason(""); setLesson(null); setSession(null); setView(null);
    setIndex(0); setWindowPredictionCommitted(false); setFeedback(null); setChoice(null); setResponse(""); setPending(false); actionLock.current = false;
    async function load() {
      try {
        if (!slug) throw new Error("No lesson selected.");
        let raw: unknown;
        try {
          raw = await requestWithRetry<unknown>(`/api/v1/lesson-runtime/content/${encodeURIComponent(slug)}`, { signal: controller.signal, cache: "no-store" });
        } catch (error) {
          if (statusCode(error) !== 404) throw error;
          raw = await requestWithRetry<unknown>(`/api/v1/lessons/${encodeURIComponent(slug)}`, { signal: controller.signal, cache: "no-store" });
        }
        if (!current()) return;
        if (!validLesson(raw)) {
          // Use the existing package validator and adapter; never infer an assessment binding.
          const pkg = validateLessonPackage(raw);
          if (pkg.lesson_id !== slug) throw new Error("The lesson package identity does not match this route.");
          const adapted: Lesson = { id: pkg.lesson_id, title: pkg.title, skill_id: pkg.skill_id,
            content_version: pkg.content_version, estimated_minutes: pkg.estimated_minutes, steps: packageToLessonSteps(pkg) };
          setLesson(adapted);
          setReason("This validated package is available as reference. Its durable runtime binding has not been established.");
          setStatus("reference"); return;
        }
        setLesson(raw);
        try {
          const lessonId = raw.id ?? raw.slug ?? slug;
          const started: Session = await api.lessonRuntime.startSession(lessonId);
          if (!current()) return;
          const expectedVersion = raw.content_version ?? raw.version;
          if (started.lesson_id !== lessonId || (expectedVersion != null && String(expectedVersion) !== started.version)) {
            setReason("The content version or identity has changed. Synchronized actions are unavailable.");
            setStatus("reference"); return;
          }
          if (started.completed === true) {
            if (started.current_step_index !== raw.steps.length || !Number.isInteger(started.revision) || started.revision < 0) {
              setReason("The server returned an inconsistent completion receipt. Reload to reconcile the lesson."); setStatus("reference"); return;
            }
            setStatus("finished"); return;
          }
          const cursor = validCursor(started, raw.steps.length);
          if (cursor === null) {
            setReason("The server did not provide a saved step. You can browse teaching material, but synchronized actions are disabled until the resume contract is available.");
            setStatus("reference"); return;
          }
          setSession(started); setIndex(cursor);
          const step = raw.steps[cursor];
          if (hasModel(step)) {
            try {
              const snapshot = await api.lessonRuntime.getSimulationView(started.session_id, started.student_id, `${started.lesson_id}_step_${cursor}`);
              if (current()) {
                if (snapshot.view.revision !== started.revision || snapshot.view.current_step_index !== cursor) throw new Error("Session changed while loading.");
                setView(snapshot.view);
              }
            } catch (error) {
              if (!current()) return;
              // Missing state on a genuinely new step is normal. Other errors must fail closed.
              if (statusCode(error) !== 400 || !message(error).toLowerCase().includes("no simulation state")) {
                setReason("The saved simulation could not be loaded. Retry to protect your session."); setStatus("reference"); return;
              }
            }
          }
          if (current()) setStatus("ready");
        } catch (error) {
          if (current()) { setReason(`Session unavailable: ${message(error)}. Reference only.`); setStatus("reference"); }
        }
      } catch (error) {
        if (current()) { setReason(message(error)); setStatus("error"); }
      }
    }
    void load();
    return () => { ++generation.current; controller.abort(); };
  }, [slug, retry]);

  const step = lesson?.steps[index];
  const kind = step?.step_type ?? step?.type ?? "";
  const params = step?.simulation_parameters;
  const widget = step?.widget_id;
  const isMath = widget === "math_slider" || widget === "slider" && (step?.simulation_engine_id === "mathematical_v1" || ["percentage", "successive_percentage", "ratio"].includes(String(params?.problem_type)));
  const isConstraint = widget === "constraint_puzzle";
  const isTrace = widget === "execution_stepper";
  const canTrace = isTrace && kind !== "assessment" && step?.simulation_engine_id === "programming_state_v1" && supportsProgrammingTrace(params?.program);
  const options = step?.options?.map(optionText) ?? [];
  const canChoice = choiceKinds.has(kind) && options.length > 1 && options.every(Boolean);
  const canText = !options.length && ((!step?.simulation_engine_id && ["predict_output","fill_blank","predict"].includes(kind)) || (isMath && !!(step?.prompt || step?.question) && kind !== "assessment"));
  const connectedModel = status === "ready" && !!step && hasModel(step);
  const finishModel = connectedModel && ((isMath && !canText && Array.isArray(view?.history) && view.history.length > 0) || (isConstraint && view?.can_complete === true) || (canTrace && view?.completed === true && !step?.prompt && !step?.question));
  const canContinue = teachingKinds.has(kind) && !step?.simulation_engine_id && !options.length && !isMath && !isConstraint && !isTrace;
  // Exact reviewed-behavior candidate only. This is a local formative
  // prerequisite, not server-authoritative assessment/learning evidence.
  const requiresWindowPrediction=canContinue&&index===0&&slug===rollingWindowLessonId&&lesson?.skill_id==="dsa.sliding_window";


  async function submit(action: string, payload: Record<string, unknown> = {}) {
    if (!session || status !== "ready" || !lesson || actionLock.current || action==="continue"&&requiresWindowPrediction&&!windowPredictionCommitted) return;
    const epoch = generation.current;
    const current = () => epoch === generation.current;
    actionLock.current = true; setPending(true); setFeedback(null); setReason("");
    try {
      const result = await api.lessonRuntime.submitInteraction(session.session_id, session.student_id, action, { ...payload, submission_id: crypto.randomUUID(), expected_step_index: index, expected_revision: session.revision });
      if (!current()) return;
      setFeedback(result);
      if (typeof result.current_step_index !== "number" || typeof result.revision !== "number" || result.revision !== session.revision + 1) throw new Error("Missing or stale authoritative receipt");
      setSession({ ...session, current_step_index: result.current_step_index, revision: result.revision, completed: result.completed === true });
      if (result.next_state === "transitioning" || result.next_state === "completed") {
        if (result.next_state === "completed") {
          if (result.completed !== true || result.current_step_index !== lesson.steps.length) throw new Error("Inconsistent completion receipt");
          setStatus("finished"); return;
        }
        const nextIndex = result.current_step_index;
        if (nextIndex !== index + 1 || nextIndex >= lesson.steps.length || result.completed !== false) throw new Error("Unexpected server cursor");
        setView(null); setChoice(null); setResponse(""); setWindowPredictionCommitted(false); setIndex(nextIndex);
        const next = lesson.steps[nextIndex];
        if (hasModel(next)) {
          try {
            const snapshot = await api.lessonRuntime.getSimulationView(session.session_id, session.student_id, `${session.lesson_id}_step_${nextIndex}`);
            if (current()) { if (snapshot.view.revision !== result.revision || snapshot.view.current_step_index !== nextIndex) throw new Error("Session changed during view refresh."); setView(snapshot.view); }
          } catch (error) {
            if (statusCode(error) !== 400 || !message(error).toLowerCase().includes("no simulation state")) throw error;
          }
        }
        if (current()) heading.current?.focus();
      } else if (result.current_step_index !== index || result.completed !== false) {
        throw new Error("Unexpected server cursor");
      } else if (connectedModel && result.next_state === "acting") {
        const snapshot = await api.lessonRuntime.getSimulationView(session.session_id, session.student_id, `${session.lesson_id}_step_${index}`);
        if (current()) { if (snapshot.view.revision !== result.revision || snapshot.view.current_step_index !== index) throw new Error("Session changed during view refresh."); setView(snapshot.view); }
      }
    } catch (error) {
      if (current()) {
        setView(null); setReason(`Could not confirm the action: ${message(error)}. Reload the session before sending another action.`);
        setStatus("reference");
      }
    } finally {
      if (current()) { actionLock.current = false; setPending(false); }
    }
  }

  function browse(next: number) {
    setView(null); setFeedback(null); setChoice(null); setResponse(""); setIndex(next);
    heading.current?.focus();
  }

  return (
    <main className="min-h-screen bg-canvas text-text-primary">
      <header className="sticky top-0 z-20 border-b border-border bg-canvas px-4 py-3 sm:px-6">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-2">
          <Button variant="ghost" onClick={() => navigate("/prepare?area=journey")}><ArrowLeft size={18} aria-hidden="true"/> Learning journey</Button>
          <span className="text-sm font-medium">{status === "ready" ? "Guided learning" : status === "reference" ? "Reference only" : "Lesson notebook"}</span>
        </div>
      </header>
      <div className="mx-auto max-w-6xl px-4 py-6 sm:px-6">
        {status === "loading" && <p role="status" className="py-12">Loading lesson and checking saved state…</p>}
        {status === "error" && <Card hover={false}><h1 className="text-xl font-semibold">Lesson unavailable</h1><p role="alert" className="my-3 text-sm">{reason}</p><Button onClick={() => setRetry(r => r + 1)}><RefreshCw size={16} aria-hidden="true"/> Retry</Button></Card>}
        {lesson && status !== "loading" && status !== "error" && <>
          <section className="mb-6 space-y-3 rounded-2xl border border-border bg-surface p-5 sm:p-6">
            <div className="flex flex-wrap gap-2 items-center text-sm text-text-secondary"><BookOpen size={17} aria-hidden="true"/><span>{lesson.concept || lesson.skill_id || lesson.canonical_skill || "Learning module"}</span>{lesson.estimated_minutes ? <span>· {lesson.estimated_minutes} min</span> : null}</div>
            <h1 className="text-2xl font-semibold tracking-tight sm:text-3xl">{lesson.title}</h1>
            {status === "ready" && <div className="flex items-center gap-3 max-w-xl"><progress aria-label="Teaching step progress" value={index} max={lesson.steps.length} className="h-2 flex-1 accent-primary"/><span className="text-sm tabular-nums">{index} / {lesson.steps.length} teaching steps</span></div>}
            <p className="max-w-3xl text-sm sm:text-base text-text-secondary">{lesson.mental_model || lesson.description}</p>
          </section>
          {status === "reference" && <div role="status" className="mb-5 rounded-xl border border-amber-600 bg-amber-50 p-4 text-slate-900">
            <p className="font-semibold">Reference mode — progress is not being recorded</p><p className="mt-1 text-sm">{reason}</p>
            <Button className="mt-3" variant="outline" onClick={() => setRetry(r => r + 1)}>Retry session</Button>
          </div>}
          {status === "finished" ? <Card hover={false} className="space-y-3">
            <h2 className="text-xl font-semibold">Guided learning finished</h2>
            <p>Completing a teaching activity does not establish mastery. Independent assessment and progress are separate server-owned processes.</p>
            {["dsa.sliding_window","dsa.fixed_sliding_window"].includes(lesson.skill_id??"") && capabilityBinding(slug) && <Button onClick={() => navigate("/lessons/"+encodeURIComponent(slug))}>Review lesson and take its check</Button>}
            <Button onClick={() => navigate("/prepare?area=journey")}>Return to learning journey</Button>
          </Card> : step && <div className="grid items-start gap-5 lg:grid-cols-[minmax(0,1fr)_17rem]">
            <section className="min-w-0 space-y-5 rounded-2xl border border-border bg-surface p-4 sm:p-6" aria-labelledby="lesson-step-heading">
              <div className="flex flex-wrap items-center justify-between gap-2"><p className="text-sm text-text-secondary">{status === "reference" ? "Reference section" : "Current step"} {index + 1} of {lesson.steps.length}</p>
                {step.instructional_intent && <span className="text-xs font-medium uppercase">{step.instructional_intent}</span>}
              </div>
              <h2 ref={heading} tabIndex={-1} id="lesson-step-heading" className="text-xl font-semibold focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary">{step.title}</h2>
              {step.content && <p className="whitespace-pre-wrap leading-relaxed">{text(step.content)}</p>}
              {index===0 && kind!=="assessment" && lesson.skill_id && capabilityBinding(slug) && <ConceptExperiment key={slug} skill={lesson.skill_id} lessonId={slug} draftKey={status==="ready"&&session?experimentDraftKey(session):undefined} onPredictionCommitChange={requiresWindowPrediction?setWindowPredictionCommitted:undefined}/>}
              {step.instruction && <p className="text-sm">{text(step.instruction)}</p>}
              {step.visual && <p className="rounded-lg bg-surface-elevated p-3 whitespace-pre-wrap break-words">{text(step.visual)}</p>}
              {step.code && !isTrace && <pre className="overflow-x-auto rounded-xl border border-border bg-surface p-4 text-sm">{text(step.code)}</pre>}
              {(step.prompt || step.question) && <p className="font-medium">{text(step.prompt || step.question)}</p>}
              {isMath && kind !== "assessment" && params && <MathSlider key={index} parameters={params} view={view} busy={pending} onAction={connectedModel ? submit : undefined}/>}
              {isConstraint && kind !== "assessment" && params && <ConstraintArranger key={index} parameters={params} view={view} busy={pending} onAction={connectedModel ? submit : undefined}/>}
              {isTrace && kind !== "assessment" && <ExecutionStepper key={index} parameters={params} view={view} busy={pending} allowPrediction={!!(step?.prompt || step?.question)} onAction={status === "ready" && canTrace ? submit : undefined}/>}
              {canChoice && <fieldset disabled={status !== "ready" || pending} className="space-y-2">
                <legend className="mb-2 font-medium">Choose your answer</legend>
                {options.map((option, i) => <label key={i} className="flex gap-3 items-start rounded-lg border border-border bg-surface p-3"><input className="mt-1" type="radio" name="lesson-choice" checked={choice === i} onChange={() => setChoice(i)}/><span>{option}</span></label>)}
                <Button disabled={status !== "ready" || pending || choice === null} onClick={() => void submit("submit_answer", { selected_index: choice })}>Submit response</Button>
              </fieldset>}
              {canText && <form onSubmit={e => { e.preventDefault(); void submit("submit_answer", { predicted_value: response }); }} className="space-y-2">
                <label htmlFor="lesson-response" className="block font-medium">Your response</label>
                <input id="lesson-response" className="w-full rounded-lg border border-border bg-surface p-3" disabled={status !== "ready" || pending} value={response} onChange={e => setResponse(e.target.value)}/>
                <Button type="submit" disabled={status !== "ready" || pending || !response.trim()}>Submit response</Button>
              </form>}
              {finishModel && <Button disabled={pending} onClick={() => void submit(isConstraint && kind === "practice" ? "submit_assignment" : "exploration_complete", isConstraint && kind === "practice" ? {submitted_assignment:view?.assignment} : {})}>Finish teaching activity</Button>}
              {canContinue && status === "ready" && <>
                {requiresWindowPrediction&&!windowPredictionCommitted&&<p className="text-sm text-text-secondary" id="window-prediction-requirement">Predict the result and compare the trace before continuing. This is formative exploration, not a mastery check.</p>}
                <Button disabled={pending||requiresWindowPrediction&&!windowPredictionCommitted} aria-describedby={requiresWindowPrediction&&!windowPredictionCommitted?"window-prediction-requirement":undefined} onClick={() => void submit("continue")}>Continue</Button>
              </>}
              {status === "ready" && !canContinue && !canChoice && !canText && !canTrace && !connectedModel && <p role="status" className="rounded-lg border border-border p-3 text-sm">This activity requires a compatible server or grader contract. No completion can be recorded here.</p>}
              {feedback && <p role="status" className="rounded-lg border border-border p-3 text-sm">{feedback.correct === true ? "Response accepted: " : feedback.correct === false ? "Try again: " : ""}{feedback.feedback}</p>}
              {pending && <p role="status" className="text-sm">Waiting for the server…</p>}
              {status === "reference" && <nav aria-label="Reference sections" className="flex flex-wrap gap-2 justify-between"><Button variant="outline" disabled={index === 0} onClick={() => browse(index - 1)}>Previous section</Button><Button variant="outline" disabled={index + 1 >= lesson.steps.length} onClick={() => browse(index + 1)}>Next section</Button></nav>}
            </section>
            <aside className="space-y-4">
              {guideVisible && <Card hover={false} className="space-y-2">
                <div className="flex justify-between gap-2"><h3 className="font-semibold">Cresnel guidance</h3><button className="text-sm underline" onClick={() => setGuideVisible(false)}>Hide</button></div>
                <p className="text-sm text-text-secondary">{isMath ? "Watch which amount becomes the base after each change." : isConstraint ? "Choose a position deliberately and compare each clue." : isTrace ? "Follow the highlighted instruction and compare the variables with the output." : "Read the model and explain it in your own words before responding."}</p>
              </Card>}
              {!guideVisible && <Button variant="ghost" onClick={() => setGuideVisible(true)}>Show Cresnel guidance</Button>}
              <Card hover={false}>
                <h3 className="font-semibold mb-3">Lesson sections</h3>
                <ol className="space-y-2">{lesson.steps.map((item, i) => <li key={i}>
                  {status === "reference" ? <button aria-current={i === index ? "step" : undefined} className={`w-full text-left text-sm rounded p-2 ${i === index ? "bg-primary/10 font-semibold" : ""}`} onClick={() => browse(i)}>{i + 1}. {item.title}</button> :
                    <span aria-current={i === index ? "step" : undefined} className={`block text-sm rounded p-2 ${i === index ? "bg-primary/10 font-semibold" : "text-text-secondary"}`}>{i + 1}. {item.title}</span>}
                </li>)}</ol>
              </Card>
            </aside>
          </div>}
        </>}
      </div>
    </main>
  );
}
