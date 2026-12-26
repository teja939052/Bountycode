import { requestWithRetry as request } from "./request.ts";
import { createOfflineEventQueue } from "../../utils/offlineEventQueue.mjs";

const eventQueue=createOfflineEventQueue();
const ownerId=async()=>{
  try{
    const {default:store}=await import("../../store/authStore.ts");
    return store.getState().user?.id||"anonymous";
  }catch{return "anonymous";}
};
const offline=(error:unknown)=>{
  const status=(error as {status?:number})?.status;
  return status===0||(typeof navigator!=="undefined"&&navigator.onLine===false);
};
async function replayQueuedAnalytics(owner:string){
  if(typeof navigator!=="undefined"&&navigator.onLine===false)return;
  return eventQueue.replay(owner,async payload=>{
    const current=await ownerId();
    if(current!==owner)throw Object.assign(Error("Account changed; keep this event queued"),{status:409});
    const result=await request("/api/v1/analytics/track",{method:"POST",body:JSON.stringify(payload)},0);
    return result as {accepted?:boolean};
  });
}
if(typeof window!=="undefined")window.addEventListener("online",()=>{void ownerId().then(replayQueuedAnalytics)});

/**
 * Learning loop analytics.
 *
 * Tracks every step of the student's journey through a lesson.
 * These events power the product metrics that matter:
 *   - lesson_started, discovery_completed, hint_used
 *   - build_attempted, build_failed, build_passed
 *   - transfer_attempted, mastery_achieved
 *   - boss_started, boss_passed, next_level_started
 */
export const analyticsApi = {
  async track(event: string, properties: Record<string, unknown> = {}) {
    const consentGranted = typeof window !== "undefined" && window.localStorage.getItem("cookie_consent") === "accepted";
    if (!consentGranted) return { accepted: false, consent_required: true };
    const payload={ event, properties, timestamp: new Date().toISOString(), analytics_consent: "granted", ...(event==="page_view"?{path:String(properties.path??"")}: {}) };
    const owner=await ownerId();
    try{
      const result=await request("/api/v1/analytics/track", {
      method: "POST",
      body: JSON.stringify(payload),
      });
      void replayQueuedAnalytics(owner);
      return result;
    }catch(error){
      if(offline(error)){await eventQueue.enqueue(owner,payload);return {queued:true,acknowledged:false};}
      return null;
    }
  },

  pending(owner:string){return eventQueue.list(owner);},
  resolvePending(owner:string,eventId:string,action:"retry"|"discard"){return eventQueue.resolve(owner,eventId,action);},

  // Learning loop events
  lessonStarted(lessonId: string, worldId: string) {
    return this.track("lesson_started", { lesson_id: lessonId, world_id: worldId });
  },
  discoveryCompleted(lessonId: string) {
    return this.track("discovery_completed", { lesson_id: lessonId });
  },
  hintUsed(lessonId: string, hintIndex: number) {
    return this.track("hint_used", { lesson_id: lessonId, hint_index: hintIndex });
  },
  buildAttempted(lessonId: string, code: string) {
    return this.track("build_attempted", { lesson_id: lessonId, code_length: code.length });
  },
  buildFailed(lessonId: string, attempt: number) {
    return this.track("build_failed", { lesson_id: lessonId, attempt });
  },
  buildPassed(lessonId: string, attempts: number) {
    return this.track("build_passed", { lesson_id: lessonId, attempts });
  },
  transferAttempted(lessonId: string) {
    return this.track("transfer_attempted", { lesson_id: lessonId });
  },
  masteryAchieved(lessonId: string, worldId: string, diamonds: number) {
    return this.track("mastery_achieved", { lesson_id: lessonId, world_id: worldId, diamonds });
  },
  bossStarted(lessonId: string) {
    return this.track("boss_started", { lesson_id: lessonId });
  },
  bossPassed(lessonId: string, attempts: number) {
    return this.track("boss_passed", { lesson_id: lessonId, attempts });
  },
  nextLevelStarted(lessonId: string) {
    return this.track("next_level_started", { lesson_id: lessonId });
  },
};

export default analyticsApi;
