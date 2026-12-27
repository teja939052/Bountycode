import { useEffect, useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { oaApi, type OASession, type OAResult, type OATemplate } from "../services/api/oa";

type PublicQuestion = {
  question_uid: string;
  question?: string;
  prompt?: string;
  options?: unknown;
  kind?: string;
  section?: string;
  topic?: string;
};

const optionList = (options: unknown): string[] => {
  if (Array.isArray(options)) return options.map((option) => String(option));
  if (options && typeof options === "object") return Object.values(options).map((option) => String(option));
  return [];
};
const label = (value: string) => value.replaceAll("_", " ");
const questionText = (question: PublicQuestion) => question.question || question.prompt || "Question unavailable";
const OA_SESSION_STORAGE_KEY = "bountycode:mock-oa:session";

export default function MockOA() {
  const [params] = useSearchParams();
  const [templates, setTemplates] = useState<OATemplate[]>([]);
  const [company, setCompany] = useState(params.get("company") || "tcs");
  const [role, setRole] = useState(params.get("role") || "swe");
  const [count, setCount] = useState(10);
  const [duration, setDuration] = useState(30);
  const [session, setSession] = useState<OASession | null>(null);
  const [answers, setAnswers] = useState<Record<string, unknown>>({});
  const [choice, setChoice] = useState<number | null>(null);
  const [result, setResult] = useState<OAResult | null>(null);
  const [remaining, setRemaining] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    let live = true;
    oaApi.getTemplates()
      .then(async (response) => {
        if (!live) return;
        const next = Array.isArray(response.templates) ? response.templates : [];
        setTemplates(next);
        const selected = next.find((item) => item.id === company) || next[0];
        if (selected) {
          setCompany(selected.id);
          setRole(params.get("role") || selected.role || "swe");
          setDuration(Math.max(5, selected.duration_minutes || 30));
        }

        const savedSessionId = window.localStorage.getItem(OA_SESSION_STORAGE_KEY);
        if (!savedSessionId) return;
        try {
          const resumed = await oaApi.resume(savedSessionId);
          if (!live) return;
          setCompany(resumed.company);
          setRole(resumed.role || selected?.role || "swe");
          setDuration(Math.max(5, resumed.duration_minutes || selected?.duration_minutes || 30));
          if (resumed.status === "completed") {
            setResult(await oaApi.getResult(savedSessionId));
            window.localStorage.removeItem(OA_SESSION_STORAGE_KEY);
            return;
          }
          if (resumed.status === "in_progress") {
            setSession(resumed);
            setAnswers(Object.fromEntries(
              Object.entries(resumed.answers || {}).map(([questionId, value]) => [questionId, value.answer]),
            ));
          } else {
            window.localStorage.removeItem(OA_SESSION_STORAGE_KEY);
          }
        } catch {
          // A stale or revoked session must not block starting a fresh mock.
          window.localStorage.removeItem(OA_SESSION_STORAGE_KEY);
        }
      })
      .catch((reason) => live && setError(reason instanceof Error ? reason.message : "OA templates unavailable"))
      .finally(() => live && setLoading(false));
    return () => { live = false; };
  }, [params]);

  const selectedTemplate = templates.find((item) => item.id === company);
  const questions = useMemo(() => (session?.questions || []) as PublicQuestion[], [session]);
  const current = questions.find((question) => answers[question.question_uid] === undefined) || null;
  const currentOptions = optionList(current?.options);

  useEffect(() => {
    if (!session || result) return;
    const deadline = Date.parse(session.ends_at);
    const tick = () => setRemaining(Number.isFinite(deadline) ? Math.max(0, Math.ceil((deadline - Date.now()) / 1000)) : null);
    tick();
    const timer = window.setInterval(tick, 1000);
    return () => window.clearInterval(timer);
  }, [session, result]);

  async function start() {
    setBusy(true); setError(""); setResult(null); setAnswers({}); setChoice(null);
    try {
      const started = await oaApi.start({
        company,
        role: role || selectedTemplate?.role || "swe",
        total_questions: count,
        duration_minutes: duration,
        mode: "calm",
        integrity: false,
        verified_only: true,
      });
      setSession(started);
      window.localStorage.setItem(OA_SESSION_STORAGE_KEY, started.session_id);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "The verified assessment could not start.");
    } finally { setBusy(false); }
  }

  async function submitCurrent() {
    if (!session || !current || choice === null || busy || remaining === 0) return;
    setBusy(true); setError("");
    try {
      await oaApi.submitAnswer(session.session_id, [{ question_uid: current.question_uid, answer: choice, time_taken: 0 }]);
      setAnswers((old) => ({ ...old, [current.question_uid]: choice }));
      setChoice(null);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Answer was not confirmed. Retry the same choice.");
    } finally { setBusy(false); }
  }

  async function finish() {
    if (!session || busy) return;
    setBusy(true); setError("");
    try {
      setResult(await oaApi.complete(session.session_id));
      window.localStorage.removeItem(OA_SESSION_STORAGE_KEY);
    }
    catch (reason) { setError(reason instanceof Error ? reason.message : "The assessment result is not available yet."); }
    finally { setBusy(false); }
  }

  function reset() {
    setSession(null); setResult(null); setAnswers({}); setChoice(null); setError(""); setRemaining(null);
    window.localStorage.removeItem(OA_SESSION_STORAGE_KEY);
  }

  return (
    <main className="mx-auto max-w-3xl space-y-5 px-4 py-6 text-text-primary">
      <header>
        <p className="text-xs font-semibold uppercase tracking-wider text-text-secondary">Mock OA</p>
        <h1 className="mt-2 text-3xl font-semibold">Practice a company-style assessment</h1>
        <p className="mt-2 text-sm text-text-secondary">A deterministic, server-scored simulation built from released, independently checked questions. It is pattern-relevant practice, not an official employer exam.</p>
      </header>
      {error && <div role="alert" className="rounded-lg border border-amber-500/50 bg-amber-50 p-3 text-sm text-amber-950">{error}</div>}
      {loading ? <p role="status">Loading verified assessment templates…</p> : !session ? (
        <section className="space-y-4 rounded-xl border bg-surface-card p-4">
          <label className="block text-sm">Company<select className="mt-1 block w-full rounded-lg border bg-surface-card p-3" value={company} onChange={(event) => { const next = templates.find((item) => item.id === event.target.value); setCompany(event.target.value); setRole(next?.role || "swe"); setDuration(Math.max(5, next?.duration_minutes || 30)); }}>{templates.map((item) => <option key={item.id} value={item.id}>{item.name || item.id}</option>)}</select></label>
          <label className="block text-sm">Role<input className="mt-1 block w-full rounded-lg border bg-surface-card p-3" value={role} onChange={(event) => setRole(event.target.value)} maxLength={100} /></label>
          <div className="grid gap-4 sm:grid-cols-2">
            <label className="block text-sm">Questions<select className="mt-1 block w-full rounded-lg border bg-surface-card p-3" value={count} onChange={(event) => setCount(Number(event.target.value))}>{[5, 10, 15, 20].map((value) => <option key={value} value={value}>{value}</option>)}</select></label>
            <label className="block text-sm">Minutes<input type="number" min={5} max={180} className="mt-1 block w-full rounded-lg border bg-surface-card p-3" value={duration} onChange={(event) => setDuration(Math.max(5, Number(event.target.value) || 5))} /></label>
          </div>
          {selectedTemplate?.last_verified_at && <p className="text-xs text-text-secondary">Blueprint last verified: {selectedTemplate.last_verified_at}</p>}
          <button type="button" className="min-h-12 w-full rounded-lg bg-emerald-800 px-4 py-3 font-semibold text-white disabled:opacity-50" disabled={busy || !templates.length} onClick={() => void start()}>{busy ? "Opening server assessment…" : "Start verified mock OA"}</button>
          <p className="text-xs text-text-secondary">The server owns question selection, timing, hidden answer keys, grading, diagnosis and readiness updates. If you reload, your in-progress assessment is restored from the server.</p>
        </section>
      ) : result ? (
        <section className="space-y-4 rounded-xl border p-5">
          <p className="text-sm font-semibold">Assessment result</p>
          <p className="text-4xl font-semibold tabular-nums">{result.percentage}%</p>
          <p>{result.correct_count} correct · {result.total_questions - result.correct_count - result.unattempted_count} incorrect · {result.unattempted_count} unanswered</p>
          <p className="text-sm text-text-secondary">Your score and diagnostics were produced by the authoritative assessment engine.</p>
          <button type="button" className="rounded-lg border px-4 py-3" onClick={reset}>Choose another assessment</button>
        </section>
      ) : (
        <section className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border p-4"><div><strong>{selectedTemplate?.name || label(session.company)}</strong><p className="text-sm text-text-secondary">{Object.keys(answers).length} / {questions.length} answered</p></div><div role="timer" aria-label="Time remaining" className="font-mono text-2xl tabular-nums">{remaining === null ? "—" : `${Math.floor(remaining / 60)}:${String(remaining % 60).padStart(2, "0")}`}</div></div>
          {current ? <fieldset disabled={busy || remaining === 0} className="min-w-0 space-y-3 rounded-xl border p-4"><legend className="px-2 text-sm">Question {Object.keys(answers).length + 1} · {label(current.section || "assessment")}</legend><p className="whitespace-pre-wrap font-medium">{questionText(current)}</p>{currentOptions.map((option, index) => <label key={`${current.question_uid}:${index}`} className={`flex min-h-12 items-start gap-3 rounded-lg border p-3 ${choice === index ? "border-emerald-700 bg-emerald-500/10" : ""}`}><input type="radio" name={current.question_uid} checked={choice === index} onChange={() => setChoice(index)} /><span className="min-w-0 break-words">{option}</span></label>)}<button type="button" className="min-h-12 rounded-lg bg-emerald-800 px-4 py-2 text-white disabled:opacity-50" disabled={choice === null || busy || remaining === 0} onClick={() => void submitCurrent()}>{busy ? "Saving…" : "Lock answer and continue"}</button></fieldset> : <p role="status" className="rounded-xl border p-4">All questions answered. Submit the assessment to receive your result.</p>}
          {remaining === 0 && <p role="status" className="rounded-lg border border-amber-400 bg-amber-50 p-3 text-sm text-amber-950">Time ended. Submit now; unanswered questions count as zero.</p>}
          <button type="button" className="rounded-lg border px-4 py-3" disabled={busy} onClick={() => { if (window.confirm("Finish this assessment? Unanswered questions count as zero.")) void finish(); }}>Finish assessment</button>
        </section>
      )}
      <Link className="inline-block py-2 text-sm underline" to="/prepare?area=companies">Return to preparation</Link>
    </main>
  );
}
