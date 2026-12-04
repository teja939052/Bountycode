"use client";

import { useState, useEffect, useCallback } from "react";
import { motion } from "framer-motion";
import { Card, Button } from "@/components/design-system";
import { PageShell } from "@/components/design-system/PageShell";
import api from "@/services/api";

export interface InteractiveLaboratoryPageProps {
  language: string;
  lessonId: string;
  stepData: {
    title: string;
    content: string;
    widgetId: string;
    simulationEngineId?: string | null;
    simulationParameters: Record<string, unknown>;
    allowedActions: string[];
    hints: string[];
    misconceptionFeedback: Record<string, string>;
  };
  onStepComplete: (correct: boolean) => void;
}

interface Node {
  id: string;
  label: string;
  value: string;
  scale: number;
}

interface Edge {
  from: number;
  to: number;
  rate: string;
  base: string;
  delta: string;
}

interface PublicView {
  nodes: Node[];
  edges: Edge[];
  step: number;
  max_step: number;
  amounts: string[];
  answer?: string | null;
  diagnosis?: {
    correct: boolean;
    candidates: string[];
  } | null;
  hint_level: number;
  hint_message?: string;
  probe_finding?: string;
  retest_passed: boolean;
}

const LABELS = ["Original", "After increase", "After decrease"];

export function InteractiveLaboratoryPage({
  language,
  lessonId,
  stepData,
  onStepComplete,
}: InteractiveLaboratoryPageProps) {
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [studentId, setStudentId] = useState<string | null>(null);
  const [publicView, setPublicView] = useState<PublicView | null>(null);
  const [stepResult, setStepResult] = useState<{
    correct: boolean | null;
    feedback: string;
    score: number;
    misconceptionId: string | null;
  } | null>(null);
  const [inputValues, setInputValues] = useState({
    base: "1000",
    up: "20",
    down: "20",
  });
  const [prediction, setPrediction] = useState("");
  const [hintLevel, setHintLevel] = useState(0);
  const [probeShown, setProbeShown] = useState(false);
  const [loading, setLoading] = useState(false);
  const [captainQuestion, setCaptainQuestion] = useState("");
  const [captainReply, setCaptainReply] = useState("");

  const stepId = `${lessonId}_step_0`;

  // ── Start session and initialize simulation ────────────────────────
  useEffect(() => {
    let cancelled = false;
    (async () => {
      setLoading(true);
      try {
        const res = await api.lessonRuntime.startSession(lessonId);
        if (cancelled) return;
        setSessionId(res.session_id);
        setStudentId(res.student_id);
        // Initialize simulation at step 0 (exploration, not submission)
        await refreshView("next_step", {});
      } catch (err: any) {
        console.error("Failed to start laboratory session:", err);
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => { cancelled = true; };
  }, [lessonId]);

  // ── Refresh public view via exploration action ─────────────────────
  const refreshView = useCallback(
    async (action: string, payload: Record<string, unknown> = {}) => {
      if (!sessionId || !studentId) return;
      const result = await api.lessonRuntime.submitInteraction(
        sessionId,
        studentId,
        action,
        { ...payload, base: inputValues.base, up: inputValues.up, down: inputValues.down },
      );
      const pv = (result.private_data as any)?.simulation_public_view;
      if (pv) setPublicView(pv as PublicView);
      return result;
    },
    [sessionId, studentId, inputValues],
  );

  // ── Handle parameter change ────────────────────────────────────────
  const handleParamChange = (field: string, value: string) => {
    setInputValues((prev) => ({ ...prev, [field]: value }));
    setPrediction("");
    setStepResult(null);
    setProbeShown(false);
    setHintLevel(0);
  };

  // ── Handle variant (new challenge) ─────────────────────────────────
  const handleVariant = async () => {
    const seed = Math.floor(Math.random() * 1e9);
    const result = await refreshView("variant", { seed });
    if (result) {
      setPrediction("");
      setStepResult(null);
      setProbeShown(false);
      setHintLevel(0);
    }
  };

  // ── Handle step navigation ─────────────────────────────────────────
  const handleNextStep = async () => {
    await refreshView("next_step", {});
  };

  const handleBackStep = async () => {
    await refreshView("back_step", {});
  };

  const handleReset = async () => {
    await refreshView("reset", {});
    setPrediction("");
    setStepResult(null);
    setProbeShown(false);
    setHintLevel(0);
  };

  // ── Handle graded submission ───────────────────────────────────────
  const handleSubmit = async () => {
    if (!sessionId || !studentId || !prediction) return;
    try {
      const result = await api.lessonRuntime.submitInteraction(
        sessionId,
        studentId,
        "submit_answer",
        { answer: prediction },
      );
      setStepResult({
        correct: result.correct ?? false,
        feedback: result.feedback,
        score: result.score,
        misconceptionId: result.misconception_id,
      });
      const pv = (result.private_data as any)?.simulation_public_view;
      if (pv) setPublicView(pv as PublicView);
      if (result.correct) {
        setProbeShown(false);
        onStepComplete(true);
      } else {
        setProbeShown(true);
      }
    } catch (err: any) {
      setStepResult({
        correct: false,
        feedback: err?.detail ?? "Submission failed",
        score: 0,
        misconceptionId: null,
      });
    }
  };

  // ── Handle probe answer ────────────────────────────────────────────
  const handleProbeAnswer = async (probeAnswer: string) => {
    if (!sessionId || !studentId) return;
    const result = await api.lessonRuntime.submitInteraction(
      sessionId,
      studentId,
      "probe",
      { probe_answer: probeAnswer },
    );
    const pv = (result.private_data as any)?.simulation_public_view;
    if (pv) setPublicView(pv as PublicView);
  };

  // ── Handle hint ────────────────────────────────────────────────────
  const handleHint = async () => {
    if (!sessionId || !studentId) return;
    const result = await api.lessonRuntime.submitInteraction(
      sessionId,
      studentId,
      "hint",
      { level: Math.min(3, hintLevel + 1) },
    );
    const pv = (result.private_data as any)?.simulation_public_view;
    if (pv) {
      setPublicView(pv as PublicView);
      setHintLevel((pv as PublicView).hint_level);
    }
  };

  // ── Handle Ask Captain Byte ────────────────────────────────────────
  const handleAskCaptainByte = async () => {
    if (!captainQuestion.trim()) return;
    try {
      const res = await api.captainByte.respond({
        activity_type: "learn",
        lesson_id: lessonId,
        question_id: stepData.widgetId,
        student_message: captainQuestion,
        simulation_state: publicView || undefined,
        hints_used: hintLevel,
      });
      setCaptainReply(res.message || "No response available.");
    } catch (err: any) {
      setCaptainReply("Captain Byte is temporarily unavailable. Try again later.");
    }
  };

  // ── Render animated bar ────────────────────────────────────────────
  const renderBar = (node: Node | null, index: number) => {
    if (!node) return null;
    const height = Math.max(2, node.scale * 155);
    return (
      <motion.div
        key={index}
        className="barbox flex flex-col items-center min-w-0"
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5 }}
      >
        <strong className="mb-2">{node.label}</strong>
        <div className="relative w-full h-[240px] flex items-end">
          <motion.div
            className="bar bg-gradient-to-t from-emerald-500 to-blue-500 rounded-t-lg"
            initial={{ height: 2, opacity: 0.15 }}
            animate={{ height, opacity: 1 }}
            transition={{ type: "spring", stiffness: 300, damping: 30 }}
          />
        </div>
        <small className="text-text-muted mt-2">{displayValue(node.value)}</small>
      </motion.div>
    );
  };

  // ── Helper ─────────────────────────────────────────────────────────
  const displayValue = (v: string) => (v ? `₹${v}` : "—");

  return (
    <PageShell theme="focus" className="max-w-4xl mx-auto py-8">
      {loading ? (
        <div className="flex items-center justify-center h-64 text-text-muted">
          Loading laboratory…
        </div>
      ) : (
        <>
          <div className="mb-6">
            <h1 className="text-2xl font-bold text-text-primary mb-2">
              {stepData.title}
            </h1>
            <p className="text-text-secondary">{language} — Interactive Laboratory</p>
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            {/* Left: Interactive content */}
            <Card variant="outlined" padding="lg" className="col-span-1 lg:col-span-1">
              <div className="prose prose-sm text-text-primary max-w-none mb-6">
                {stepData.content}
              </div>

              {/* Parameter controls */}
              <div className="grid grid-cols-3 gap-4 mb-6">
                <div>
                  <label className="block text-xs text-text-muted mb-1">Original amount (₹)</label>
                  <input
                    type="number"
                    min="1"
                    max="1000000"
                    value={inputValues.base}
                    onChange={(e) => handleParamChange("base", e.target.value)}
                    className="w-full px-3 py-2 bg-surface-base border border-white/10 rounded-lg text-text-primary focus:border-brand-sky"
                  />
                </div>
                <div>
                  <label className="block text-xs text-text-muted mb-1">Increase (%)</label>
                  <input
                    type="number"
                    min="0"
                    max="100"
                    value={inputValues.up}
                    onChange={(e) => handleParamChange("up", e.target.value)}
                    className="w-full px-3 py-2 bg-surface-base border border-white/10 rounded-lg text-text-primary focus:border-brand-sky"
                  />
                </div>
                <div>
                  <label className="block text-xs text-text-muted mb-1">Decrease (%)</label>
                  <input
                    type="number"
                    min="0"
                    max="100"
                    value={inputValues.down}
                    onChange={(e) => handleParamChange("down", e.target.value)}
                    className="w-full px-3 py-2 bg-surface-base border border-white/10 rounded-lg text-text-primary focus:border-brand-sky"
                  />
                </div>
              </div>

              <div className="mb-4">
                <label className="block text-xs text-text-muted mb-1">Your predicted final amount</label>
                <div className="flex gap-2">
                  <input
                    type="number"
                    placeholder="Enter prediction"
                    value={prediction}
                    onChange={(e) => setPrediction(e.target.value)}
                    className="flex-1 px-3 py-2 bg-surface-base border border-white/10 rounded-lg text-text-primary focus:border-brand-sky"
                  />
                  <Button
                    variant="primary"
                    size="sm"
                    onClick={handleSubmit}
                    disabled={!prediction}
                  >
                    Check prediction
                  </Button>
                </div>
              </div>

              <Button
                variant="outline"
                size="sm"
                onClick={handleVariant}
                className="mt-3"
              >
                New challenge
              </Button>

              {stepResult && (
                <div
                  className={`mt-4 p-3 rounded-lg ${
                    stepResult.correct
                      ? "border-green-500/30 bg-green-500/10 text-green-200"
                      : "border-red-500/30 bg-red-500/10 text-red-200"
                  }`}
                >
                  <p className="font-bold mb-1">
                    {stepResult.correct ? "Correct!" : "Not quite."}
                  </p>
                  <p className="text-sm">{stepResult.feedback}</p>
                  {stepResult.misconceptionId && (
                    <p className="mt-1 text-[10px] text-text-muted">
                      Misconception: {stepResult.misconceptionId}
                    </p>
                  )}
                </div>
              )}

              {/* Probe section */}
              {probeShown && publicView && publicView.diagnosis && !publicView.diagnosis.correct && (
                <div className="mt-4 p-3 rounded-lg border border-amber-500/30 bg-amber-500/10">
                  <p className="text-sm text-text-primary mb-2">
                    Let’s distinguish a base misconception from an arithmetic error.
                  </p>
                  <p className="text-xs text-text-muted mb-2">
                    After the first change, which amount should the second percentage use as its base?
                  </p>
                  <div className="flex gap-2">
                    {publicView.nodes?.[1] && (
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => handleProbeAnswer(publicView.nodes![1].value)}
                      >
                        ₹{publicView.nodes[1].value}
                      </Button>
                    )}
                    {publicView.nodes?.[0] && (
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => handleProbeAnswer(publicView.nodes![0].value)}
                      >
                        ₹{publicView.nodes[0].value}
                      </Button>
                    )}
                  </div>
                  {publicView.probe_finding && (
                    <p className="mt-2 text-sm">
                      {publicView.probe_finding === "supported_original_base"
                        ? "Your responses support the original-base misconception. Explore the second operation."
                        : publicView.probe_finding === "base_understood_check_arithmetic"
                        ? "You identified the right base. Check the arithmetic or sign."
                        : "Not enough evidence to identify the cause."}
                    </p>
                  )}
                </div>
              )}

              {/* Animated visualization */}
              <div className="mt-6 rounded-xl border border-white/10 bg-surface-base p-4">
                <div className="bars flex gap-6 items-end h-[240px] border-b border-white/10 pb-4">
                  {publicView?.nodes?.map((node, i) =>
                    renderBar(node, i)
                  )}
                </div>
                {publicView?.edges?.length && (
                  <p className="mt-3 text-sm text-text-muted whitespace-pre-line">
                    {publicView.edges
                      .map((e) => `${e.rate}% of ₹${e.base} → change ₹${e.delta}`)
                      .join("\n")}
                  </p>
                )}
                {!publicView?.edges?.length && (
                  <p className="mt-3 text-sm text-text-muted">
                    Start with the original amount.
                  </p>
                )}

                <div className="mt-4 flex gap-2">
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={handleBackStep}
                    disabled={publicView?.step === 0}
                  >
                    Back
                  </Button>
                  <Button
                    variant="primary"
                    size="sm"
                    onClick={handleNextStep}
                    disabled={publicView?.step === publicView?.max_step}
                  >
                    Apply next change
                  </Button>
                  <Button variant="outline" size="sm" onClick={handleReset}>
                    Reset
                  </Button>
                </div>
              </div>
            </Card>

            {/* Right: Feedback and hints */}
            <Card variant="default" padding="lg">
              {stepResult ? (
                <div
                  className={`rounded-lg p-4 ${
                    stepResult.correct
                      ? "border-green-500/30 bg-green-500/10 text-green-200"
                      : "border-red-500/30 bg-red-500/10 text-red-200"
                  }`}
                >
                  <p className="font-bold mb-2">
                    {stepResult.correct ? "Correct!" : "Not yet."}
                  </p>
                  <p className="text-sm">{stepResult.feedback}</p>
                  {stepResult.misconceptionId && (
                    <p className="mt-2 text-[10px] text-text-muted">
                      Misconception: {stepResult.misconceptionId}
                    </p>
                  )}
                </div>
              ) : (
                <div className="text-text-muted text-sm">
                  Complete the interaction to see feedback.
                </div>
              )}

              <div className="mt-6">
                <h3 className="font-semibold text-text-primary mb-3">Captain Byte · Hints</h3>
                <div className="flex gap-2 mb-3">
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={handleHint}
                    disabled={hintLevel >= 3}
                  >
                    Reveal next hint ({hintLevel}/3)
                  </Button>
                </div>
                {publicView?.hint_message && (
                  <div className="p-3 rounded-lg border border-white/10 bg-surface-base text-sm text-text-primary mb-3">
                    {publicView.hint_message}
                  </div>
                )}
                <div className="space-y-2">
                  {stepData.hints.map((h, i) => (
                    <div
                      key={i}
                      className={`flex items-start gap-2 ${i < hintLevel ? "text-text-primary" : "text-text-muted"}`}
                    >
                      <span className="w-5 h-5 rounded-full bg-brand-sky/10 text-brand-sky text-[10px] font-bold shrink-0">
                        {i + 1}
                      </span>
                      <p className="text-sm">{h}</p>
                    </div>
                  ))}
                </div>
              </div>

              <div className="mt-6">
                <h3 className="font-semibold text-text-primary mb-3">Ask Captain Byte</h3>
                <div className="flex gap-2">
                  <input
                    type="text"
                    placeholder="Why does the base change?"
                    value={captainQuestion}
                    onChange={(e) => setCaptainQuestion(e.target.value)}
                    className="flex-1 px-3 py-2 bg-surface-base border border-white/10 rounded-lg text-text-primary focus:border-brand-sky"
                  />
                  <Button variant="outline" size="sm" onClick={handleAskCaptainByte}>
                    Ask
                  </Button>
                </div>
                {captainReply && (
                  <p className="mt-2 text-sm text-text-primary">{captainReply}</p>
                )}
                <p className="mt-2 text-xs text-text-muted">
                  Open-ended tutoring uses the production AI adapter.
                </p>
              </div>
            </Card>
          </div>
        </>
      )}
    </PageShell>
  );
}

export default InteractiveLaboratoryPage;
