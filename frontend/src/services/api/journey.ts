import { requestWithRetry as request } from "./request.ts";

import type {DailyPlan} from "../../components/learning/PreparationWorkspace";
async function fetchTodayPlan():Promise<DailyPlan> {
  return request<DailyPlan>("/api/v1/study/today", {cache:"no-store"});
}

export const journeyApi = {
  /** Canonical journey state — character position + world map + today's activity. */
  getState() {
    return request("/api/v1/journey/state");
  },
  /** Today's plan from the canonical Study Engine. */
  getToday() {
    return fetchTodayPlan();
  },
  /** Record a completed learning activity and fan-out to mastery / SRS / Diamonds. */
  recordActivity(payload: Record<string, unknown>) {
    return request("/api/v1/study/activity", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
  /** World level detail (for the level-player overlay). */
  getWorldView(worldId: string) {
    return request(`/api/v1/worlds/${worldId}`);
  },
  /** Get world by id (alias for getWorldView). */
  getWorld(worldId: string) {
    return request(`/api/v1/worlds/${worldId}`);
  },
  /** Get learner progress snapshot. */
  getProgress() {
    return request("/api/v1/journey/progress");
  },
  /** Get a specific mission. */
  getMission(missionId: string) {
    return request(`/api/v1/journey/missions/${encodeURIComponent(missionId)}`);
  },
  /** Get a specific boss mission. */
  getBoss(missionId: string) {
    return request(`/api/v1/journey/boss/${encodeURIComponent(missionId)}`);
  },
  /** Complete a mission and record evidence. */
  completeMission(missionId: string, payload: Record<string, unknown>) {
    return request(`/api/v1/journey/missions/${encodeURIComponent(missionId)}/complete`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
  /** Attempt a boss battle. */
  attemptBoss(missionId: string, payload: Record<string, unknown>) {
    return request(`/api/v1/journey/boss/${encodeURIComponent(missionId)}/attempt`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
  attemptLevel(worldId: string, levelId: string, payload: Record<string, unknown>) {
    return request(`/api/v1/worlds/${worldId}/levels/${levelId}/attempt`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
  completeLevel(worldId: string, levelId: string, payload: Record<string, unknown>) {
    return request(`/api/v1/worlds/${worldId}/levels/${levelId}/complete`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
};

export default journeyApi;
