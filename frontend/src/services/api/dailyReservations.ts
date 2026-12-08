import {requestWithRetry as request} from "./request";
import type {Mission} from "../../components/learning/PreparationWorkspace";
export type Reservation={mission_id:string;action_id:string;content_id:string;version:string;date:string;status:"in_progress"|"completed"|"cancelled";revision:number;step_index:number;phase:"learn"|"assessment";verified_completion:false};
const base="/api/v1/study/missions";
export const reservations={
 get:(id:string)=>request<Reservation>(base+"/"+encodeURIComponent(id),{cache:"no-store"}),
 start:(m:Mission,budget:number)=>request<Reservation>(base+"/start",{method:"POST",body:JSON.stringify({action_id:m.id,version:m.version,budget_minutes:budget})},0),
 bookmark:(r:Reservation,step_index:number,phase:Reservation["phase"])=>request<Reservation>(base+"/"+encodeURIComponent(r.mission_id)+"/bookmark",{method:"PUT",body:JSON.stringify({revision:r.revision,step_index,phase})},0),
 cancel:(id:string)=>request<Reservation>(base+"/"+encodeURIComponent(id)+"/cancel",{method:"POST"},0)
};
export async function openReservedLesson(m:Mission,budget:number){
 const r=m.mission_id?await reservations.get(m.mission_id):await reservations.start(m,budget);
 if(r.status!=="in_progress"||r.action_id!==m.id||r.content_id!==m.content_id||r.version!==m.version)throw Error("Plan changed; reload before starting.");
 return "/lessons/"+encodeURIComponent(r.content_id)+"?mission="+encodeURIComponent(r.mission_id);
}
