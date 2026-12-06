import {useEffect,useRef,useState} from "react";
import {Link,useParams,useSearchParams} from "react-router-dom";
import {QuestionRenderer,type QuestionView,type Result,type Answer} from "../components/learning/QuestionRenderer";
import {requestWithRetry as request} from "../services/api/request";
type Outcome=Result & {mastery_level:string;attempt_id:string;retention_verified?:boolean;misconception_candidate?:string|null;open_repair_id?:string|null;repair_resolution_verified?:boolean};
type View={session_id:string;completed:boolean;question?:QuestionView;result?:Outcome|null;repair_mission_id?:string;repair_resolution_verified?:boolean;review_card_id?:string};
export default function IndependentAssessmentPage(){
 const {skillId=""}=useParams();
 const [params,setParams]=useSearchParams();
 const sessionId=params.get("session");
 const [view,setView]=useState<View|null>(null),[error,setError]=useState(""),[retry,setRetry]=useState(0);
 const generation=useRef(0);
 useEffect(()=>{
   const epoch=++generation.current;setError("");setView(null);
   const promise=sessionId?request<View>("/api/v1/questions/assessment/"+encodeURIComponent(sessionId),{cache:"no-store"}):
    request<View>("/api/v1/questions/assessment/start",{method:"POST",body:JSON.stringify({skill_id:skillId})},0);
   promise.then(v=>{if(generation.current!==epoch)return;if(!sessionId){setParams({session:v.session_id},{replace:true});return;}setView(v)})
   .catch(e=>{if(generation.current===epoch)setError(e instanceof Error?e.message:"Assessment unavailable.")});
   return()=>{generation.current++};
 },[skillId,sessionId,retry,setParams]);
 async function submit(answer:Answer,op:string):Promise<Result>{
   if(!view?.question||!("option_ids" in answer)||answer.option_ids.length!==1)throw Error("Select one option");
   const epoch=generation.current;
   const v=await request<View>("/api/v1/questions/assessment/"+encodeURIComponent(view.session_id)+"/answer",{method:"POST",body:JSON.stringify({operation_id:op,option_id:answer.option_ids[0],version:view.question.version})},0);
   if(!v.completed||!v.result)throw Error("No recorded result");
   if(generation.current===epoch)setView(v);
   return v.result;
 }
 return <main className="mx-auto max-w-2xl space-y-5 p-5">
  <Link to="/prepare?area=assessments" className="text-sm underline">Back to concept checks</Link>
  <header><p className="text-xs font-semibold uppercase tracking-wide text-emerald-700">Independent evidence</p><h1 className="mt-2 text-2xl font-semibold">Check your understanding</h1><p className="mt-2 text-sm opacity-75">One independently answered question. No hints or tutor assistance. Your first answer contributes to your recorded skill evidence.</p></header>
  {view?.repair_mission_id&&<p className="rounded-lg border p-3 text-sm">{view.repair_resolution_verified?"Targeted retest passed. The linked repair was resolved using recorded evidence.":"Repair follow-up: only a reviewed, targeted retest from a distinct question family can resolve this mission."}</p>}
  {view?.review_card_id&&<p className="rounded-lg border p-3 text-sm">Due review: answer independently. Delayed-retention credit requires a reviewed distinct question family and a prior successful observation at least 24 hours earlier.</p>}
  {error?<div role="alert" className="rounded-xl border p-4">{error}<button onClick={()=>setRetry(x=>x+1)} className="ml-3 underline">Retry</button></div>:!view?<p role="status">Opening your concept check…</p>:view.completed&&view.result?<section className="space-y-3 rounded-2xl border p-5"><h2 className="text-xl font-semibold">{view.result.correct?"Correct":"More practice will help"}</h2><p>{view.result.feedback}</p>{view.result.retention_verified&&<p className="rounded-lg border p-3 text-sm">Verified delayed retrieval recorded.</p>}{view.result.misconception_candidate&&<p className="text-sm">Possible misconception: {view.result.misconception_candidate.replaceAll("_"," ").replaceAll("."," · ")}. This is a candidate inferred from the reviewed answer option, not a confirmed diagnosis.</p>}{view.result.open_repair_id&&<Link className="inline-block rounded-lg border px-3 py-2" to={"/repair/"+encodeURIComponent(skillId)}>Open corrective review</Link>}<p className="text-sm">Recorded skill mastery: {view.result.mastery_level.replace("_"," ")}. A single result does not establish placement readiness.</p><div className="flex flex-wrap gap-4"><Link to="/prepare?area=progress" className="underline">View evidence</Link><Link to="/prepare?area=practice" className="underline">Guided practice</Link><Link to="/lessons" className="underline">Review concepts</Link>{view.review_card_id?<Link to="/prepare?area=progress" className="rounded-lg border px-3 py-2">Return to review queue</Link>:view.repair_mission_id?<Link to={"/repair/"+encodeURIComponent(skillId)} className="rounded-lg border px-3 py-2">Return to repair review</Link>:<button onClick={()=>setParams({},{replace:true})} className="rounded-lg border px-3 py-2">Next unused check</button>}</div></section>:view.question?<QuestionRenderer key={view.question.encounter_id} question={view.question} mode="assessment" submit={submit}/>:<p role="alert">No active question.</p>}
 </main>
}
