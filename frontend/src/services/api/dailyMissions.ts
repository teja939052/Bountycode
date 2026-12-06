import {requestWithRetry as request} from "./request";
import type {Mission} from "../../components/learning/PreparationWorkspace";
export type DailyMissionView={mission_id:string;action_id:string;content_id:string;version:string;study_date:string;status:"in_progress"|"completed"|"cancelled";revision:number;step_index:number;phase:"learn"|"assessment";estimated_minutes:number;verified_completion:false};
const base="/api/v1/study/missions";
export const dailyMissions={
  get:(id:string)=>request<DailyMissionView>(base+"/"+encodeURIComponent(id),{cache:"no-store"}),
  start:(m:Mission,budget:number)=>request<DailyMissionView>(base+"/start",{method:"POST",body:JSON.stringify({action_id:m.id,version:m.version,budget_minutes:budget})},0),
  bookmark:(m:DailyMissionView,step_index:number,phase:DailyMissionView["phase"])=>request<DailyMissionView>(base+"/"+encodeURIComponent(m.mission_id)+"/bookmark",{method:"PUT",body:JSON.stringify({revision:m.revision,step_index,phase})},0),
  cancel:(id:string)=>request<DailyMissionView>(base+"/"+encodeURIComponent(id)+"/cancel",{method:"POST"},0)
};
export async function openDailyLesson(m:Mission,budget:number){
  if(m.kind!=="lesson"||!m.content_id||!m.version||!["planned","in_progress"].includes(m.status))throw Error("No available lesson mission");
  const result=m.mission_id?await dailyMissions.get(m.mission_id):await dailyMissions.start(m,budget);
  if(result.status!=="in_progress"||result.content_id!==m.content_id||result.version!==m.version)throw Error("Mission changed; refresh your plan");
  return "/lessons/"+encodeURIComponent(result.content_id)+"?mission="+encodeURIComponent(result.mission_id);
}
