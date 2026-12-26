import {useEffect,useState} from "react";
import GuideCreature from "./GuideCreature";
import {Link} from "react-router-dom";
import {ArrowRight,Compass,RefreshCw} from "lucide-react";
import {requestWithRetry as request} from "../../services/api/request";
import {missionDestination,planEmptyMessage,type DailyPlan} from "./PreparationWorkspace";

export function resolveContinuation(plan:DailyPlan,excludePath?:string){
 const mission=plan.missions.find(m=>m.id===plan.next_action_id&&(m.status==="planned"||m.status==="in_progress"));
 if(!mission)return null;
 const destination=missionDestination(mission);
 if(!destination||destination===excludePath)return null;
 return {mission,destination};
}

export default function NextMission({excludePath}:{excludePath?:string}){
 const [plan,setPlan]=useState<DailyPlan|null>(null),[error,setError]=useState(false),[retry,setRetry]=useState(0);
 useEffect(()=>{let live=true;const controller=new AbortController();setPlan(null);setError(false);
 request<DailyPlan>("/api/v1/study/today",{cache:"no-store",signal:controller.signal},0)
 .then(p=>{if(!Array.isArray(p.missions)||!Number.isInteger(p.revision))throw Error("Invalid plan");if(live)setPlan(p)})
 .catch(()=>{if(live)setError(true)});
 return()=>{live=false;controller.abort()};
 },[excludePath,retry]);
 const next=plan?resolveContinuation(plan,excludePath):null;
 return <section className="mt-5 rounded-2xl border border-[#d5e5d8] bg-[#f4f8f4] p-5 text-[#17231c]" aria-label="Continue your journey">
 <div className="mb-3 flex items-center gap-2 text-sm font-semibold text-emerald-800"><span className="w-10 shrink-0"><GuideCreature state="idle"/></span> Cresnel · Next on your journey</div>
 {error?<p role="alert" className="text-sm">Your updated plan could not be loaded. <button className="underline" onClick={()=>setRetry(n=>n+1)}><RefreshCw size={14} className="inline"/> Retry</button></p>:!plan?<p role="status" className="text-sm">Checking your updated study plan…</p>:next?<><h3 className="text-xl font-semibold">{next.mission.title}</h3><p className="mt-1 text-sm text-slate-600">{next.mission.estimated_minutes} min · {next.mission.kind.replaceAll("_"," ")}</p><p className="mt-2 text-sm text-slate-600">{next.mission.reason.join(" · ")}</p><Link className="mt-4 inline-flex items-center gap-2 rounded-lg bg-[#146b43] px-4 py-3 text-sm font-semibold text-white" to={next.destination}>Continue mission <ArrowRight size={17}/></Link></>:<p className="text-sm text-slate-700">{plan.next_action_id?"Your plan still points to the current activity or an unavailable destination. Review the plan before continuing.":planEmptyMessage(plan)}</p>}
 <Link className="mt-3 block text-sm font-medium text-emerald-800 underline" to="/prepare?area=today">View today's plan</Link>
 </section>
}
