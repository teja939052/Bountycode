/**
 * Results Dashboard - Session 2
 * 
 * Evidence-backed post-assessment analysis with section breakdown,
 * time distribution, accuracy analysis, and improvement recommendations.
 */

import { useCallback, useEffect, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { BarChart3, Clock, CheckCircle, XCircle, ArrowRight, TrendingUp, AlertCircle, Target } from "lucide-react";
import api from "@/services/api";
import { Button } from "@/design-system/Button";
import { Card } from "@/design-system/Card";
import useReducedMotion from "@/hooks/useReducedMotion";

export default function ResultsDashboard({
  assessmentId,
  onBack,
}: {
  assessmentId: string;
  onBack: () => void;
}) {
  const reduced = useReducedMotion();
  const [results, setResults] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;
    const load = async () => {
      setLoading(true);
      try {
        const data = await api.companyMocksApi.getResults(assessmentId);
        if (!cancelled) setResults(data);
      } catch (err: any) {
        setError(err.message || "Failed to load results");
      } finally {
        if (!cancelled) setLoading(false);
      }
    };
    load();
    return () => { cancelled = true; };
  }, [assessmentId]);

  const sectionScores = results?.round_scores || {};
  const sections = Object.entries(sectionScores);
  const totalScore = results?.total_score ?? 0;
  const passingScore = results?.passing_score ?? 0;
  const passed = results?.passed ?? false;

  const formatTime = (seconds: number) => {
    const m = Math.floor(seconds / 60);
    const s = seconds % 60;
    return m + ":" + s.toString().padStart(2, "0");
  };

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center h-full p-8">
        <div className="h-8 w-8 animate-spin rounded-full border-2 border-brand-primary/20 border-t-brand-primary"></div>
        <p className="mt-4 text-sm text-text-muted">Loading results\u2026</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex flex-col items-center justify-center h-full p-8 text-center">
        <div className="w-10 h-10 rounded-full bg-brand-coral-pale flex items-center justify-center text-brand-coral mb-3">
          <AlertCircle size={20} />
        </div>
        <p className="text-sm text-text-muted">{error}</p>
        <Button variant="outline" size="sm" onClick={onBack} className="mt-4">
          <ArrowRight size={14} className="mr-2 rotate-180" />
          Back
        </Button>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-canvas py-6 px-4 md:px-8">
      <div className="max-w-5xl mx-auto">
        <div className="flex items-center justify-between mb-8">
          <div>
            <Button variant="ghost" size="sm" onClick={onBack}>
              <ArrowRight size={14} className="mr-2 rotate-180" />
              Back to Assessment
            </Button>
            <h1 className="text-2xl font-bold text-text-primary mb-1">Assessment Results</h1>
            <p className="text-sm text-text-muted">{results?.company || "Practice Assessment"} \u2022 Completed</p>
          </div>
          <div className="text-right">
            <div className="text-xs font-bold text-text-muted uppercase tracking-wider">Final Score</div>
            <div className={`text-3xl font-bold ${passed ? "text-emerald-600" : "text-brand-coral"}`}>
              {totalScore}%
            </div>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-8">
          <div className="p-6 rounded-3xl border border-brand-primary/10 bg-brand-bg">
            <div className="text-xs font-bold text-text-muted uppercase tracking-wider">Total Score</div>
            <div className="text-3xl font-bold text-text-primary mt-2">{totalScore}%</div>
            <div className="mt-2 text-xs text-brand-muted">Passing: {passingScore}%</div>
          </div>
          <div className="p-6 rounded-3xl border border-brand-primary/10 bg-brand-bg">
            <div className="text-xs font-bold text-text-muted uppercase tracking-wider">Accuracy</div>
            <div className="text-3xl font-bold text-text-primary mt-2">{results?.accuracy ?? 0}%</div>
          </div>
          <div className="p-6 rounded-3xl border border-brand-primary/10 bg-brand-bg">
            <div className="text-xs font-bold text-text-muted uppercase tracking-wider">Time Taken</div>
            <div className="text-3xl font-bold text-text-primary mt-2">{formatTime(results?.time_spent_seconds ?? 0)}</div>
          </div>
          <div className="p-6 rounded-3xl border border-brand-primary/10 bg-brand-bg">
            <div className="text-xs font-bold text-text-muted uppercase tracking-wider">Questions</div>
            <div className="text-3xl font-bold text-text-primary mt-2">
              {results?.correct_answers ?? 0} / {results?.total_questions ?? 0}
            </div>
          </div>
        </div>

        <div className={`mb-8 p-4 rounded-xl ${passed ? "bg-emerald-50 border border-emerald-200" : "bg-brand-coral-pale border border-brand-coral/20"}`}>
          <div className="flex items-center gap-3">
            {passed ? <CheckCircle size={20} className="text-emerald-600" /> : <XCircle size={20} className="text-brand-coral" />}
            <div>
              <div className={`text-sm font-bold ${passed ? "text-emerald-700" : "text-brand-coral"}`}>
                {passed ? "Assessment Passed" : "Assessment Not Passed"}
              </div>
              <div className="text-xs text-text-muted">
                {passed ? "You met the passing score. Keep building on this strength." : "Review the sections below and retake the assessment."}
              </div>
            </div>
          </div>
        </div>

        <div className="mb-8">
          <h3 className="text-lg font-bold text-text-primary mb-4">Section Performance</h3>
          <div className="space-y-3">
            {sections.map(([sectionName, result]: [string, any]) => {
              const sectionPassed = result.score >= (result.target ?? passingScore);
              return (
                <Card key={sectionName} interactive={false} className="mb-3">
                  <div className="p-4">
                    <div className="flex items-center justify-between mb-2">
                      <div className="flex items-center gap-2">
                        <Target size={16} className="text-brand-secondary shrink-0" />
                        <span className="font-semibold text-text-primary">{sectionName}</span>
                      </div>
                      <span className={`text-xs font-bold ${sectionPassed ? "text-emerald-600" : "text-brand-coral"}`}>
                        {result.score}%
                      </span>
                    </div>
                    <div className="h-1.5 bg-surface rounded-full overflow-hidden mt-2">
                      <div className={`h-full ${sectionPassed ? "bg-emerald-600" : "bg-brand-secondary"}`} style={{ width: Math.min((result.score / 100) * 100, 100) + "%" }} />
                    </div>
                    <div className="flex justify-between mt-1 text-xs text-brand-muted">
                      <span>Score: {result.score}</span>
                      <span>Questions: {result.count}</span>
                    </div>
                  </div>
                </Card>
              );
            })}
          </div>
        </div>

        <div className="mb-8">
          <h3 className="text-lg font-bold text-text-primary mb-4">Time Distribution</h3>
          <Card interactive={false} className="p-6">
            <div className="flex items-center justify-between mb-4">
              <BarChart3 size={20} className="text-brand-secondary" />
              <span className="text-xs font-bold text-text-muted uppercase">Time per section</span>
            </div>
            <div className="space-y-3">
              {sections.map(([sectionName, result]: [string, any]) => (
                <div key={sectionName} className="flex items-center justify-between">
                  <div>
                    <div className="text-xs font-bold text-text-primary">{sectionName}</div>
                    <div className="text-[10px] text-brand-muted">{formatTime(result.time_spent_seconds ?? 0)}</div>
                  </div>
                  <div className="w-24 h-1.5 bg-surface rounded-full overflow-hidden">
                    <div className="h-full bg-brand-primary" style={{ width: "60%" }} />
                  </div>
                </div>
              ))}
            </div>
          </Card>
        </div>

        <div className="mb-8">
          <h3 className="text-lg font-bold text-text-primary mb-4">Improvement Recommendations</h3>
          <Card interactive={false} className="p-6">
            <div className="space-y-4">
              {results?.recommendations?.map((rec: string, i: number) => (
                <div key={i} className="flex items-start gap-3">
                  <TrendingUp size={16} className="text-brand-secondary shrink-0 mt-0.5" />
                  <div className="text-sm text-text-muted">{rec}</div>
                </div>
              ))}
              {!results?.recommendations?.length && (
                <p className="text-sm text-brand-muted text-center py-4">
                  Continue practicing weak areas identified in your section results.
                </p>
              )}
            </div>
          </Card>
        </div>

        <div className="flex gap-3">
          <Button variant="outline" size="sm" onClick={onBack}>
            <ArrowRight size={14} className="mr-2 rotate-180" />
            Back to Practice
          </Button>
          <Button variant="primary" size="sm">
            <ArrowRight size={14} className="ml-2" />
            Retake Assessment
          </Button>
        </div>
      </div>
    </div>
  );
}
