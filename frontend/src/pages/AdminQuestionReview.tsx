import { useCallback, useEffect, useMemo, useState, type ReactNode } from "react";
import {
  AlertTriangle,
  ArrowLeft,
  ArrowRight,
  Check,
  CheckCircle2,
  ClipboardCheck,
  EyeOff,
  FileCheck2,
  Fingerprint,
  Layers3,
  LockKeyhole,
  RotateCcw,
  ShieldCheck,
  X,
} from "lucide-react";
import { questionReviewApi, type ReviewRecord } from "../services/api/questionReview";

const PAGE_SIZE = 24;

function shortHash(value: string) {
  return value ? `${value.slice(0, 12)}…${value.slice(-8)}` : "Unavailable";
  }
function label(value: unknown, fallback = "Not mapped") {
  return typeof value === "string" && value.trim() ? value : fallback;
}
function Badge({ children, tone = "neutral" }: { children: ReactNode; tone?: "neutral" | "green" | "amber" | "red" }) {
  const colors = {
    neutral: "border-slate-200 bg-slate-50 text-slate-600",
    green: "border-emerald-200 bg-emerald-50 text-emerald-700",
    amber: "border-amber-200 bg-amber-50 text-amber-700",
    red: "border-rose-200 bg-rose-50 text-rose-700",
  };
  return <span className={`inline-flex items-center rounded-full border px-2.5 py-1 text-[11px] font-semibold ${colors[tone]}`}>{children}</span>;
}

function Stat({ label: title, value, detail }: { label: string; value: string | number; detail: string }) {
  return <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
    <p className="text-[11px] font-semibold uppercase tracking-[0.18em] text-slate-400">{title}</p>
    <p className="mt-2 text-2xl font-black tracking-tight text-slate-900">{value}</p>
    <p className="mt-1 text-xs text-slate-500">{detail}</p>
  </div>;
}

function ReviewCard({ record, selected, onSelect }: { record: ReviewRecord; selected: boolean; onSelect: () => void }) {
  const issues = record.mappings?.issues || [];
  const visualAvailable = record.visual_summary?.available === true || record.visual_summary?.status === "available" || record.visual_summary?.status === "QUESTION_BOUND_VERIFIED";
  return <button type="button" onClick={onSelect} className={`w-full text-left rounded-2xl border p-4 transition-all ${selected ? "border-emerald-500 bg-emerald-50/40 shadow-md ring-2 ring-emerald-100" : "border-slate-200 bg-white hover:border-emerald-300 hover:shadow-sm"}`}>
    <div className="flex items-start justify-between gap-3">
      <div className="min-w-0">
        <p className="truncate text-[11px] font-mono text-slate-400">{record.question_id || record.candidate_id}</p>
        <h3 className="mt-2 line-clamp-3 text-sm font-bold leading-5 text-slate-900">{record.statement || "Untitled question"}</h3>
      </div>
      {selected ? <CheckCircle2 size={18} className="shrink-0 text-emerald-600" /> : <ClipboardCheck size={17} className="shrink-0 text-slate-300" />}
    </div>
    <div className="mt-4 flex flex-wrap gap-2">
      <Badge tone={visualAvailable ? "green" : "amber"}>{visualAvailable ? "Visual bound" : "Visual review"}</Badge>
      <Badge tone={issues.length ? "amber" : "green"}>{issues.length ? `${issues.length} mapping issue${issues.length === 1 ? "" : "s"}` : "Mapped"}</Badge>
      <Badge>{record.test_case_counts?.total || 0} test cases</Badge>
    </div>
  </button>;
}

export default function AdminQuestionReview() {
  const [records, setRecords] = useState<ReviewRecord[]>([]);
  const [selected, setSelected] = useState<ReviewRecord | null>(null);
  const [domain, setDomain] = useState("");
  const [offset, setOffset] = useState(0);
  const [total, setTotal] = useState(0);
  const [bankVersion, setBankVersion] = useState("");
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notes, setNotes] = useState("");
  const [notice, setNotice] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const data = await questionReviewApi.list({ limit: PAGE_SIZE, offset, domain });
      setRecords(data.records || []);
      setTotal(data.pagination?.total || 0);
      setBankVersion(data.bank_version || "");
      setSelected((current) => {
        if (!current) return data.records?.[0] || null;
        return data.records?.find((record) => record.candidate_id === current.candidate_id) || data.records?.[0] || null;
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Question review could not be loaded.");
    } finally {
      setLoading(false);
    }
  }, [domain, offset]);

  useEffect(() => { void load(); }, [load]);

  const domains = useMemo(() => ["", ...Array.from(new Set(records.map((record) => label(record.mappings?.canonical_domain, "other"))).values()).filter(Boolean)], [records]);
  const selectedIssues = selected?.mappings?.issues || [];

  const submitDecision = async (decision: "approve" | "reject") => {
    if (!selected) return;
    if (decision === "reject" && !notes.trim()) {
      setError("Add a concise reason before rejecting this candidate.");
      return;
    }
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const response = await questionReviewApi.decide(selected.candidate_id, {
        payload_sha256: selected.payload_sha256,
        decision,
        notes: notes.trim() || undefined,
      });
      setNotice(response.duplicate ? "That exact decision was already recorded." : `Human ${decision} recorded for this payload version.`);
      setNotes("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "The review decision could not be recorded.");
    } finally {
      setBusy(false);
    }
  };

  return <main className="min-h-screen bg-[#f7faf8] px-4 py-8 text-slate-900 sm:px-6 lg:px-10">
    <div className="mx-auto max-w-[1500px]">
      <header className="mb-8 flex flex-col justify-between gap-5 lg:flex-row lg:items-end">
        <div>
          <div className="mb-3 inline-flex items-center gap-2 rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1.5 text-[11px] font-bold uppercase tracking-[0.18em] text-emerald-700"><ShieldCheck size={14} /> Founder review lane</div>
          <h1 className="text-3xl font-black tracking-tight sm:text-4xl">Question quality workbench<span className="text-emerald-600">.</span></h1>
          <p className="mt-2 max-w-2xl text-sm leading-6 text-slate-500">Review the exact versioned candidate before it can enter the trusted student catalog. Every decision is hash-bound and remains non-serving until release gates pass.</p>
        </div>
        <button type="button" onClick={() => void load()} disabled={loading} className="inline-flex items-center justify-center gap-2 rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-sm font-semibold text-slate-700 shadow-sm transition hover:border-emerald-300 disabled:opacity-50"><RotateCcw size={15} className={loading ? "animate-spin" : ""} /> Refresh queue</button>
      </header>

      <div className="mb-6 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <Stat label="Candidates" value={total.toLocaleString()} detail="Quarantined review inventory" />
        <Stat label="Page" value={`${Math.min(total, offset + 1)}–${Math.min(total, offset + records.length)}`} detail="Stable bounded slice" />
        <Stat label="Bank version" value={bankVersion || "—"} detail="Versioned file authority" />
        <Stat label="Serving state" value="0 live" detail="Review never publishes content" />
      </div>

      {error && <div role="alert" className="mb-5 flex items-start gap-3 rounded-2xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700"><AlertTriangle size={17} className="mt-0.5 shrink-0" /><span>{error}</span></div>}
      {notice && <div role="status" className="mb-5 flex items-start gap-3 rounded-2xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-700"><CheckCircle2 size={17} className="mt-0.5 shrink-0" /><span>{notice}</span></div>}

      <div className="mb-5 flex flex-wrap items-center gap-3 rounded-2xl border border-slate-200 bg-white p-3 shadow-sm">
        <label className="flex items-center gap-2 text-xs font-semibold text-slate-500">Domain
          <select value={domain} onChange={(event) => { setDomain(event.target.value); setOffset(0); }} className="rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm font-medium text-slate-700 focus:border-emerald-500 focus:outline-none">
            <option value="">All domains</option>
            {domains.filter(Boolean).map((item) => <option key={item} value={item}>{item}</option>)}
          </select>
        </label>
        <span className="ml-auto text-xs text-slate-400">Payloads, answers and private tests stay behind the review boundary.</span>
      </div>

      <div className="grid gap-6 xl:grid-cols-[minmax(320px,430px)_minmax(0,1fr)]">
        <section aria-label="Question review queue" className="space-y-3">
          {loading ? <div role="status" className="rounded-2xl border border-slate-200 bg-white p-12 text-center text-sm text-slate-500">Loading the versioned review queue…</div> : records.length === 0 ? <div className="rounded-2xl border border-slate-200 bg-white p-12 text-center text-sm text-slate-500">No candidates match this filter.</div> : records.map((record) => <ReviewCard key={record.candidate_id} record={record} selected={selected?.candidate_id === record.candidate_id} onSelect={() => { setSelected(record); setNotes(""); setNotice(""); }} />)}
          <div className="flex items-center justify-between rounded-2xl border border-slate-200 bg-white px-4 py-3 text-xs text-slate-500">
            <span>{total.toLocaleString()} candidates · {offset + 1}–{Math.min(total, offset + records.length)}</span>
            <div className="flex gap-2"><button type="button" aria-label="Previous page" disabled={offset === 0 || loading} onClick={() => setOffset((value) => Math.max(0, value - PAGE_SIZE))} className="rounded-lg border border-slate-200 p-2 disabled:opacity-40"><ArrowLeft size={14} /></button><button type="button" aria-label="Next page" disabled={offset + PAGE_SIZE >= total || loading} onClick={() => setOffset((value) => value + PAGE_SIZE)} className="rounded-lg border border-slate-200 p-2 disabled:opacity-40"><ArrowRight size={14} /></button></div>
          </div>
        </section>

        <section aria-label="Candidate detail" className="min-h-[620px] rounded-3xl border border-slate-200 bg-white shadow-sm">
          {!selected ? <div className="flex min-h-[620px] items-center justify-center p-10 text-center text-sm text-slate-500">Select a candidate to inspect its evidence.</div> : <>
            <div className="border-b border-slate-100 px-6 py-5 sm:px-8">
              <div className="flex flex-wrap items-start justify-between gap-3"><div><p className="font-mono text-[11px] text-slate-400">{selected.candidate_id}</p><h2 className="mt-2 text-2xl font-black tracking-tight">{selected.statement || "Untitled question"}</h2></div><Badge tone="amber"><LockKeyhole size={12} className="mr-1" /> Review only</Badge></div>
              <div className="mt-4 flex flex-wrap gap-2"><Badge>{label(selected.mappings?.canonical_domain, "Unmapped domain")}</Badge><Badge>{label(selected.mappings?.concept_id, "Unmapped concept")}</Badge><Badge>{label(selected.mappings?.pattern, "Pattern pending")}</Badge></div>
            </div>
            <div className="grid gap-6 px-6 py-6 sm:px-8 lg:grid-cols-[minmax(0,1fr)_260px]">
              <div className="space-y-6">
                {selected.options.length > 0 && <div><h3 className="mb-3 text-xs font-bold uppercase tracking-[0.16em] text-slate-400">Options</h3><div className="grid gap-2 sm:grid-cols-2">{selected.options.map((option, index) => <div key={`${String(option)}-${index}`} className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2.5 text-sm text-slate-700"><span className="mr-2 font-mono text-xs text-slate-400">{String.fromCharCode(65 + index)}</span>{String(option)}</div>)}</div></div>}
                <div><h3 className="mb-3 text-xs font-bold uppercase tracking-[0.16em] text-slate-400">Progressive hints</h3>{selected.hints.length ? <ol className="space-y-2">{selected.hints.map((hint, index) => <li key={`${hint}-${index}`} className="flex gap-3 rounded-xl border border-slate-100 bg-slate-50 px-3 py-2.5 text-sm text-slate-600"><span className="font-mono text-xs text-emerald-600">0{index + 1}</span><span>{hint}</span></li>)}</ol> : <p className="rounded-xl border border-amber-100 bg-amber-50 px-3 py-3 text-sm text-amber-700">No progressive hints are currently recorded.</p>}</div>
                <div><h3 className="mb-3 text-xs font-bold uppercase tracking-[0.16em] text-slate-400">Explanation currently in bank</h3><p className="whitespace-pre-wrap rounded-xl border border-slate-100 bg-slate-50 px-4 py-3 text-sm leading-6 text-slate-700">{selected.explanation || "No explanation recorded."}</p></div>
              </div>
              <aside className="space-y-4">
                <div className="rounded-2xl border border-slate-200 bg-slate-50 p-4"><h3 className="flex items-center gap-2 text-xs font-bold uppercase tracking-[0.14em] text-slate-500"><Fingerprint size={14} /> Payload identity</h3><p className="mt-3 break-all font-mono text-[11px] leading-5 text-slate-600">{selected.payload_sha256}</p><p className="mt-2 text-xs text-slate-400">{shortHash(selected.payload_sha256)}</p></div>
                <div className="rounded-2xl border border-slate-200 bg-white p-4"><h3 className="flex items-center gap-2 text-xs font-bold uppercase tracking-[0.14em] text-slate-500"><FileCheck2 size={14} /> Evidence surface</h3><dl className="mt-3 space-y-2 text-xs"><div className="flex justify-between gap-3"><dt className="text-slate-500">Visible tests</dt><dd className="font-bold text-slate-800">{selected.test_case_counts.visible}</dd></div><div className="flex justify-between gap-3"><dt className="text-slate-500">Private tests</dt><dd className="font-bold text-slate-800">{selected.test_case_counts.hidden}</dd></div><div className="flex justify-between gap-3"><dt className="text-slate-500">Visual steps</dt><dd className="font-bold text-slate-800">{String(selected.visual_summary?.step_count ?? "—")}</dd></div></dl></div>
                <div className="rounded-2xl border border-slate-200 bg-white p-4"><h3 className="flex items-center gap-2 text-xs font-bold uppercase tracking-[0.14em] text-slate-500"><Layers3 size={14} /> Mapping health</h3>{selectedIssues.length ? <ul className="mt-3 space-y-2 text-xs text-amber-700">{selectedIssues.slice(0, 5).map((issue) => <li key={issue} className="flex gap-2"><AlertTriangle size={13} className="mt-0.5 shrink-0" />{issue}</li>)}</ul> : <p className="mt-3 text-xs text-emerald-700">Canonical mapping is complete.</p>}</div>
              </aside>
            </div>
            <div className="border-t border-slate-100 bg-slate-50/70 px-6 py-5 sm:px-8">
              <div className="mb-3 flex items-center gap-2 text-xs font-bold uppercase tracking-[0.14em] text-slate-500"><EyeOff size={14} /> Record a human review decision</div>
              <p className="mb-3 text-xs leading-5 text-slate-500">Approval records that this exact hash was reviewed. It does not mark the question trusted, publish it, or bypass automated gates.</p>
              <textarea value={notes} onChange={(event) => setNotes(event.target.value)} rows={3} placeholder="Optional approval note, or required rejection reason…" className="mb-3 w-full resize-y rounded-xl border border-slate-200 bg-white px-3 py-2.5 text-sm text-slate-700 outline-none transition focus:border-emerald-500 focus:ring-2 focus:ring-emerald-100" />
              <div className="flex flex-wrap gap-2"><button type="button" disabled={busy} onClick={() => void submitDecision("approve")} className="inline-flex items-center gap-2 rounded-xl bg-emerald-700 px-4 py-2.5 text-sm font-bold text-white transition hover:bg-emerald-800 disabled:opacity-50"><Check size={16} /> Approve for review record</button><button type="button" disabled={busy} onClick={() => void submitDecision("reject")} className="inline-flex items-center gap-2 rounded-xl border border-rose-200 bg-white px-4 py-2.5 text-sm font-bold text-rose-700 transition hover:bg-rose-50 disabled:opacity-50"><X size={16} /> Reject with reason</button></div>
            </div>
          </>}
        </section>
      </div>
    </div>
  </main>;
}
