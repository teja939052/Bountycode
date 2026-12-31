import { requestWithRetry as request } from "./request";
import type { ExperiencePort, LinkTarget, Screen, Command, Skill, StudyProfile, ActivityCard, RepairObligation } from "@/components/learning/experience/contracts";
import type { DailyPlan } from "@/components/learning/PreparationWorkspace";

type EvidenceRow = { skill_id: string; name: string; domain: string; mastery_level: unknown; status?: string; distinct_questions: number };
type Evidence = { skills: EvidenceRow[]; repairs?: RepairObligation[]; reviews_due: number | null; completed_missions: number | null; independent_attempts: number | null; as_of: string };

function canonicalLevel(value: unknown): number | null {
  if (typeof value === "string" && /^level_[0-5]$/.test(value)) return Number(value.slice(-1));
  return typeof value === "number" && Number.isInteger(value) && value >= 0 && value <= 5 ? value : null;
}
function mapSkill(row: EvidenceRow): Skill {
  const mastery = row.status === "insufficient_evidence" || row.distinct_questions === 0 ? null : canonicalLevel(row.mastery_level);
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
  const plan = await request<DailyPlan>("/api/v1/study/today" + query, { ...fresh, timeoutMs: 70_000 }, 0);
  if (!Array.isArray(plan.missions) || !Array.isArray(plan.targets)) throw new Error("Invalid daily plan response");
  return { kind: "today", plan };
}
async function profile(): Promise<StudyProfile> {
  return request<StudyProfile>("/api/v1/study/preferences", fresh);
}
type ReleasedQuestion = { id: string; title: string; skill_id: string; type: string; format?: string; difficulty: string; estimated_minutes: number; companies: string[] };
async function releasedActivities(company?: string): Promise<ActivityCard[]> {
  const query = new URLSearchParams({ limit: "100", order: "curriculum" });
  if (company) query.set("company", company);
  const first = await request<{ questions: ReleasedQuestion[]; pages: number; total: number }>("/api/v1/questions/browse?" + query, fresh);
  // Bound the initial workspace payload. The catalog route supports pagination.
  return first.questions.map(q => ({ id: q.id, title: q.title, domain: q.skill_id.split(".")[0],
    kind: q.type, minutes: q.estimated_minutes, difficulty: q.difficulty, launchable: q.format === "single",
    reason: q.format === "single" ? "Released question · server-owned formative practice" : "This question format requires a separate grading integration." }));
}
import {curriculumStageLabels,type CurriculumSequence} from '@/components/learning/experience/curriculumSequence';
type ReleasedLesson = {released?:boolean;curriculum?:CurriculumSequence;id:string;title?:string;domain?:string;skill_id?:string;difficulty?:string;duration_min?:number;est_minutes?:number;language?:string|null};
async function releasedLessons():Promise<ActivityCard[]> {
  const [catalog, preferences] = await Promise.all([
    request<{lessons:ReleasedLesson[]}>("/api/v1/lessons/journey?preparation_scope=true",fresh), profile()
  ]);
  return catalog.lessons.filter(l=>l.released===true && (!l.language || [preferences.language,...(preferences.additional_languages??[])].includes(l.language))).map(l=>({
    id:l.id,title:l.title||l.id,domain:l.skill_id?.split(".")[0]||l.domain||"foundations",
    kind:"Interactive lesson",minutes:l.duration_min??l.est_minutes??0,difficulty:l.difficulty||"mixed",
    launchable:true,destination:"/lessons/"+encodeURIComponent(l.id),
    reason:(l.curriculum?curriculumStageLabels[l.curriculum.stage]+" · ":"")+"Released formative teaching · independent checks establish mastery separately."
  }));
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
      case "journey": {
        const [evidence, lessons] = await Promise.allSettled([
          request<Evidence>("/api/v1/study/evidence", fresh).then(value => {
            if (!Array.isArray(value.skills)) throw new Error("Invalid evidence response");
            return value.skills.map(mapSkill);
          }),
          releasedLessons(),
        ]);
        for (const result of [evidence, lessons]) {
          if (result.status === "rejected") {
            const error = result.reason;
            if (error?.status === 401 || error?.status === 403 || error?.name === "AbortError" || /session (expired|changed)/i.test(String(error?.message ?? ""))) throw error;
          }
        }
        const unavailable: ('evidence'|'lessons')[] = [];
        if (evidence.status === "rejected") unavailable.push("evidence");
        if (lessons.status === "rejected") unavailable.push("lessons");
        return {kind:"journey", skills:evidence.status === "fulfilled" ? evidence.value : [], lessons:lessons.status === "fulfilled" ? lessons.value : [], unavailable};
      }
      case "progress": {
        const evidence = await request<Evidence>("/api/v1/study/evidence", fresh);
        const skills = evidence.skills.map(mapSkill);
        return { kind: "progress", skills, repairs: evidence.repairs, reviews_due: evidence.reviews_due,
            completed_missions: evidence.completed_missions, independent_attempts: evidence.independent_attempts,
            as_of: evidence.as_of };
      }
      case "companies": {
        const p = await profile();
        return { kind: "companies", available_companies: p.options, targets: await Promise.all(p.targets.map(async t => {
          const company = p.options.find(c => c.id === t.company_id);
          const role = company?.roles.find(r => r.id === t.role_id);
          const base = {id:t.company_id+":"+t.role_id, company_id:t.company_id, role_id:t.role_id, company:company?.name??t.company_id, role:role?.name??t.role_id, deadline:t.deadline};
          try {
            const query = new URLSearchParams({role:t.role_id,limit:"24"});
            const lens = await request<{readiness:import("@/components/learning/CompanyReadiness").Readiness;note:string;pages?:number;total?:number;activities:{id:string;title:string;domain:string;kind:string;minutes:number;difficulty:string;launchable:boolean;destination:string|null;reason:string}[]}>("/api/v1/company-prep/lens/"+encodeURIComponent(t.company_id)+"?"+query,fresh);
            if (!Array.isArray(lens.activities) || !lens.readiness) throw new Error("Invalid company lens response");
            return {...base, readiness:lens.readiness, blueprint_note:lens.note, pages:lens.pages??1, total:lens.total??lens.activities.length, activities:lens.activities.map(a=>({...a,launchable:a.launchable&&!!a.destination,destination:a.destination??undefined}))};
          } catch(error) {
            const e=error as {status?:number;name?:string;message?:string};
            if(e.status===401||e.status===403||e.name==="AbortError"||/session (expired|changed)/i.test(e.message??""))throw error;
            return {...base,readiness:{status:"blueprint_unverified" as const,score:null},activities:[],blueprint_note:"Company preparation is temporarily unavailable.",unavailable:true};
          }
        })) };
      }

      case "practice": return { kind: "practice", activities: [] }; // PracticeLibrary owns the paginated released catalogue.
      case "assessments": {
        const catalog = await request<{skills:{skill_id:string;available:number}[]}>("/api/v1/questions/assessment/catalog",fresh);
        return {kind:"assessments",activities:catalog.skills.map(s=>({id:s.skill_id,title:s.skill_id.replaceAll("."," · ").replaceAll("_"," "),domain:s.skill_id.split(".")[0],kind:"Independent concept check",difficulty:"mixed",minutes:0,launchable:true,destination:"/prepare/assessment/"+encodeURIComponent(s.skill_id),reason:s.available+" unused or resumable released checks"}))};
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
          body: JSON.stringify({ revision: command.revision, language: command.language, additional_languages: command.additional_languages,
            targets: command.targets, weekday_minutes: command.weekday_minutes,
            preparation_deadline: command.preparation_deadline, preparation_goal: command.preparation_goal,
            academic_year: command.academic_year, experience_level: command.experience_level }),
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
