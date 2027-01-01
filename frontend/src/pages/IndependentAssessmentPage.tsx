import NextMission from '../components/learning/NextMission';
import {useEffect,useRef,useState} from "react";
import {Link,useParams,useSearchParams} from "react-router-dom";
import {QuestionRenderer,type QuestionView,type Result,type Answer} from "../components/learning/QuestionRenderer";
import {requestWithRetry as request} from "../services/api/request";
type CheckKind='acquisition'|'transfer'|'retention';
type Outcome=Result & {check_kind?:CheckKind;context_check_verified?:boolean;mastery_level:string;attempt_id:string;xp_awarded?:number;new_repair_mission_id?:string|null};
type View={check_kind?:CheckKind;session_id:string;completed:boolean;question?:QuestionView;result?:Outcome|null;repair_mission_id?:string;repair_resolution_verified?:false};
export default function IndependentAssessmentPage(){
 const {skillId=""}=useParams();
 const [params,setParams]=useSearchParams();
 const sessionId=params.get("session");
 const [view,setView]=useState<View|null>(null),[error,setError]=useState(""),[conflict,setConflict]=useState(false),[retry,setRetry]=useState(0);
 const generation=useRef(0);
 const resultSummary=useRef<HTMLElement|null>(null);
 useEffect(()=>{if(view?.completed&&view.result)resultSummary.current?.focus()},[view?.completed,view?.result]);
 useEffect(()=>{
   const epoch=++generation.current;setError("");setConflict(false);setView(null);
   const promise=sessionId?request<View>("/api/v1/questions/assessment/"+encodeURIComponent(sessionId),{cache:"no-store"}):
    request<View>("/api/v1/questions/assessment/start",{method:"POST",body:JSON.stringify({skill_id:skillId})},0);
   promise.then(v=>{if(generation.current!==epoch)return;if(!sessionId){setParams({session:v.session_id},{replace:true});return;}setView(v)})
   .catch(e=>{if(generation.current===epoch){setConflict(e?.status===409);setError(e instanceof Error?e.message:"Assessment unavailable.")}});
   return()=>{generation.current++};
 },[skillId,sessionId,retry,setParams]);
 async function submit(answer:Answer,op:string):Promise<Result>{
   if(!view?.question||!("option_ids" in answer)||answer.option_ids.length!==1)throw Error("Select one option");
   const epoch=generation.current;
   let v:View;
   try{v=await request<View>("/api/v1/questions/assessment/"+encodeURIComponent(view.session_id)+"/answer",{method:"POST",body:JSON.stringify({operation_id:op,option_id:answer.option_ids[0],version:view.question.version})},0)}
   catch(e){if(generation.current===epoch&&(e as {status?:number})?.status===409){setConflict(true);setError("Your answer was not confirmed.")}throw e}
   if(!v.completed||!v.result)throw Error("No recorded result");
   if(generation.current===epoch)setView(v);
   return v.result;
 }
 return <main className="mx-auto max-w-3xl space-y-5 p-4 text-slate-900 sm:p-6">
  <Link to="/prepare?area=assessments" className="text-sm underline">Back to concept checks</Link>
  <header><p className="text-xs font-semibold uppercase tracking-wide text-emerald-700">Independent evidence</p><h1 className="mt-2 text-2xl font-semibold">Check your understanding</h1><p className="mt-2 text-sm opacity-75">One independently answered question. No hints or tutor assistance. Your first answer contributes to your recorded skill evidence.</p></header>
  {view?.check_kind&&<div className="rounded-xl border border-emerald-200 bg-emerald-50/60 p-4"><p className="text-xs font-semibold uppercase tracking-wide text-emerald-800">{view.check_kind==='retention'?'Delayed retrieval':view.check_kind==='transfer'?'Apply it in a new context':'Build independent evidence'}</p><p className="mt-1 text-sm text-slate-700">{view.check_kind==='retention'?'A fresh task after a scheduled interval from earlier demonstrated learning.':view.check_kind==='transfer'?'Use the principle in a different reviewed situation, without hints.':'A new task to establish the source concept before more advanced checks.'}</p></div>}
  {view?.repair_mission_id&&<p className="rounded-lg border p-3 text-sm">Repair follow-up: this check contributes independent skill evidence, but does not verify resolution of a specific misconception or close the repair mission.</p>}
  {error?<div role="alert" className="rounded-xl border border-red-200 bg-red-50 p-4 text-red-800">{error}{conflict?<p className="mt-2">This reservation changed or is no longer available. <Link to="/dashboard" className="underline">Refresh your plan</Link> to see your current options.</p>:<button onClick={()=>setRetry(x=>x+1)} className="ml-3 underline">Retry</button>}</div>:!view?<p role="status">Opening your concept check…</p>:view.completed&&view.result?<section ref={resultSummary} tabIndex={-1} aria-labelledby="independent-assessment-result-title" className="space-y-3 rounded-2xl border border-slate-200 bg-white p-5 focus:outline-none focus:ring-2 focus:ring-emerald-700 focus:ring-offset-2"><h2 id="independent-assessment-result-title" className="text-xl font-semibold">{view.result.correct?"Correct":"More practice will help"}</h2><p>{view.result.feedback}</p>{view.result.context_check_verified&&<p className="text-sm font-medium text-emerald-800">{view.result.correct?'This independent context check was passed and recorded.':'This independent check was recorded; it does not establish successful transfer or retention.'}</p>}{typeof view.result.xp_awarded==="number"&&view.result.xp_awarded>0&&<p className="rounded-lg bg-emerald-50 p-3 font-semibold text-emerald-800">+{view.result.xp_awarded} XP · Recorded reward</p>}<p className="text-sm">Recorded skill mastery: {view.result.mastery_level.replace("_"," ")}. A single result does not establish placement readiness.</p>{!view.result.correct&&view.result.new_repair_mission_id&&<div className="rounded-xl border border-emerald-200 bg-emerald-50 p-4"><h3 className="font-semibold">Repair this knowledge gap</h3><p className="mt-1 text-sm text-slate-700">Your assessment generated a recorded repair mission. Review it before trying another independent check.</p><Link className="mt-3 inline-block rounded-lg bg-emerald-800 px-4 py-2 text-white" to={"/repair/"+encodeURIComponent(skillId)}>Open repair mission</Link></div>}<div className="flex flex-wrap gap-4"><Link to="/prepare?area=progress" className="underline">View evidence</Link><Link to="/prepare?area=practice" className="underline">Guided practice</Link><Link to="/lessons" className="underline">Review concepts</Link>{view.repair_mission_id?<Link to={"/repair/"+encodeURIComponent(skillId)} className="rounded-lg border px-3 py-2">Return to repair review</Link>:<button onClick={()=>setParams({},{replace:true})} className="rounded-lg border px-3 py-2">Next unused check</button>}</div>{!view.result.new_repair_mission_id&&!view.repair_mission_id&&<NextMission excludePath={"/prepare/assessment/"+encodeURIComponent(skillId)}/>}</section>:view.question?<QuestionRenderer key={view.question.encounter_id} question={view.question} mode="assessment" submit={submit}/>:<p role="alert">No active question.</p>}
 </main>
}
