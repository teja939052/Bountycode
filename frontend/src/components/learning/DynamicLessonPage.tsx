"use client";

import { useMemo } from "react";
import {
  LanguageOverviewPage,
  CurriculumMapPage,
  ConceptStudioPage,
  InteractiveLaboratoryPage,
  CodingWorkshopPage,
  DebuggingArenaPage,
  IndependentPracticePage,
  AssessmentArenaPage,
  ProjectStudioPage,
  SkillReviewPage,
} from "@/components/learning/pages";

export type PageType =
  | "language_overview"
  | "curriculum_map"
  | "concept_studio"
  | "interactive_laboratory"
  | "coding_workshop"
  | "debugging_arena"
  | "independent_practice"
  | "assessment_arena"
  | "project_studio"
  | "skill_review";

type PageProps = Record<string, any>;

const PAGE_COMPONENTS: Record<PageType, React.ComponentType<PageProps>> = {
  language_overview: LanguageOverviewPage,
  curriculum_map: CurriculumMapPage,
  concept_studio: ConceptStudioPage,
  interactive_laboratory: InteractiveLaboratoryPage,
  coding_workshop: CodingWorkshopPage,
  debugging_arena: DebuggingArenaPage,
  independent_practice: IndependentPracticePage,
  assessment_arena: AssessmentArenaPage,
  project_studio: ProjectStudioPage,
  skill_review: SkillReviewPage,
};

/**
 * DynamicLessonPage — Renders the appropriate page type based on lesson configuration.
 *
 * This is the central integration point for the ten reusable page capabilities.
 * Each lesson's manifest specifies a page_type, and this component renders the
 * corresponding page with the lesson's data.
 *
 * Reusable within Today, Journey, Practice, Progress — not separate nav tabs.
 */
interface DynamicLessonPageProps {
  pageType: PageType;
  language: string;
  lessonId: string;
  lessonData: Record<string, any>;
  onComplete: () => void;
  onLessonSelect?: (lessonId: string) => void;
}

export function DynamicLessonPage({
  pageType,
  language,
  lessonId,
  lessonData,
  onComplete,
  onLessonSelect,
}: DynamicLessonPageProps) {
  const PageComponent = useMemo(() => {
    const Comp = PAGE_COMPONENTS[pageType];
    if (!Comp) {
      console.warn(`No page component registered for page_type: ${pageType}`);
      return ConceptStudioPage; // Fallback
    }
    return Comp;
  }, [pageType]);

  return (
    <PageComponent
      language={language}
      lessonId={lessonId}
      {...(lessonData as any)}
      onComplete={onComplete}
      {...(onLessonSelect ? { onLessonSelect } : {})}
    />
  );
}

export default DynamicLessonPage;
