import { requestWithRetry as request, clearApiCache } from "./request";
import type { ExperiencePort, LinkTarget, Screen, Command } from "@/components/learning/experience/contracts";
import type { DailyPlan } from "@/components/learning/PreparationWorkspace";

// Only the Today proposal contract is currently bound. Other workspace areas
// navigate to their existing routes until their server session contracts pass E2E.
// Never invent company data, progress, session revisions or completion responses.
let displayedPlan: DailyPlan | null = null;

async function loadPlan(minutes?: number): Promise<Screen> {
  displayedPlan = null;
  clearApiCache();
  const query = minutes === undefined ? "" : `?budget_minutes=${minutes}`;
  const plan = await request<DailyPlan>(`/api/v1/study/today${query}`);
  if (!plan || !Array.isArray(plan.missions) || !Array.isArray(plan.targets) ||
      !Number.isInteger(plan.budget_minutes)) throw Error("Invalid daily plan response");
  displayedPlan = plan;
  return { kind: "today", plan };
}

export const experienceApi = {
  async load(target: LinkTarget): Promise<Screen> {
    if (target.area !== "today") throw Error("This workspace area has not been connected");
    return loadPlan();
  },
  async execute(command: Command, _operationId: string): Promise<Screen> {
    if (command.kind === "budget") {
      if (!Number.isInteger(command.minutes) || command.minutes < 0 || command.minutes > 720)
        throw Error("Invalid study budget");
      return loadPlan(command.minutes);
    }
    if (command.kind === "launch_mission") {
      const plan = displayedPlan;
      const mission = plan?.missions.find(m => m.id === command.mission_id);
      if (!plan || plan.revision !== command.revision || !mission || mission.kind !== "lesson" ||
          !mission.content_id || mission.status !== "planned")
        throw Error("This activity is not available for launch");
      window.location.assign(`/lessons/${encodeURIComponent(mission.content_id)}`);
      return { kind: "today", plan };
    }
    throw Error("This command requires an integrated server-owned session");
  },
  async submit(_input: Parameters<ExperiencePort["submit"]>[0]): ReturnType<ExperiencePort["submit"]> {
    throw Error("Server-owned workspace assessment sessions are not connected");
  },
  async coach(_input: Parameters<ExperiencePort["coach"]>[0]): ReturnType<ExperiencePort["coach"]> {
    throw Error("Server-owned workspace coaching context is not connected");
  },
} satisfies ExperiencePort;

export default experienceApi;
