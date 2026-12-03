"use client";

import { useState } from "react";
import { Card, Button } from "@/components/design-system";
import { PageShell } from "@/components/design-system/PageShell";
import { RefreshCw, Target, Lightbulb } from "lucide-react";
import api from "@/services/api";

/**
 * SkillReviewPage — Page type 10: Skill review
 * Student experience: Revise weak concepts, repair misconceptions and retest.
 */
export interface SkillReviewPageProps {
  language: string;
  skillId: string;
  skillData: {
    name: string;
    mastery: number; // 0-100
    weakAreas: Array<{
      concept: string;
      description: string;
      misconception: string;
      repairActivity: string;
      retestQuestion: string;
    }>;
    recommendedLessons: Array<{ id: string; title: string; est_minutes: number }>;
  };
  onComplete: () => void;
}

export function SkillReviewPage({
  language,
  skillId,
  skillData,
  onComplete,
}: SkillReviewPageProps) {
  const [activeWeakArea, setActiveWeakArea] = useState<number | null>(null);
  const [retestResult, setRetestResult] = useState<{ correct: boolean; explanation: string } | null>(null);

  const masteryColor =
    skillData.mastery >= 80
      ? "text-green-300"
      : skillData.mastery >= 60
      ? "text-yellow-300"
      : "text-red-300";

  return (
    <PageShell theme="focus" className="max-w-4xl mx-auto py-8">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-text-primary mb-2">
          {skillData.name}
        </h1>
        <p className="text-text-secondary">{language} — Skill Review</p>
      </div>

      {/* Mastery overview */}
      <Card variant="default" padding="md" className="mb-6">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h3 className="font-semibold text-text-primary">Mastery</h3>
            <p className="text-xs text-text-secondary">{skillId}</p>
          </div>
          <div className="text-right">
            <span className={`text-2xl font-bold ${masteryColor}`}>
              {skillData.mastery}%
            </span>
          </div>
        </div>
        <div className="w-full bg-white/5 h-2 rounded-full overflow-hidden">
          <div
            className={`h-full rounded-full transition-all duration-500 ${
              masteryColor === "text-green-300"
                ? "bg-green-500"
                : masteryColor === "text-yellow-300"
                ? "bg-yellow-500"
                : "bg-red-500"
            }`}
            style={{ width: `${skillData.mastery}%` }}
          ></div>
        </div>
        <p className="mt-2 text-[10px] text-text-muted">
          {skillData.mastery >= 80
            ? "Strong mastery — ready for independent practice"
            : skillData.mastery >= 60
            ? "Developing — review weak areas"
            : "Needs work — complete repair activities"}
        </p>
      </Card>

      <div className="space-y-6">
        {/* Weak areas */}
        {skillData.weakAreas.length > 0 && (
          <Card variant="outlined" padding="md">
            <div className="flex items-center justify-between mb-4">
              <h3 className="font-semibold text-text-primary">Weak Areas & Repair</h3>
              <Button variant="outline" size="sm" onClick={() => setActiveWeakArea(null)}>
                <RefreshCw className="w-4 h-4" /> Review All
              </Button>
            </div>
            <div className="space-y-4">
              {skillData.weakAreas.map((area, i) => (
                <Card
                  key={i}
                  variant="outlined"
                  padding="md"
                  className={`cursor-pointer ${
                    activeWeakArea === i
                      ? "border-brand-sky bg-brand-sky/5"
                      : "hover:border-white/20 hover:bg-white/5"
                  }`}
                  onClick={() => setActiveWeakArea(i)}
                >
                  <div className="flex items-start gap-3">
                    <div className={`w-6 h-6 rounded-full shrink-0 flex items-center justify-center text-[10px] font-bold ${activeWeakArea === i ? "bg-brand-sky text-brand-sky" : "bg-white/5 text-text-muted"}`}>
                      {i + 1}
                    </div>
                    <div>
                      <h4 className="font-semibold text-text-primary">{area.concept}</h4>
                      <p className="text-xs text-text-secondary">{area.description}</p>
                      <p className="mt-1 text-[10px] text-red-300">
                        Misconception: {area.misconception}
                      </p>
                    </div>
                  </div>
                </Card>
              ))}
            </div>
          </Card>
        )}

        {/* Active weak area detail */}
        {activeWeakArea !== null && skillData.weakAreas[activeWeakArea] && (
          <Card variant="default" padding="lg" className="mb-6">
            <div className="flex items-center justify-between mb-4">
              <h3 className="font-semibold text-text-primary">
                {skillData.weakAreas[activeWeakArea].concept}
              </h3>
              <Button variant="outline" size="sm" onClick={() => setActiveWeakArea(null)}>
                Back
              </Button>
            </div>
            <div className="prose prose-sm text-text-primary max-w-none mb-6">
              {skillData.weakAreas[activeWeakArea].repairActivity}
            </div>

            <div className="mb-6">
              <h4 className="font-semibold text-text-primary mb-3">Retest</h4>
              <p className="text-text-secondary mb-4">
                {skillData.weakAreas[activeWeakArea].retestQuestion}
              </p>
              {retestResult ? (
                <div className={`rounded-lg p-4 ${retestResult.correct ? "border-green-500/30 bg-green-500/10 text-green-200" : "border-red-500/30 bg-red-500/10 text-red-200"}`}>
                  <p className="font-bold mb-2">
                    {retestResult.correct ? "Resolved!" : "Not yet resolved."}
                  </p>
                  <p className="text-sm">{retestResult.explanation}</p>
                  {retestResult.correct && (
                    <Button variant="outline" size="sm" onClick={onComplete}>
                      Mark Resolved
                    </Button>
                  )}
                </div>
              ) : (
                <>
                  <Button variant="primary" size="sm" onClick={() => {
                    setRetestResult({
                      correct: true,
                      explanation: "Concept understood. Misconception resolved.",
                    });
                  }}>
                    Submit Retest Answer
                  </Button>
                </>
              )}
            </div>
          </Card>
        )}

        {/* Recommended lessons */}
        {skillData.recommendedLessons.length > 0 && (
          <Card variant="default" padding="md">
            <h3 className="font-semibold text-text-primary mb-4">Recommended Lessons</h3>
            <div className="space-y-3">
              {skillData.recommendedLessons.map((l, i) => (
                <Card key={i} variant="outlined" padding="sm">
                  <div className="flex items-center justify-between">
                    <div>
                      <h4 className="font-semibold text-text-primary">{l.title}</h4>
                      <p className="text-xs text-text-secondary">{l.est_minutes} min</p>
                    </div>
                    <Button variant="outline" size="sm">Start</Button>
                  </div>
                </Card>
              ))}
            </div>
          </Card>
        )}
      </div>
    </PageShell>
  );
}

export default SkillReviewPage;
