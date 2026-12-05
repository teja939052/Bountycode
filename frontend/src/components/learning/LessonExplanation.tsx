import { useEffect, useRef, useState } from "react";
import { requestWithRetry } from "../../services/api/request";

type Reply = { status: string; message: string };
export default function LessonExplanation({ lessonId, stepId, intervention = false }: { lessonId: string; stepId: string; intervention?: boolean }) {
  const [message, setMessage] = useState("");
  const [reply, setReply] = useState<Reply | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const lock = useRef(false);
  const requestAbort = useRef<AbortController | null>(null);
  useEffect(() => () => requestAbort.current?.abort(), []);
  const spoken = useRef<SpeechSynthesisUtterance | null>(null);
  const [speaking, setSpeaking] = useState(false);
  const voiceSupported = typeof window !== "undefined" && "speechSynthesis" in window && "SpeechSynthesisUtterance" in window;
  useEffect(() => () => { if (spoken.current) window.speechSynthesis.cancel(); }, []);
  function stopVoice() { if (spoken.current) window.speechSynthesis.cancel(); spoken.current = null; setSpeaking(false); }
  function speak() {
    if (!voiceSupported || !reply?.message) return;
    stopVoice();
    const utterance = new SpeechSynthesisUtterance(reply.message);
    utterance.lang = "en-IN"; utterance.rate = 0.95;
    spoken.current = utterance;
    const finish = () => { if (spoken.current === utterance) { spoken.current = null; setSpeaking(false); } };
    utterance.onend = finish; utterance.onerror = finish;
    setSpeaking(true); window.speechSynthesis.speak(utterance);
  }
  async function ask(text: string) {
    if (lock.current || !text.trim()) return;
    stopVoice();
    lock.current = true;
    setBusy(true);
    setError("");
    setReply(null);
    const controller = new AbortController();
    requestAbort.current = controller;
    try {
      const result = await requestWithRetry<Reply>("/api/v1/captain-byte/lesson-explanation", {
        method: "POST",
        signal: controller.signal,
        body: JSON.stringify({ lesson_id: lessonId, step_id: stepId, student_message: text.trim() }),
      }, 0);
      if (!result || typeof result.message !== "string" || !result.message.trim()) throw new Error("No explanation returned");
      if (!controller.signal.aborted) setReply(result);
    } catch {
      if (!controller.signal.aborted) setError("Captain Byte is unavailable. You can still continue with the authored lesson.");
    } finally {
      lock.current = false;
      if (!controller.signal.aborted) setBusy(false);
    }
  }
  return <details open={intervention || undefined} className="mt-6 rounded-xl border border-emerald-500/30 p-4">
    <summary className="cursor-pointer font-semibold">Captain Byte · {intervention ? "Try another explanation before retrying" : "Need a different explanation?"}</summary>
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
        {voiceSupported && <button type="button" className="rounded-lg border px-3 py-2 text-sm" onClick={speaking ? stopVoice : speak}>{speaking ? "Stop narration" : "Listen to Captain Byte"}</button>}
      </div>}
      <p className="text-xs opacity-70">Optional teaching assistance. No assessment or mastery credit.</p>
    </div>
  </details>;
}
