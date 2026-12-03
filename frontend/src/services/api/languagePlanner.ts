import { requestWithRetry as request } from "./request.ts";

export interface LanguageDailyTask {
  id: string;
  type: string;
  title: string;
  description: string;
  reason: string;
  estimated_minutes: number;
  language: string;
  skill_id?: string;
  question_id?: string;
  to?: string;
  priority: string;
}

export interface LanguageDailyPlan {
  user_id: string;
  language: string;
  date: string;
  total_estimated_minutes: number;
  tasks: LanguageDailyTask[];
  study_budget_minutes: number;
  balance_applied: Record<string, number>;
  next_action?: LanguageDailyTask;
  missed_days: number;
  catch_up_note?: string;
}

export interface LanguageRoadmapMission {
  title: string;
  category: string;
  topic: string;
  pattern: string;
  minutes: number;
  question_count: number;
  difficulty: string;
  company_relevance: string;
  reason: string;
}

export interface RoadmapMilestone {
  day: number;
  readiness: number;
  label: string;
}

export interface LanguageRoadmap {
  language: string;
  timeline_days: number;
  daily_minutes: number;
  overall_readiness: number;
  domain_scores: Record<string, number>;
  missions: LanguageRoadmapMission[];
  milestones: RoadmapMilestone[];
  next_focus: string;
}

export interface SkillGraph {
  categories: Record<string, any>;
}

export const languagePlannerApi = {
  /** Generate a language-specific daily plan. */
  getDailyPlan(payload: {
    user_id: string;
    language: string;
    study_budget_minutes?: number;
    target_date?: string;
  }) {
    return request<LanguageDailyPlan>("/api/v1/language-planner/daily-plan", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  /** Generate a language learning roadmap. */
  getRoadmap(payload: {
    language: string;
    skill_graph: SkillGraph;
    timeline_days?: number;
    daily_minutes?: number;
  }) {
    return request<LanguageRoadmap>("/api/v1/language-planner/roadmap", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
};
