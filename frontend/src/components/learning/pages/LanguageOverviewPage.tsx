"use client";

import { useState, useEffect, useCallback } from "react";
import { Card, CardGrid, Button } from "@/components/design-system";
import { PageShell } from "@/components/design-system/PageShell";
import api from "@/services/api";

/**
 * LanguageOverviewPage — Page type 1: Language overview
 * Student experience: Understand the language, choose a goal and continue learning.
 * Reusable across Today, Journey, Practice, Progress.
 */
export interface LanguageOverviewPageProps {
  language: string;
  languageInfo: {
    name: string;
    description: string;
    icon: string;
    color: string;
    difficulty: "beginner" | "intermediate" | "advanced";
  };
  recommendedLessons: Array<{ id: string; title: string; est_minutes: number; prerequisites: string[] }>;
  onLessonSelect: (lessonId: string) => void;
}

export function LanguageOverviewPage({
  language,
  languageInfo,
  recommendedLessons,
  onLessonSelect,
}: LanguageOverviewPageProps) {
  return (
    <PageShell theme="focus" className="max-w-4xl mx-auto py-8">
      <div className="mb-8">
        <div className={`flex items-center gap-4 rounded-xl p-6 mb-6 border border-white/10 bg-gradient-to-r from-${languageInfo.color}`}>
          <div className={`w-12 h-12 rounded-xl flex items-center justify-center bg-white/20 text-white font-bold text-2xl`}>
            {languageInfo.icon}
          </div>
          <div>
            <h1 className="text-2xl font-bold text-text-primary">{languageInfo.name}</h1>
            <p className="text-xs text-text-secondary">{language}</p>
          </div>
        </div>
        <p className="text-text-primary mb-4">
          {languageInfo.description}
        </p>
      </div>

      <div className="mb-8">
        <h2 className="text-sm font-bold text-text-primary uppercase tracking-wider mb-4">
          Recommended starting point
        </h2>
        <CardGrid cols={3} className="gap-4">
          {recommendedLessons.map((lesson) => (
            <Card
              key={lesson.id}
              variant="outlined"
              padding="md"
              className="cursor-pointer hover:border-brand-sky/50 transition-colors group"
              onClick={() => onLessonSelect(lesson.id)}
            >
              <div className="flex items-start gap-3">
                <div className="w-8 h-8 rounded-lg bg-brand-sky/10 text-brand-sky flex items-center justify-center shrink-0">
                  ▶
                </div>
                <div>
                  <h3 className="font-semibold text-text-primary">{lesson.title}</h3>
                  <p className="text-xs text-text-secondary">
                    {lesson.est_minutes} min • {lesson.prerequisites.length === 0 ? "No prerequisites" : lesson.prerequisites.join(", ")}
                  </p>
                </div>
              </div>
            </Card>
          ))}
        </CardGrid>
      </div>

      <div className="mt-8">
        <h2 className="text-sm font-bold text-text-primary uppercase tracking-wider mb-4">
          Why learn {languageInfo.name}?
        </h2>
        <Card variant="default" padding="md">
          <p className="text-text-primary">
            {languageInfo.name} is used for building real software. Start with the fundamentals,
            practice interactively, and prove your skills through independent assessments.
          </p>
        </Card>
      </div>
    </PageShell>
  );
}

export default LanguageOverviewPage;
