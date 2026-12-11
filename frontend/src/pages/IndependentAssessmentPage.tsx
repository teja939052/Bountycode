import {useEffect,useRef,useState} from "react";
import {Link,useParams,useSearchParams} from "react-router-dom";
import {QuestionRenderer,type QuestionView,type Result,type Answer} from "../components/learning/QuestionRenderer";
import {requestWithRetry as request} from "../services/api/request";
type DiagnosticState="unknown"|"supporting"|"conflicting"|"confirmed"|"not_supported"|"resolved"|"retest_required"|"retained"|"retention_gap";
type Outcome=Result & {mastery_level:string|null;attempt_id:string|null;formative_only?:boolean;repair_resolution_verified?:boolean;diagnostic?:{misconception_id:string;state:DiagnosticState;next_action:string;targeted_explanation?:string;repair_activity?:string}};
const diagnosticCopy:Record<DiagnosticState,string>={
 unknown:"There is not enough specific evidence to identify the cause of this mistake.",
 supporting:"One response suggests a possible misunderstanding. A separate question is needed to check it.",
 conflicting:"Your responses give mixed evidence. Another question can help distinguish the cause.",
 confirmed:"Two distinct independent responses support the same misconception. Targeted concept repair is recommended.",
 not_supported:"Your current evidence does not support this particular misconception.",
 resolved:"You passed the independent transfer check for this specific misconception. Future review is still important.",
 retest_required:"This transfer did not establish resolution. More targeted practice and a fresh released check are needed.",
 retained:"You recalled this concept on a delayed independent check. Your review schedule has been updated.",
 retention_gap:"This delayed check indicates a retrieval gap. Review the underlying concept and practice again."
};
type View={session_id:string;completed:boolean;question?:QuestionView;result?:Outcome|null;repair_mission_id?:string;repair_resolution_verified?:boolean;repair_phase?:"guided"|"transfer"|null;repair_instruction?:string;retention_review?:boolean};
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
 return <main className="mx-auto max-w-3xl space-y-5 p-4 text-slate-900 sm:p-6">
  <Link to="/prepare?area=assessments" className="text-sm underline">Back to concept checks</Link>
  <header><p className="text-xs font-semibold uppercase tracking-wide text-emerald-700">{view?.repair_phase==="guided"?"Guided repair":view?.retention_review?"Delayed retrieval":"Independent evidence"}</p><h1 className="mt-2 text-2xl font-semibold">Check your understanding</h1><p className="mt-2 text-sm opacity-75">{view?.repair_phase==="guided"?"Use the explanation to rebuild your reasoning. This exercise does not award mastery.":"One independently answered question. No hints or tutor assistance. Your first answer contributes to your recorded skill evidence."}</p></header>
  {view?.repair_instruction&&!view.completed&&<aside className="rounded-lg border p-4 text-sm">{view.repair_instruction}</aside>}
  {view?.repair_mission_id&&!view.repair_phase&&<p className="rounded-lg border p-3 text-sm">General repair follow-up: this check contributes skill evidence, not proof of a specific misconception’s resolution.</p>}
  {error?<div role="alert" className="rounded-xl border border-red-200 bg-red-50 p-4 text-red-800">{error}<button onClick={()=>setRetry(x=>x+1)} className="ml-3 underline">Retry</button></div>:!view?<p role="status">Opening your concept check…</p>:view.completed&&view.result?<section className="space-y-3 rounded-2xl border border-slate-200 bg-white p-5"><h2 className="text-xl font-semibold">{view.result.correct?"Correct":"More practice will help"}</h2><p>{view.result.feedback}</p>{view.result.diagnostic&&<aside className="rounded-lg border border-slate-200 p-3 text-sm" aria-label="Diagnostic evidence"><h3 className="font-semibold">Understanding your reasoning</h3><p className="mt-1">{diagnosticCopy[view.result.diagnostic.state]??diagnosticCopy.unknown}</p>{view.result.diagnostic.state==='confirmed'&&<div className="mt-3 space-y-2"><p>{view.result.diagnostic.targeted_explanation}</p><p className="font-medium">Try this repair activity:</p><p>{view.result.diagnostic.repair_activity}</p></div>}</aside>}<p className="text-sm">{view.result.formative_only?"Guided repair only. No mastery credit awarded.":`Recorded skill mastery: ${view.result.mastery_level?.replace("_"," ")??"not measured"}. A single result does not establish placement readiness.`}</p><div className="flex flex-wrap gap-4"><Link to="/prepare?area=progress" className="underline">View evidence</Link><Link to="/prepare?area=practice" className="underline">Guided practice</Link><Link to="/lessons" className="underline">Review concepts</Link>{view.result.diagnostic?.state==="confirmed"&&<Link to={"/repair/"+encodeURIComponent(skillId)} className="rounded-lg border px-3 py-2">Start targeted repair</Link>}{view.repair_mission_id?<Link to={"/repair/"+encodeURIComponent(skillId)} className="rounded-lg border px-3 py-2">{view.repair_phase==="guided"&&view.result.correct?"Continue to independent transfer":view.repair_phase==="guided"?"Try guided repair again":"Return to repair review"}</Link>:<button onClick={()=>setParams({},{replace:true})} className="rounded-lg border px-3 py-2">Next unused check</button>}</div></section>:view.question?<QuestionRenderer key={view.question.encounter_id} question={view.question} mode="assessment" submit={submit}/>:<p role="alert">No active question.</p>}
 </main>
}
