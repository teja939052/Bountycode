import { useEffect, useState } from "react";

export function AuthoredText({ text }: { text: string }) {
  return <>{text.split(/(\*\*[^*\n]+\*\*)/g).map((part, i) =>
    part.startsWith("**") && part.endsWith("**") && part.length > 4
      ? <strong key={i} className="rounded bg-[var(--bc-brand-soft)] px-0.5 font-semibold text-[var(--bc-ink)]">{part.slice(2, -2)}</strong>
      : part
  )}</>;
}

/** Session-only study marks; never assessment evidence or account persistence. */
export default function NotebookText({ text }: { text: string }) {
  const paragraphs = text.split(/\n\s*\n/).map(p => p.trim()).filter(Boolean);
  const [marked, setMarked] = useState<number[]>([]);
  useEffect(() => setMarked([]), [text]);
  return <div className="space-y-3">
    {paragraphs.map((paragraph, i) => <div key={i} className="flex items-start gap-2">
      <p className={`min-w-0 flex-1 whitespace-pre-wrap text-sm leading-7 ${marked.includes(i) ? "rounded bg-[var(--bc-brand-soft)]" : ""}`}><AuthoredText text={paragraph}/></p>
      <button type="button" aria-label={`Mark paragraph ${i + 1} for this session`} aria-pressed={marked.includes(i)} onClick={() => setMarked(old => old.includes(i) ? old.filter(n => n !== i) : [...old, i])} className="min-h-11 shrink-0 rounded border border-[var(--bc-border)] px-2 text-xs">{marked.includes(i) ? "Marked" : "Mark"}</button>
    </div>)}
    {marked.length > 0 && <p className="text-xs text-[var(--bc-ink-secondary)]">Study marks are temporary and do not affect mastery.</p>}
  </div>;
}
