import { requestWithRetry as request, clearApiCache } from "./request.ts";
import type { ExperiencePort, LinkTarget, Screen, Command } from "@/components/learning/experience/contracts";
import type { DailyPlan } from "@/components/learning/PreparationWorkspace";
import type { Readiness } from "@/components/learning/CompanyReadiness";
import type { QuestionView, Answer, Result } from "@/components/learning/QuestionRenderer";
import type { Frame, Action } from "@/components/learning/ProgramStateWidget";
import type { LabView } from "@/components/learning/DomainLaboratory";
import type { Guidance } from "@/components/learning/ContextualCoach";

// Adapter maps the ExperiencePort contract onto existing authenticated API
// endpoints. No new endpoints are invented; every call routes through an
// existing route handler and the server remains authoritative for content,
// grading, mastery, timers, mission completion and evidence.

function toLink(path: string, area: LinkTarget["area"]): LinkTarget {
  return { area, id: path };
}

let displayedPlan: DailyPlan | null = null;

export const experienceApi = {
  /** Load a screen snapshot for the given target area. */
  load(target: LinkTarget): Promise<Screen> {
    switch (target.area) {
      case "today":
        clearApiCache();
        return request<DailyPlan>("/api/v1/study/today").then((p: DailyPlan) => {
          displayedPlan = p;
          return { kind: "today", plan: p };
        });
      case "journey":
        return request("/api/v1/journey/today").then((s: { skills?: any[] }) => ({
          kind: "journey",
          skills: (s.skills ?? []).map((sk: any) => ({
            id: sk.skill_id ?? sk.id,
            title: sk.skill_id ?? sk.id,
            domain: sk.domain ?? "programming",
            mastery: sk.mastery_probability ?? null,
            independent_count: sk.distinct_questions ?? 0,
            status: sk.status === "mastered" ? "mastered" : sk.status === "insufficient_evidence" ? "locked" : "available",
            reason: [sk.reason ?? "Ready for study"],
            activity_id: sk.activity_id,
          })),
        }));
      case "practice":
        return request("/api/v1/questions/browse").then((a: any[]) => ({
          kind: "practice",
          activities: (a ?? []).map((q: any) => ({
            id: q.id ?? q.slug,
            title: q.title ?? q.slug,
            domain: q.topic ?? "programming",
            kind: q.kind ?? "practice",
            minutes: q.estimated_minutes ?? 15,
            reason: q.reason ?? "Practice this topic",
            difficulty: q.difficulty ?? "beginner",
          })),
        }));
      case "companies":
        return request("/api/v1/company-prep/blueprints").then((b: any) => ({
          kind: "companies",
          targets: (b.blueprints ?? []).map((bp: any) => ({
            id: bp.name ?? bp.id,
            company: bp.name,
            role: "sde",
            deadline: null,
            readiness: {
              status: "insufficient_evidence" as const,
              score: null,
              coverage: 0,
              missing: [],
            },
            activities: [],
            blueprint_note: bp.suggested_study_plan ?? "Start with Foundation assessment",
          })),
        }));
      case "assessments":
        return request("/api/v1/company-mocks/companies").then((c: { companies: any[] }) => ({
          kind: "assessments",
          activities: (c.companies ?? []).map((co: any) => ({
            id: co.id ?? co.name,
            title: co.name,
            domain: "company",
            kind: "mock_oa",
            minutes: co.total_time_minutes ?? 60,
            reason: `Mock OA for ${co.name}`,
            difficulty: co.passing_score ? "intermediate" : "beginner",
          })),
        }));
      case "interview":
        return request("/api/v1/interview/history").then((h: any[]) => ({
          kind: "interview",
          activities: (h ?? []).map((iv: any) => ({
            id: iv.id,
            title: iv.role ?? "Interview",
            domain: "interview",
            kind: "interview",
            minutes: 30,
            reason: "Practice interview",
            difficulty: iv.difficulty ?? "medium",
          })),
        }));
      case "progress":
        return request("/api/v1/adaptive/skills").then((s: any) => ({
          kind: "progress",
          skills: (s.skills ?? []).map((sk: any) => ({
            id: sk.skill_id ?? sk.id,
            title: sk.skill_id ?? sk.id,
            domain: sk.domain ?? "programming",
            mastery: sk.mastery_probability ?? null,
            independent_count: sk.distinct_questions ?? 0,
            status: sk.status === "mastered" ? "mastered" : sk.status === "insufficient_evidence" ? "locked" : "available",
            reason: [sk.reason ?? "Skill progress"],
          })),
          reviews_due: s.reviews_due ?? 0,
          completed_missions: s.completed_missions ?? 0,
          independent_attempts: s.independent_attempts ?? 0,
          as_of: s.as_of ?? new Date().toISOString(),
        }));
      case "profile":
        return request("/api/v1/auth/me").then((me: any) => ({
          kind: "profile",
          profile: {
            revision: me.revision ?? 1,
            language: me.language ?? "python",
            languages: me.languages ?? ["python", "javascript", "java", "cpp"],
            targets: me.targets ?? [
              { company_id: "company_1", role_id: "sde", deadline: null },
            ],
            options: me.options ?? [
              {
                id: "company_1",
                name: "Company A",
                roles: [{ id: "sde", name: "Software Engineer" }],
              },
            ],
            weekday_minutes: me.weekday_minutes ?? [30, 30, 30, 30, 30, 0, 0],
          },
        }));
      default:
        throw new Error(`Unsupported target area: ${target.area}`);
    }
  },

  /** Execute a command against the backend, returning the updated screen. */
  async execute(command: Command, operationId: string): Promise<Screen> {
    switch (command.kind) {
      case "budget": {
        if (!Number.isInteger(command.minutes) || command.minutes < 0 || command.minutes > 720) {
          throw new Error("Invalid study budget");
        }
        clearApiCache();
        const plan = await request<DailyPlan>(`/api/v1/study/today?budget_minutes=${command.minutes}`);
        displayedPlan = plan;
        return { kind: "today", plan };
      }
      case "launch_mission": {
        // The current planner returns proposals, not durable mission sessions.
        // Resolve the selected server-issued mission from the displayed plan.
        // Do not pass a mission ID as a lesson ID or fabricate a session.
        const mission = displayedPlan?.missions.find(m => m.id === command.mission_id);
        if (!mission || mission.kind !== "lesson" || !mission.content_id ||
            (mission.status !== "planned" && mission.status !== "in_progress")) {
          throw new Error("This activity is not available for launch");
        }
        window.location.assign(`/lessons/${encodeURIComponent(mission.content_id)}`);
        return { kind: "today", plan: displayedPlan! };
      }
      case "launch_activity": {
        return experienceApi.load({ area: "practice", id: command.activity_id });
      }
      case "launch_skill": {
        return experienceApi.load({ area: "journey", id: command.skill_id });
      }
      case "advance": {
        await request(
          `/api/v1/lesson-runtime/${command.session_id}/interact`,
          {
            method: "POST",
            body: JSON.stringify({
              action: "step_forward",
              step_id: command.step_id,
              operation_id: operationId,
            }),
          },
        );
        return experienceApi.load({ area: "today" } as LinkTarget);
      }
      case "lab_action": {
        await request(
          `/api/v1/lesson-runtime/${command.session_id}/interact`,
          {
            method: "POST",
            body: JSON.stringify({
              action: command.action,
              step_id: command.step_id,
              operation_id: operationId,
            }),
          },
        );
        return experienceApi.load({ area: "today" } as LinkTarget);
      }
      case "open_tool": {
        return experienceApi.load({ area: "practice", id: command.tool_id });
      }
      case "finish_exam": {
        await request(`/api/v1/exam/${command.session_id}/complete`, {
          method: "POST",
          body: JSON.stringify({ operation_id: operationId }),
        });
        return experienceApi.load({ area: "assessments" } as LinkTarget);
      }
      case "interview_answer": {
        const res = await request(
          `/api/v1/interview/${command.session_id}/answer`,
          {
            method: "POST",
            body: JSON.stringify({
              question: "",
              answer: command.answer,
              time_taken: 0,
              is_follow_up: false,
            }),
          },
        );
        return experienceApi.load({ area: "interview" } as LinkTarget);
      }
      case "finish_interview": {
        return request(`/api/v1/interview/${command.session_id}/result`).then(
          (r: any) => ({
            kind: "interview_session",
            interview: {
              id: command.session_id,
              revision: r.revision ?? 1,
              title: r.title ?? "Interview",
              question: null,
              turn: 0,
              status: r.status ?? "completed",
              feedback: r.feedback,
              rubric: r.rubric,
            },
          }),
        );
      }
      case "update_profile": {
        await request("/api/v1/auth/update-profile", {
          method: "POST",
          body: JSON.stringify({
            language: command.language,
            targets: command.targets,
            weekday_minutes: command.weekday_minutes,
          }),
        });
        return experienceApi.load({ area: "profile" } as LinkTarget);
      }
      default:
        throw new Error(`Unsupported command kind: ${(command as any).kind}`);
    }
  },

  /** Submit an answer to a question/simulation/exam. */
  async submit(input: {
    session_id: string;
    revision: number;
    encounter_id: string;
    answer: Answer;
    operation_id: string;
  }): Promise<{ result: Result; screen: Screen }> {
    const res = await request<{
      status: string;
      correct: boolean | null;
      feedback?: string;
      can_retry: boolean;
      next_screen?: Screen;
    }>(
      `/api/v1/lesson-runtime/${encodeURIComponent(input.session_id)}/interact`,
      {
        method: "POST",
        body: JSON.stringify({
          action: "answer",
          encounter_id: input.encounter_id,
          answer: input.answer,
          operation_id: input.operation_id,
        }),
      },
    );

    const result: Result = {
      status: res.status === "accepted" ? "accepted" : "rejected",
      correct: res.correct ?? null,
      feedback: res.feedback,
      can_retry: res.can_retry ?? true,
    };

    const screen: Screen = res.next_screen
      ? res.next_screen
      : { kind: "today", plan: await experienceApi.load({ area: "today" }) };

    return { result, screen };
  },

  /** Ask Captain Byte for contextual guidance. */
  async coach(input: {
    session_id: string;
    revision: number;
    step_id: string;
    message: string;
    operation_id: string;
  }): Promise<Guidance> {
    const res = await request<{
      status: string;
      message: string;
      fact_ids?: string[];
      hypothesis?: string | null;
      suggested_tool_id?: string | null;
    }>("/api/v1/captain-byte/respond", {
      method: "POST",
      body: JSON.stringify({
        session_id: input.session_id,
        step_id: input.step_id,
        student_message: input.message,
        operation_id: input.operation_id,
      }),
    });

    return {
      status: res.status ?? "ok",
      message: res.message ?? "No guidance available.",
      fact_ids: res.fact_ids ?? [],
      hypothesis: res.hypothesis ?? null,
      suggested_tool_id: res.suggested_tool_id ?? null,
    };
  },
} satisfies ExperiencePort;

export default experienceApi;
