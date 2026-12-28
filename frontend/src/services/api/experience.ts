import { requestWithRetry as request } from "./request";
import type { ActivityCard, ExperiencePort, LinkTarget, Screen, Command, Skill, StudyProfile } from "@/components/learning/experience/contracts";
import type { DailyPlan } from "@/components/learning/PreparationWorkspace";

type EvidenceRow = { skill_id: string; name: string; domain: string; mastery_level: unknown; status?:string; distinct_questions: number };
type Evidence = { skills: EvidenceRow[]; reviews_due: number | null; completed_missions: number | null; independent_attempts: number | null; as_of: string };

function canonicalLevel(value: unknown): number | null {
  if (typeof value === "string" && /^level_[0-5]$/.test(value)) return Number(value.slice(-1));
  return typeof value === "number" && Number.isInteger(value) && value >= 0 && value <= 5 ? value : null;
}
export function mapSkill(row: EvidenceRow): Skill {
  const hasValidEvidenceCount = Number.isInteger(row.distinct_questions) && row.distinct_questions >= 0;
  const independentCount = hasValidEvidenceCount ? row.distinct_questions : 0;
  const mastery = !hasValidEvidenceCount || independentCount === 0 ? null : canonicalLevel(row.mastery_level);
  return {
    id: row.skill_id, title: row.name, domain: row.domain, mastery,
    independent_count: independentCount,
    status: mastery === 5 ? "mastered" : "available",
    reason: !hasValidEvidenceCount ? "Evidence count unavailable" : mastery === null ? "Canonical mastery not measured" : "Recorded canonical mastery",
  };
}
export function mapAssessmentCatalogItem(row: { skill_id: string; available: unknown }): ActivityCard {
  const hasValidCount = typeof row.available === "number" && Number.isSafeInteger(row.available) && row.available >= 0;
  const available = hasValidCount && typeof row.available === "number" ? row.available : 0;
  const launchable = hasValidCount && available > 0;
  const title = row.skill_id.replaceAll(".", " · ").replaceAll("_", " ");
  return {
    id: row.skill_id,
    title,
    domain: row.skill_id.split(".")[0],
    kind: "Independent concept check",
    difficulty: "mixed",
    minutes: 0,
    launchable,
    destination: launchable ? "/prepare/assessment/" + encodeURIComponent(row.skill_id) : undefined,
    reason: launchable
      ? available + " unused or resumable released checks"
      : hasValidCount
        ? "No unused or resumable released checks are available."
        : "Assessment availability could not be verified.",
  };
}

const fresh = { cache: "no-store" as const };
async function today(minutes?: number): Promise<Screen> {
  const query = minutes === undefined ? "" : "?budget_minutes=" + encodeURIComponent(String(minutes));
  const plan = await request<DailyPlan>("/api/v1/study/today" + query, { ...fresh, timeoutMs: 70_000 }, 0);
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
        return { kind: "companies", targets: await Promise.all(p.targets.map(async t => {
          const company = p.options.find(c => c.id === t.company_id);
          const role = company?.roles.find(r => r.id === t.role_id);
          return { id: t.company_id + ":" + t.role_id, company: company?.name ?? t.company_id,
            role: role?.name ?? t.role_id, deadline: t.deadline,
            readiness: { status: "blueprint_unverified", score: null },
            activities: [], blueprint_note: "Company lens loads canonical released activities directly." };
        })) };
      }
      case "practice": return { kind: "practice", activities: [] }; // PracticeLibrary owns the paginated released catalogue.
      case "assessments": {
        const catalog = await request<{skills:{skill_id:string;available:number}[]}>("/api/v1/questions/assessment/catalog",fresh);
        if (!Array.isArray(catalog.skills)) throw new Error("Invalid assessment catalog response");
        return {kind:"assessments",activities:catalog.skills.map(mapAssessmentCatalogItem)};
      }
      case "interview": return unavailable("Adaptive interview");
    }
  },
  async execute(command: Command, _operationId: string): Promise<Screen> {
    switch (command.kind) {
      case "budget": {
        const plan=await request<DailyPlan>("/api/v1/study/today/budget",{method:"PUT",cache:"no-store",timeoutMs:25_000,body:JSON.stringify({date:command.date,revision:command.revision,minutes:command.minutes})},0);
        if(!Array.isArray(plan.missions)||!Array.isArray(plan.targets))throw Error("Invalid daily plan response");
        return {kind:"today",plan};
      }
      case "update_profile": {
        const saved = await request<StudyProfile>("/api/v1/study/preferences", {
          method: "PUT", cache: "no-store",
          body: JSON.stringify({ revision: command.revision, language: command.language,
            targets: command.targets, weekday_minutes: command.weekday_minutes, preparation_deadline:command.preparation_deadline, preparation_goal:command.preparation_goal }),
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
