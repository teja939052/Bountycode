import { useRef, useState } from "react";
import { requestWithRetry } from "../../services/api/request";

type Reply = { status: string; message: string };
export default function LessonExplanation({ lessonId, stepId }: { lessonId: string; stepId: string }) {
  const [message, setMessage] = useState("");
  const [reply, setReply] = useState<Reply | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const lock = useRef(false);
  async function ask(text: string) {
    if (lock.current || !text.trim()) return;
    lock.current = true;
    setBusy(true);
    setError("");
    try {
      const result = await requestWithRetry<Reply>("/api/v1/captain-byte/lesson-explanation", {
        method: "POST",
        body: JSON.stringify({ lesson_id: lessonId, step_id: stepId, student_message: text.trim() }),
      }, 0);
      if (!result || typeof result.message !== "string" || !result.message.trim()) throw new Error("No explanation returned");
      setReply(result);
    } catch {
      setError("Captain Byte is unavailable. You can still continue with the authored lesson.");
    } finally {
      lock.current = false;
      setBusy(false);
    }
  }
  return <details className="mt-6 rounded-xl border border-emerald-500/30 p-4">
    <summary className="cursor-pointer font-semibold">Captain Byte · Need a different explanation?</summary>
    <div className="mt-4 space-y-3">
      <div className="flex flex-wrap gap-2">
        {["Explain using a simpler example", "Explain why this works", "Give me a real-world analogy"].map(text =>
          <button key={text} type="button" disabled={busy} onClick={() => void ask(text)} className="rounded-lg border px-3 py-2 text-sm disabled:opacity-50">{text}</button>)}
      </div>
      <form onSubmit={event => { event.preventDefault(); void ask(message); }} className="space-y-2">
        <label className="block text-sm">What is confusing?
          <textarea className="mt-1 w-full rounded-lg border bg-transparent p-3" rows={2} maxLength={1000} value={message} onChange={e => setMessage(e.target.value)} disabled={busy}/>
        </label>
        <button type="submit" disabled={busy || !message.trim()} className="rounded-lg bg-emerald-700 px-4 py-2 text-white disabled:opacity-50">Ask Captain Byte</button>
      </form>
      {busy && <p role="status">Preparing an explanation…</p>}
      {error && <p role="alert">{error}</p>}
      {reply && <div aria-live="polite" className="space-y-2 border-l-4 border-emerald-600 pl-4">
        <p className="text-xs font-semibold uppercase tracking-wide">{reply.status === "ai_guidance" ? "AI teaching assistance" : reply.status === "authored_fallback" ? "Authored explanation · AI unavailable" : "Guidance unavailable"}</p>
        <p className="whitespace-pre-wrap leading-relaxed">{reply.message}</p>
      </div>}
      <p className="text-xs opacity-70">Optional teaching assistance. No assessment or mastery credit.</p>
    </div>
  </details>;
}
