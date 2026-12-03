import { requestWithRetry as request } from "./request";
import type { ExperiencePort, LinkTarget, Screen, Command, Skill, StudyProfile } from "@/components/learning/experience/contracts";
import type { DailyPlan } from "@/components/learning/PreparationWorkspace";

type EvidenceRow = { skill_id: string; name: string; domain: string; mastery_level: unknown; distinct_questions: number };
type Evidence = { skills: EvidenceRow[]; reviews_due: number | null; completed_missions: number | null; independent_attempts: number | null; as_of: string };

function canonicalLevel(value: unknown): number | null {
  if (typeof value === "string" && /^level_[0-5]$/.test(value)) return Number(value.slice(-1));
  return typeof value === "number" && Number.isInteger(value) && value >= 0 && value <= 5 ? value : null;
}
function mapSkill(row: EvidenceRow): Skill {
  const mastery = canonicalLevel(row.mastery_level);
  return {
    id: row.skill_id, title: row.name, domain: row.domain, mastery,
    independent_count: row.distinct_questions,
    status: mastery === 5 ? "mastered" : "available",
    reason: mastery === null ? "Canonical mastery not measured" : "Recorded canonical mastery",
  };
}
const fresh = { cache: "no-store" as const };
async function today(minutes?: number): Promise<Screen> {
  const query = minutes === undefined ? "" : "?budget_minutes=" + encodeURIComponent(String(minutes));
  const plan = await request<DailyPlan>("/api/v1/study/today" + query, fresh);
  if (!Array.isArray(plan.missions) || !Array.isArray(plan.targets)) throw new Error("Invalid daily plan response");
  return { kind: "today", plan };
}
async function profile(): Promise<StudyProfile> {
  return request<StudyProfile>("/api/v1/study/preferences", fresh);
}
function unavailable(feature: string): never {
  throw new Error(feature + " is not connected to a verified, server-owned activity session yet.");
}

// The old adapter silently reloaded a list after a launch or answer. Do not
// pretend that a command succeeded. Only expose confirmed API contracts.
export const experienceApi: ExperiencePort = {
  async load(target: LinkTarget): Promise<Screen> {
    switch (target.area) {
      case "today": return today();
      case "profile": return { kind: "profile", profile: await profile() };
      case "journey":
      case "progress": {
        const evidence = await request<Evidence>("/api/v1/study/evidence", fresh);
        const skills = evidence.skills.map(mapSkill);
        return target.area === "journey" ? { kind: "journey", skills } :
          { kind: "progress", skills, reviews_due: evidence.reviews_due,
            completed_missions: evidence.completed_missions, independent_attempts: evidence.independent_attempts,
            as_of: evidence.as_of };
      }
      case "companies": {
        const p = await profile();
        return { kind: "companies", targets: p.targets.map(t => {
          const company = p.options.find(c => c.id === t.company_id);
          const role = company?.roles.find(r => r.id === t.role_id);
          return { id: t.company_id + ":" + t.role_id, company: company?.name ?? t.company_id,
            role: role?.name ?? t.role_id, deadline: t.deadline,
            readiness: { status: "blueprint_unverified", score: null },
            activities: [], blueprint_note: "Target saved. Verified role blueprint and released activities required." };
        }) };
      }
      case "practice": return unavailable("Trusted question practice");
      case "assessments": return unavailable("Mock assessment");
      case "interview": return unavailable("Adaptive interview");
    }
  },
  async execute(command: Command, operationId: string): Promise<Screen> {
    switch (command.kind) {
      case "budget": return today(command.minutes);
      case "update_profile": {
        const saved = await request<StudyProfile>("/api/v1/study/preferences", {
          method: "PUT", cache: "no-store",
          body: JSON.stringify({ revision: command.revision, language: command.language,
            targets: command.targets, weekday_minutes: command.weekday_minutes }),
        });
        return { kind: "profile", profile: saved };
      }
      default: return unavailable(command.kind.replaceAll("_", " "));
    }
  },
  async submit() { return unavailable("Server-graded submission"); },
  async coach() { return unavailable("Session-grounded Captain Byte"); },
};
export default experienceApi;
