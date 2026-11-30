import { useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import { ArrowLeft } from "lucide-react";
import PatternTracer from "../components/interactivity/PatternTracer";
import ExplainAloud from "../components/interactivity/ExplainAloud";
import useReducedMotion from "../hooks/useReducedMotion";
import { requestWithRetry } from "../services/api/request.ts";
import Spinner from "../components/ui/Spinner";

/**
 * Two Pointers end-to-end learning pilot.
 *
 * ONE complete learner-facing vertical slice for the Two Pointers skill:
 * skill entry → interactive lesson (7 beats) → server-authoritative practice
 * → bounded assessment → evidence-based diagnosis → targeted repair → distinct retest.
 *
 * Session lifecycle: the server generates ONE assessment_session_id at skill
 * entry and the client echoes it on every subsequent activity call. Retries
 * reuse the same idempotency key. A new authorized session gets a fresh UUID.
 * No client-invented sessions or encounters.
 */
const SKILL_ID = "dsa.two_pointers";
const STORE_KEY = "tp.step.v1";

type MCQ = { id: string; q: string; code?: string; options: string[] };

const PREDICT: MCQ = {
  id: "tp-predict",
  q: "Trace it first — after `s = nums[l] + nums[r]`, if `s < target`, what should happen?",
  options: ["Move l right (l += 1)", "Move r left (r -= 1)", "Stop and return", "Reset both pointers"],
};

const BREAK: MCQ = {
  id: "tp-break",
  q: "This code misses [1,2] on [2,7,11,15], target=9. What broke?",
  code: "while l < r:\n    s = nums[l] + nums[r]\n    if s == target: return [l, r]\n    l += 1\n    r -= 1",
  options: [
    "Returns 0-indexed instead of 1-indexed ([l+1, r+1])",
    "Moves both pointers every iteration — skips valid pairs",
    "Should use a hash map instead",
    "Loop should be while l <= r",
  ],
};

const DEBUG: MCQ = {
  id: "tp-debug",
  q: "Fix it — after computing `s`, which line goes inside `if s < target`?",
  options: ["l += 1", "r -= 1", "return [l, r]", "break"],
};

const TRANSFER: MCQ = {
  id: "tp-transfer",
  q: "New disguise: Container With Most Water. Which pointer moves when height[l] < height[r]?",
  options: ["Move l (the shorter wall)", "Move r (the taller wall)", "Move both", "Neither"],
};

const STAGES = ["Entry", "Feel", "Discover", "Predict", "Build", "Break", "Debug", "Transfer", "Prove", "Result"] as const;

function MCQBlock({ mcq, picked, setPicked, revealed, feedback, onCheck }: { mcq: MCQ; picked: number | null; setPicked: (i: number) => void; revealed: boolean; feedback?: { correct: boolean; explanation: string }; onCheck: () => void }) {
  return (
    <div className="rounded-3xl border border-default bg-card p-5">
      <p className="text-[15px] font-semibold text-text-primary leading-snug">{mcq.q}</p>
      {mcq.code && (
        <pre className="mt-3 rounded-xl bg-slate-100 p-3 font-mono text-[12px] leading-relaxed text-cyan-600 overflow-x-auto">{mcq.code}</pre>
      )}
      <div className="mt-3 space-y-2">
        {mcq.options.map((o, i) => {
          const isRight = revealed && feedback?.correct && picked === i;
          const isWrongPick = revealed && picked === i && !feedback?.correct;
          return (
            <button
              key={i}
              onClick={() => !revealed && setPicked(i)}
              disabled={revealed}
              className={`min-h-[48px] w-full rounded-xl border px-3 py-3 text-left text-sm transition-colors ${
                isRight
                  ? "border-emerald-500 bg-emerald-50 font-semibold"
                  : isWrongPick
                    ? "border-red-400 bg-red-50"
                    : picked === i
                      ? "border-primary/60 bg-primary/5"
                      : "border-black/10 bg-white"
              }`}
            >
              {o}
            </button>
          );
        })}
      </div>
      {revealed && feedback && (
        <p className={`mt-2 text-[13px] ${feedback.correct ? "text-emerald-700" : "text-red-600"}`}>
          {feedback.correct ? "Correct. " : "Not quite. "}{feedback.explanation}
        </p>
      )}
      {!revealed && picked !== null && (
        <button onClick={onCheck} className="mt-3 min-h-[40px] rounded-xl bg-primary px-4 py-2 text-sm font-semibold text-white transition-colors hover:bg-primary/90">
          Check decision
        </button>
      )}
    </div>
  );
}

function CodeEditor({ label, starter, onSubmit }: { label: string; starter: string; onSubmit: (code: string) => void }) {
  const [code, setCode] = useState(starter);
  const [verdict, setVerdict] = useState<"idle" | "correct" | "wrong" | "submitting">("idle");

  const handleSubmit = async () => {
    setVerdict("submitting");
    await onSubmit(code);
  };

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <span className="font-mono text-xs text-text-muted">{label}</span>
        <span className={`font-mono text-xs ${verdict === "correct" ? "text-emerald-700" : verdict === "wrong" ? "text-red-600" : "text-text-muted"}`}>
          {verdict === "submitting" ? "Submitting…" : verdict === "correct" ? "Recorded" : "Ready"}
        </span>
      </div>
      <textarea
        value={code}
        onChange={(e) => setCode(e.target.value)}
        className="w-full rounded-xl border border-black/10 bg-slate-50 p-4 font-mono text-[12px] leading-relaxed text-gray-700 focus:border-primary focus:outline-none min-h-[200px]"
        rows={10}
        spellCheck={false}
      />
      <button
        disabled={verdict === "submitting"}
        onClick={handleSubmit}
        className="min-h-[40px] rounded-xl bg-primary px-4 py-2 text-white font-semibold text-sm hover:bg-primary/90 disabled:opacity-50 transition-colors"
      >
        Submit to server
      </button>
      {verdict === "correct" && (
        <p className="text-[11px] text-emerald-700 mt-1">Evidence recorded via canonical record_activity() path.</p>
      )}
    </div>
  );
}

export default function TwoPointersMission() {
  const navigate = useNavigate();
  const reduced = useReducedMotion();
  const [stage, setStage] = useState<number>(0);
  const [answers, setAnswers] = useState<Record<string, number>>({});
  const [revealed, setRevealed] = useState<Record<string, boolean>>({});
  const [feedback, setFeedback] = useState<Record<string, { correct: boolean; explanation: string }>>({});
  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [skillData, setSkillData] = useState<any>(null);
  const [journeyResult, setJourneyResult] = useState<any>(null);
  const [assessmentCode, setAssessmentCode] = useState("");

  const attemptKey = useRef(
    typeof crypto !== "undefined" && "randomUUID" in crypto ? crypto.randomUUID() : `${Date.now()}-${Math.random().toString(36).slice(2)}`,
  );
  const startRef = useRef(Date.now());

  // ── Skill entry: fetch server-authorized session + content ──
  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const data = await requestWithRetry("/api/v1/two-pointers/skill");
        if (!cancelled) setSkillData(data);
      } catch (e) {
        if (!cancelled) setSubmitError(e instanceof Error ? e.message : "Could not load skill content");
      }
    })();
    return () => { cancelled = true; };
  }, []);

  const assessment_session_id = skillData?.assessment_session_id;

  const checkMCQ = async (n: number) => {
    const mcqMap: Record<number, MCQ> = { 3: PREDICT, 5: BREAK, 6: DEBUG, 7: TRANSFER };
    const mcq = mcqMap[n];
    if (!mcq) return true;
    if (answers[mcq.id] == null) return false;
    if (revealed[mcq.id]) return true;
    if (!assessment_session_id) return false;
    try {
      const result = await requestWithRetry("/api/v1/two-pointers/interaction/check", {
        method: "POST",
        body: JSON.stringify({
          assessment_session_id,
          interaction_id: mcq.id,
          choice: answers[mcq.id],
        }),
      });
      setFeedback((f) => ({ ...f, [mcq.id]: result }));
      setRevealed((r) => ({ ...r, [mcq.id]: true }));
    } catch (e) {
      setSubmitError(e instanceof Error ? e.message : "Could not check this decision");
      return false;
    }
    return true;
  };

  const next = async () => {
    if (!(await checkMCQ(stage))) return;
    setStage((s) => Math.min(s + 1, STAGES.length - 1));
    window.scrollTo({ top: 0, behavior: reduced ? "auto" : "smooth" });
  };

  // ── Practice submit: server-authoritative grading via record_activity ──
  const submitPractice = async (submittedAnswer: string) => {
    if (!assessment_session_id) return;
    if (submitting) return;
    setSubmitting(true);
    setSubmitError(null);
    try {
      const res = await requestWithRetry("/api/v1/two-pointers/practice", {
        method: "POST",
        body: JSON.stringify({
          assessment_session_id,
          question_id: skillData?.practice_problem?.id,
          submitted_answer: submittedAnswer,
          idempotency_key: attemptKey.current,
          hints_used: 0,
          attempt_number: 1,
          time_spent_seconds: Math.round((Date.now() - startRef.current) / 1000),
          activity_type: "practice",
        }),
      });
      setJourneyResult((j) => ({ ...j, practice: res }));
      next();
    } catch (e) {
      setSubmitError(e instanceof Error ? e.message : "Could not record practice attempt");
    } finally {
      setSubmitting(false);
    }
  };

  // ── Assessment submit ──
  const submitAssess = async (submittedAnswer: string) => {
    if (!assessment_session_id) return;
    if (submitting) return;
    setSubmitting(true);
    setSubmitError(null);
    setAssessmentCode(submittedAnswer);
    try {
      const res = await requestWithRetry("/api/v1/two-pointers/assess", {
        method: "POST",
        body: JSON.stringify({
          assessment_session_id,
          question_id: skillData?.assessment_problem?.id,
          submitted_answer: submittedAnswer,
          idempotency_key: `${attemptKey.current}-assess`,
          hints_used: 0,
          attempt_number: 1,
          time_spent_seconds: 0,
        }),
      });
      setJourneyResult((j) => ({ ...j, assess: res }));
      setStage(9); // go to Result
    } catch (e) {
      setSubmitError(e instanceof Error ? e.message : "Could not submit assessment");
    } finally {
      setSubmitting(false);
    }
  };

  // ── Diagnosis ──
  const submitDiagnose = async (submittedAnswer: string) => {
    if (!assessment_session_id) return;
    if (submitting) return;
    setSubmitting(true);
    setSubmitError(null);
    try {
      const res = await requestWithRetry("/api/v1/two-pointers/diagnose", {
        method: "POST",
        body: JSON.stringify({
          assessment_session_id,
          question_id: skillData?.assessment_problem?.id,
          submitted_answer: submittedAnswer,
          idempotency_key: `${attemptKey.current}-diagnose`,
          hints_used: 0,
          attempt_number: 1,
          time_spent_seconds: 0,
        }),
      });
      setJourneyResult((j) => ({ ...j, diagnose: res }));
    } catch (e) {
      setSubmitError(e instanceof Error ? e.message : "Could not run diagnosis");
    } finally {
      setSubmitting(false);
    }
  };

  // ── Repair start ──
  const startRepair = async (gapCode: string) => {
    if (!assessment_session_id) return;
    if (submitting) return;
    setSubmitting(true);
    setSubmitError(null);
    try {
      const res = await requestWithRetry("/api/v1/two-pointers/repair", {
        method: "POST",
        body: JSON.stringify({
          assessment_session_id,
          gap_code: gapCode,
          idempotency_key: `${attemptKey.current}-repair`,
        }),
      });
      setJourneyResult((j) => ({ ...j, repair: res }));
    } catch (e) {
      setSubmitError(e instanceof Error ? e.message : "Could not start repair");
    } finally {
      setSubmitting(false);
    }
  };

  // ── Retest ──
  const submitRetest = async (submittedAnswer: string) => {
    if (!assessment_session_id) return;
    if (submitting) return;
    setSubmitting(true);
    setSubmitError(null);
    try {
      const res = await requestWithRetry("/api/v1/two-pointers/retest", {
        method: "POST",
        body: JSON.stringify({
          assessment_session_id,
          question_id: skillData?.retest_problem?.id,
          submitted_answer: submittedAnswer,
          idempotency_key: `${attemptKey.current}-retest`,
          hints_used: 0,
          attempt_number: 1,
          time_spent_seconds: 0,
        }),
      });
      setJourneyResult((j) => ({ ...j, retest: res }));
    } catch (e) {
      setSubmitError(e instanceof Error ? e.message : "Could not submit retest");
    } finally {
      setSubmitting(false);
    }
  };

  if (!skillData) {
    return (
      <div className="min-h-screen bg-base p-4">
        <Spinner />
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-base px-4 pb-28 pt-4 md:pb-12">
      <div className="mx-auto w-full max-w-xl space-y-4">
        <div className="flex items-center justify-between gap-2">
          <Link to="/journey" className="inline-flex min-h-[44px] items-center gap-1 font-mono text-xs text-text-muted">
            <ArrowLeft size={14} /> Journey
          </Link>
          <span className="font-mono text-[11px] text-text-muted">
            {STAGES[stage]} · {stage + 1}/{STAGES.length}
          </span>
        </div>

        <div className="h-2 overflow-hidden rounded-full bg-black/10" role="progressbar" aria-valuenow={stage + 1} aria-valuemin={1} aria-valuemax={STAGES.length}>
          <motion.div
            className="h-full rounded-full bg-gradient-to-r from-cyan-500 to-blue-400"
            animate={{ width: `${((stage + 1) / STAGES.length) * 100}%` }}
            transition={reduced ? { duration: 0 } : { type: "spring", stiffness: 120, damping: 20 }}
          />
        </div>

        <div className="flex gap-1.5 overflow-x-auto pb-1" aria-label="Stages">
          {STAGES.map((s, i) => (
            <button
              key={s}
              onClick={() => i <= stage && setStage(i)}
              className={`shrink-0 rounded-full px-2.5 py-1.5 font-mono text-[10px] ${
                i === stage ? "bg-slate-100 text-slate-900" : i < stage ? "bg-cyan-100 text-cyan-800" : "bg-black/5 text-text-muted"
              }`}
            >
              {s}
            </button>
          ))}
        </div>

        {submitError && (
          <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-red-800 text-sm">
            {submitError}
          </div>
        )}

        {/* ── Entry: mission briefing ── */}
        {stage === 0 && (
          <section className="rounded-3xl border border-cyan-200/60 bg-[#F0FDFF] p-5 shadow-sm">
            <p className="font-mono text-[10px] uppercase tracking-[0.2em] text-[#059669]">⚡ Two Pointers Pilot</p>
            <h1 className="font-display mt-1 text-3xl font-black text-gray-900">{skillData.lesson.title}</h1>
            <p className="mt-2 text-sm leading-relaxed text-gray-600">{skillData.lesson.why_this_matters}</p>
            <div className="mt-3 flex flex-wrap gap-2 font-mono text-[11px] text-gray-500">
              <span className="rounded-full border border-black/10 bg-white px-2.5 py-1">⏱ ~20 min</span>
              <span className="rounded-full border border-black/10 bg-white px-2.5 py-1">🎯 {skillData.skill_id}</span>
              <span className="rounded-full border border-black/10 bg-white px-2.5 py-1">◆ server-awarded XP</span>
              <span className="rounded-full border border-black/10 bg-white px-2.5 py-1">✓ TRUSTED content</span>
            </div>
            <button onClick={next} className="mt-4 inline-flex min-h-[44px] items-center justify-center rounded-xl bg-primary px-5 py-2 text-white font-semibold hover:bg-primary/90 transition-colors">
              Start lesson
            </button>
          </section>
        )}

        {/* ── Feel ── */}
        {stage === 1 && (
          <section className="rounded-3xl border border-default bg-card p-5">
            <h2 className="font-display text-xl font-black">Feel — why this matters</h2>
            <p className="mt-2 text-sm text-text-muted">{skillData.lesson.why_this_matters}</p>
            <div className="mt-4 space-y-2">
              {skillData.lesson.recognition_signals?.map((s: string, i: number) => (
                <div key={i} className="flex items-start gap-2 text-sm text-text-muted">
                  <span className="mt-0.5">▹</span> {s}
                </div>
              ))}
            </div>
            <button onClick={next} className="mt-5 inline-flex min-h-[44px] items-center justify-center rounded-xl bg-primary px-5 py-2 text-white font-semibold hover:bg-primary/90 transition-colors">
              Next → Discover
            </button>
          </section>
        )}

        {/* ── Discover ── */}
        {stage === 2 && (
          <section className="rounded-3xl border border-default bg-card p-5">
            <h2 className="font-display text-xl font-black">Discover — the mental model</h2>
            <p className="mt-2 text-sm text-text-muted">{skillData.lesson.mental_model}</p>
            <div className="mt-4">
              <ExplainAloud />
            </div>
            <button onClick={next} className="mt-5 inline-flex min-h-[44px] items-center justify-center rounded-xl bg-primary px-5 py-2 text-white font-semibold hover:bg-primary/90 transition-colors">
              Next → Predict
            </button>
          </section>
        )}

        {/* ── Predict ── */}
        {[3].includes(stage) && (
          <section className="rounded-3xl border border-default bg-card p-5">
            <h2 className="font-display text-xl font-black">Predict — no running it first</h2>
            <MCQBlock mcq={PREDICT} picked={answers[PREDICT.id] ?? null} setPicked={(i) => setAnswers((a) => ({ ...a, [PREDICT.id]: i }))} revealed={!!revealed[PREDICT.id]} feedback={feedback[PREDICT.id]} onCheck={() => { void checkMCQ(3); }} />
            <button onClick={next} className="mt-5 inline-flex min-h-[44px] items-center justify-center rounded-xl bg-primary px-5 py-2 text-white font-semibold hover:bg-primary/90 transition-colors">
              Next → Build
            </button>
          </section>
        )}

        {/* ── Build ── */}
        {stage === 4 && (
          <section className="rounded-3xl border border-default bg-card p-5">
            <h2 className="font-display text-xl font-black">Build — implement two_sum_sorted</h2>
            <p className="mt-2 text-sm text-text-muted">
              Write the two-pointer solution on a sorted array. Return 1-indexed [l+1, r+1].
            </p>
            <div className="mt-3">
              <CodeEditor
                label="two_sum_sorted"
                starter={`def two_sum_sorted(nums, target):
    l, r = 0, len(nums) - 1
    while l < r:
        s = nums[l] + nums[r]
        if s == target:
            return [l+1, r+1]
        if s < target:
            l += 1
        else:
            r -= 1
    return []`}
                onSubmit={submitPractice}
              />
            </div>
            <button onClick={next} className="mt-5 inline-flex min-h-[44px] items-center justify-center rounded-xl bg-primary px-5 py-2 text-white font-semibold hover:bg-primary/90 transition-colors">
              Next → Break
            </button>
          </section>
        )}

        {/* ── Break ── */}
        {[5].includes(stage) && (
          <section className="rounded-3xl border border-default bg-card p-5">
            <h2 className="font-display text-xl font-black">Break — find the bug</h2>
            <MCQBlock mcq={BREAK} picked={answers[BREAK.id] ?? null} setPicked={(i) => setAnswers((a) => ({ ...a, [BREAK.id]: i }))} revealed={!!revealed[BREAK.id]} feedback={feedback[BREAK.id]} onCheck={() => { void checkMCQ(5); }} />
            <button onClick={next} className="mt-5 inline-flex min-h-[44px] items-center justify-center rounded-xl bg-primary px-5 py-2 text-white font-semibold hover:bg-primary/90 transition-colors">
              Next → Debug
            </button>
          </section>
        )}

        {/* ── Debug ── */}
        {[6].includes(stage) && (
          <section className="rounded-3xl border border-default bg-card p-5">
            <h2 className="font-display text-xl font-black">Debug — fix it</h2>
            <MCQBlock mcq={DEBUG} picked={answers[DEBUG.id] ?? null} setPicked={(i) => setAnswers((a) => ({ ...a, [DEBUG.id]: i }))} revealed={!!revealed[DEBUG.id]} feedback={feedback[DEBUG.id]} onCheck={() => { void checkMCQ(6); }} />
            <button onClick={next} className="mt-5 inline-flex min-h-[44px] items-center justify-center rounded-xl bg-primary px-5 py-2 text-white font-semibold hover:bg-primary/90 transition-colors">
              Next → Transfer
            </button>
          </section>
        )}

        {/* ── Transfer ── */}
        {[7].includes(stage) && (
          <section className="rounded-3xl border border-default bg-card p-5">
            <h2 className="font-display text-xl font-black">Transfer — new disguise (Container Crisis)</h2>
            <MCQBlock mcq={TRANSFER} picked={answers[TRANSFER.id] ?? null} setPicked={(i) => setAnswers((a) => ({ ...a, [TRANSFER.id]: i }))} revealed={!!revealed[TRANSFER.id]} feedback={feedback[TRANSFER.id]} onCheck={() => { void checkMCQ(7); }} />
            <button onClick={next} className="mt-5 inline-flex min-h-[44px] items-center justify-center rounded-xl bg-primary px-5 py-2 text-white font-semibold hover:bg-primary/90 transition-colors">
              Next → Prove (Assessment)
            </button>
          </section>
        )}

        {/* ── Prove / Assessment ── */}
        {stage === 8 && (
          <section className="rounded-3xl border border-default bg-card p-5">
            <h2 className="font-display text-xl font-black">Prove — bounded assessment</h2>
            <p className="mt-2 text-sm text-text-muted">
              Solve Container With Most Water. This is a distinct question — transfer evidence, not repetition.
            </p>
            <div className="mt-3">
              <CodeEditor
                label="max_area"
                starter={`def max_area(height):
    l, r = 0, len(height) - 1
    best = 0
    while l < r:
        best = max(best, (r - l) * min(height[l], height[r]))
        if height[l] < height[r]:
            l += 1
        else:
            r -= 1
    return best`}
                onSubmit={submitAssess}
              />
            </div>
          </section>
        )}

        {/* ── Result ── */}
        {stage === 9 && journeyResult && (
          <section className="rounded-3xl border border-emerald-200/60 bg-[#F0FDF4] p-5 shadow-sm">
            <h2 className="font-display text-2xl font-black text-gray-900">Mission Complete ✓</h2>
            <p className="mt-2 text-sm text-text-muted">
              Evidence recorded through canonical record_activity() path.
            </p>
            <div className="mt-4 space-y-2 text-sm font-mono text-text-muted">
              <div>Practice: {journeyResult.practice?.recorded ? "recorded" : "pending"}</div>
              <div>Assessment: {journeyResult.assess?.recorded ? "recorded" : "pending"}</div>
              {journeyResult.diagnose && (
                <div>Diagnosis: {journeyResult.diagnose.diagnosis_codes?.join(", ") || "none"}</div>
              )}
              {journeyResult.repair && (
                <div>Repair: {journeyResult.repair.repair_id} — {journeyResult.repair.gap_code}</div>
              )}
              {journeyResult.retest && (
                <div>Retest: {journeyResult.retest.passed ? "mastery evidence recorded" : "needs another repair"}</div>
              )}
            </div>
            {!journeyResult.diagnose && (
              <button
                onClick={() => { void submitDiagnose(assessmentCode); }}
                disabled={submitting}
                className="mt-5 inline-flex min-h-[44px] items-center justify-center rounded-xl border border-primary bg-white px-5 py-2 text-sm font-semibold text-primary disabled:opacity-50"
              >
                Diagnose my gap
              </button>
            )}
            {journeyResult.diagnose && !journeyResult.repair && (
              <div className="mt-5 rounded-2xl border border-amber-200 bg-amber-50 p-4">
                <p className="text-sm font-semibold text-amber-950">Targeted repair: {journeyResult.diagnose.gap_primary}</p>
                <p className="mt-1 text-xs leading-relaxed text-amber-900">The next activity is selected from the demonstrated gap, not from a generic retry.</p>
                <button
                  onClick={() => { void startRepair(journeyResult.diagnose.gap_primary); }}
                  disabled={submitting}
                  className="mt-3 inline-flex min-h-[40px] items-center justify-center rounded-xl bg-amber-600 px-4 py-2 text-sm font-semibold text-white disabled:opacity-50"
                >
                  Start repair
                </button>
              </div>
            )}
            {journeyResult.repair && !journeyResult.retest && (
              <div className="mt-5 rounded-2xl border border-cyan-200 bg-cyan-50 p-4">
                <p className="mb-3 text-sm font-semibold text-cyan-950">Retest with a new transfer problem</p>
                <CodeEditor
                  label="container_transfer_retest"
                  starter={`def max_area(height):\n    l, r = 0, len(height) - 1\n    best = 0\n    while l < r:\n        best = max(best, (r - l) * min(height[l], height[r]))\n        if height[l] < height[r]:\n            l += 1\n        else:\n            r -= 1\n    return best`}
                  onSubmit={submitRetest}
                />
              </div>
            )}
            <Link to="/journey" className="mt-5 inline-flex min-h-[44px] items-center justify-center rounded-xl bg-primary px-5 py-2 text-white font-semibold hover:bg-primary/90 transition-colors">
              Return to journey
            </Link>
          </section>
        )}
      </div>
    </div>
  );
}
