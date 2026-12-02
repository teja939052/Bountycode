import { useCallback, useEffect, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { ArrowRight, Clock, CheckCircle, XCircle, RotateCcw, Bot, Sparkles, Target, AlertCircle } from "lucide-react";
import api from "@/services/api";
import { Mentor } from "@/design-system/Mentor";
import { Button } from "@/design-system/Button";
import { Card } from "@/design-system/Card";
import useReducedMotion from "@/hooks/useReducedMotion";

type MisconceptionMatch = {
  misconception_id: string;
  name: string;
  subject: string;
  confidence: number;
  matched_evidence: string[];
  diagnostic_question: string;
  counterexample: string;
  targeted_explanation: string;
  repair_activity: string;
  unfamiliar_retest: string;
  resolution_criteria: string[];
};

type RepairStep = {
  step: number;
  kind: string;
  title: string;
  description: string;
  evidence_required: string[];
};

export default function MistakeNotebook() {
  const reduced = useReducedMotion();
  const [mistakes, setMistakes] = useState<MisconceptionMatch[]>([]);
  const [mistakeDetail, setMistakeDetail] = useState<MisconceptionMatch | null>(null);
  const [repairPlan, setRepairPlan] = useState<RepairStep[] | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [activeTab, setActiveTab] = useState<"mistakes" | "repairs">("mistakes");
  const [resolving, setResolving] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    loadMistakes();
    return () => { cancelled = true; };
  }, []);

  const loadMistakes = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const data = await api.misconception.list();
      const matches = (data.matches || []).map((m: any) => ({
        misconception_id: m.misconception_id,
        name: m.name,
        subject: m.subject,
        confidence: m.confidence || 0,
        matched_evidence: m.matched_evidence || [],
        diagnostic_question: m.diagnostic_question,
        counterexample: m.counterexample,
        targeted_explanation: m.targeted_explanation,
        repair_activity: m.repair_activity,
        unfamiliar_retest: m.unfamiliar_retest,
        resolution_criteria: m.resolution_criteria || [],
      }));
      setMistakes(matches);
    } catch (err: any) {
      setError(err.message || "Failed to load mistakes");
    } finally {
      setLoading(false);
    }
  }, []);

  const loadRepairPlan = useCallback(async (misconception: MisconceptionMatch) => {
    setLoading(true);
    setError("");
    setMistakeDetail(misconception);
    try {
      const data = await api.misconception.repairPlan({
        user_id: "current_user",
        skill_id: misconception.subject || "coding",
        misconception_code: misconception.misconception_id,
        student_context: {},
      });
      const steps = (data.steps || []).map((s: any) => ({
        step: s.step,
        kind: s.kind,
        title: s.title,
        description: s.description,
        evidence_required: s.evidence_required || [],
      }));
      setRepairPlan(steps);
    } catch (err: any) {
      setError(err.message || "Failed to load repair plan");
    } finally {
      setLoading(false);
    }
  }, []);

  const verifyResolution = useCallback(async (misconceptionId: string) => {
    setResolving(misconceptionId);
    try {
      const data = await api.misconception.verifyResolution({
        user_id: "current_user",
        skill_id: mistakeDetail?.subject || "coding",
        misconception_code: misconceptionId,
        retest_passed: true,
        retest_unassisted: true,
      });
      if (data.resolved) {
        setMistakes((prev) => prev.filter((m) => m.misconception_id !== misconceptionId));
        setMistakeDetail(null);
        setRepairPlan(null);
      }
    } catch (err: any) {
      setError(err.message || "Failed to verify resolution");
    } finally {
      setResolving(null);
    }
  }, [mistakeDetail]);

  const statusColor = (confidence: number) => {
    if (confidence >= 0.8) return "text-brand-coral";
    if (confidence >= 0.6) return "text-brand-secondary";
    return "text-brand-muted";
  };

  return (
    <motion.div
      initial={reduced ? {} : { opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      className="min-h-screen bg-canvas py-6 px-4 md:px-8"
    >
      <div className="max-w-5xl mx-auto">
        <div className="flex items-center justify-between mb-8">
          <div>
            <h1 className="text-2xl font-bold text-text-primary mb-1">Mistake Notebook</h1>
            <p className="text-sm text-text-muted">
              Review your mistakes, complete targeted repairs, and verify understanding with independent retests.
            </p>
          </div>
          <Button variant="outline" size="sm" onClick={loadMistakes}>
            <RotateCcw size={14} className="mr-2" /> Refresh
          </Button>
        </div>

        {error && (
          <div className="mb-6 p-4 rounded-xl border border-brand-coral/20 bg-brand-coral-pale text-sm text-brand-coral">
            {error}
          </div>
        )}

        <div className="flex gap-1 mb-6">
          <button
            onClick={() => setActiveTab("mistakes")}
            className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
              activeTab === "mistakes"
                ? "bg-brand-primary text-white"
                : "bg-brand-bg text-brand-muted border border-brand-primary/10 hover:bg-brand-bg"
            }`}
          >
            Mistakes ({mistakes.length})
          </button>
          <button
            onClick={() => setActiveTab("repairs")}
            className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
              activeTab === "repairs"
                ? "bg-brand-primary text-white"
                : "bg-brand-bg text-brand-muted border border-brand-primary/10 hover:bg-brand-bg"
            }`}
          >
            Active Repairs
          </button>
        </div>

        {activeTab === "mistakes" ? (
          <div className="space-y-4">
            {mistakes.length === 0 && !loading && (
              <Card interactive={false} className="text-center py-12">
                <div className="flex flex-col items-center gap-3">
                  <AlertCircle size={48} className="text-brand-muted" />
                  <h3 className="font-bold text-text-primary">No mistakes recorded yet</h3>
                  <p className="text-sm text-text-muted">
                    Practice coding problems and Captain Byte will identify areas for improvement.
                  </p>
                </div>
              </Card>
            )}
            {mistakes.map((mistake) => (
              <Card
                key={mistake.misconception_id}
                interactive={true}
                tone="default"
                className="hover:border-brand-primary/30 transition-colors cursor-pointer"
                onClick={() => loadRepairPlan(mistake)}
              >
                <div className="p-5">
                  <div className="flex items-start justify-between gap-4 mb-3">
                    <div className="flex-1">
                      <div className="flex items-center gap-2 mb-1">
                        <span className={`text-xs font-bold ${statusColor(mistake.confidence)}`}>
                          {Math.round(mistake.confidence * 100)}% confidence
                        </span>
                        <span className="text-[10px] font-mono text-brand-muted">
                          {mistake.subject}
                        </span>
                      </div>
                      <h3 className="font-bold text-text-primary text-lg">{mistake.name}</h3>
                      <p className="text-sm text-text-muted mt-1">
                        {mistake.matched_evidence.slice(0, 2).join(", ") ||
                          "Evidence detected from practice attempts"}
                      </p>
                    </div>
                    <div className="text-right">
                      <span className="text-[10px] font-mono text-brand-muted">
                        Repair needed
                      </span>
                    </div>
                  </div>
                  <div className="mt-4 flex items-center gap-3">
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={(e) => {
                        e.stopPropagation();
                        loadRepairPlan(mistake);
                      }}
                    >
                      <Bot size={12} className="mr-1" /> Start Repair
                    </Button>
                    <Button
                      variant="primary"
                      size="sm"
                      disabled={resolving === mistake.misconception_id}
                      onClick={(e) => {
                        e.stopPropagation();
                        verifyResolution(mistake.misconception_id);
                      }}
                    >
                      {resolving === mistake.misconception_id ? (
                        <span className="flex items-center gap-1">
                          <div className="h-3 w-3 animate-spin rounded-full border-2 border-white/50 border-t-white" />
                          <span className="text-xs">Verifying...</span>
                        </span>
                      ) : (
                        <>
                          <CheckCircle size={12} className="mr-1" />
                          <span className="text-xs">Mark Resolved</span>
                        </>
                      )}
                    </Button>
                  </div>
                </div>
              </Card>
            ))}
          </div>
        ) : (
          <div className="space-y-4">
            {!mistakeDetail && !repairPlan && (
              <Card interactive={false} className="text-center py-12">
                <div className="flex flex-col items-center gap-3">
                  <Bot size={48} className="text-brand-muted" />
                  <h3 className="font-bold text-text-primary">Select a mistake to repair</h3>
                  <p className="text-sm text-text-muted">
                    Captain Byte will create a targeted repair plan with steps to fix the gap.
                  </p>
                </div>
              </Card>
            )}
            {mistakeDetail && repairPlan && (
              <div className="space-y-6">
                <Card interactive={false} className="mb-6">
                  <div className="p-6">
                    <div className="flex items-start justify-between gap-4">
                      <div className="flex-1">
                        <div className="flex items-center gap-2 mb-2">
                          <span className={`text-xs font-bold ${statusColor(mistakeDetail.confidence)}`}>
                            {Math.round(mistakeDetail.confidence * 100)}% confidence
                          </span>
                        </div>
                        <h2 className="font-bold text-text-primary text-xl">{mistakeDetail.name}</h2>
                        <p className="text-sm text-text-muted mt-1">{mistakeDetail.subject}</p>
                      </div>
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => setActiveTab("mistakes")}
                      >
                        <ArrowRight size={14} className="mr-1 rotate-180" /> Back
                      </Button>
                    </div>
                    <div className="mt-4 p-4 rounded-xl border border-brand-primary/10 bg-brand-bg">
                      <div className="text-[10px] font-mono uppercase tracking-[0.24em] text-brand-muted mb-1">The gap</div>
                      <p className="text-sm text-text-primary">{mistakeDetail.name}</p>
                      <div className="mt-3">
                        <div className="text-[10px] font-mono uppercase tracking-[0.24em] text-brand-muted mb-1">Counterexample</div>
                        <p className="text-sm text-text-muted italic">"{mistakeDetail.counterexample}"</p>
                      </div>
                    </div>
                  </div>
                </Card>

                <div>
                  <h3 className="font-bold text-text-primary text-lg mb-4">Repair Plan</h3>
                  <div className="space-y-3">
                    {repairPlan.map((step) => (
                      <Card
                        key={step.step}
                        interactive={false}
                        tone="default"
                        className="p-4"
                      >
                        <div className="flex items-start gap-3">
                          <div className="flex-shrink-0 w-6 h-6 rounded-full bg-brand-primary text-white flex items-center justify-center text-xs font-bold">
                            {step.step}
                          </div>
                          <div className="flex-1">
                            <div className="font-semibold text-text-primary">{step.title}</div>
                            <p className="text-sm text-text-muted mt-1">{step.description}</p>
                            <div className="mt-2 flex flex-wrap gap-1">
                              {step.evidence_required.map((req, i) => (
                                <span key={i} className="text-[10px] font-mono text-brand-muted bg-brand-bg/50 px-1.5 py-0.5 rounded">
                                  {req}
                                </span>
                              ))}
                            </div>
                          </div>
                        </div>
                      </Card>
                    ))}
                  </div>
                </div>

                <Card interactive={false} tone="boss" className="mt-6">
                  <div className="p-6">
                    <div className="flex items-center gap-3 mb-4">
                      <Sparkles size={18} className="text-brand-coral" />
                      <h3 className="font-bold text-text-primary text-lg">Independent Retest</h3>
                    </div>
                    <p className="text-sm text-text-muted mb-4">
                      To confirm this mistake is resolved, complete an unfamiliar retest without assistance.
                    </p>
                    <div className="rounded-xl border border-brand-primary/10 bg-brand-bg p-4">
                      <div className="text-[10px] font-mono uppercase tracking-[0.24em] text-brand-muted mb-1">Retest Question</div>
                      <p className="text-sm text-text-primary">{mistakeDetail.unfamiliar_retest}</p>
                    </div>
                    <div className="mt-4">
                      <h4 className="text-xs font-bold text-text-muted uppercase tracking-wider mb-2">Resolution Criteria</h4>
                      <ul className="space-y-1 text-sm text-text-muted">
                        {mistakeDetail.resolution_criteria.map((criterion, i) => (
                          <li key={i} className="flex items-start gap-2">
                            <CheckCircle size={12} className="text-emerald-500/50 shrink-0 mt-0.5" />
                            {criterion}
                          </li>
                        ))}
                      </ul>
                    </div>
                    <Button
                      variant="primary"
                      size="sm"
                      disabled={resolving === mistakeDetail.misconception_id}
                      onClick={() => verifyResolution(mistakeDetail.misconception_id)}
                    >
                      {resolving === mistakeDetail.misconception_id ? (
                        <span className="flex items-center gap-1">
                          <div className="h-3 w-3 animate-spin rounded-full border-2 border-white/50 border-t-white" />
                          <span className="text-xs">Verifying...</span>
                        </span>
                      ) : (
                        <>
                          <CheckCircle size={12} className="mr-1" />
                          <span className="text-xs">Mark Resolved</span>
                        </>
                      )}
                    </Button>
                  </div>
                </Card>
              </div>
            )}
          </div>
        )}
      </div>
    </motion.div>
  );
}
