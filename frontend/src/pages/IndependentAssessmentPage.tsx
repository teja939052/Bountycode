import RewardHud from "../components/learning/experience/RewardHud";
import NextMission from '../components/learning/NextMission';
import {useEffect,useRef,useState,lazy,Suspense} from "react";
import {Link,useParams,useSearchParams} from "react-router-dom";
import {QuestionRenderer,type QuestionView,type Result,type Answer} from "../components/learning/QuestionRenderer";
import {requestWithRetry as request} from "../services/api/request";
const EarnedBadgeMotion=lazy(()=>import("../components/learning/experience/EarnedBadgeMotion"));
type DiagnosticState="unknown"|"supporting"|"conflicting"|"confirmed"|"not_supported"|"resolved"|"retest_required"|"retained"|"retention_gap";
type CheckKind='acquisition'|'transfer'|'retention';
type Outcome=Result & {check_kind?:CheckKind;context_check_verified?:boolean;xp_awarded?:number;reward_receipt?:{new_badges?:string[];new_level?:number;old_level?:number;level_up?:boolean;coins_earned?:number;stars_earned?:number};new_repair_mission_id?:string|null;mastery_level:string|null;attempt_id:string|null;formative_only?:boolean;repair_resolution_verified?:boolean;diagnostic?:{misconception_id:string;state:DiagnosticState;next_action:string;targeted_explanation?:string;repair_activity?:string}};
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
type View={concept_lesson_id?:string;concept_lesson_version?:string;check_kind?:CheckKind;session_id:string;completed:boolean;question?:QuestionView;result?:Outcome|null;repair_mission_id?:string;repair_resolution_verified?:boolean;repair_phase?:"guided"|"transfer"|null;repair_instruction?:string;retention_review?:boolean};
export default function IndependentAssessmentPage(){
 const {skillId=""}=useParams();
 const [params,setParams]=useSearchParams();
 const sessionId=params.get("session"), lessonId=params.get("lesson");
 const [view,setView]=useState<View|null>(null),[error,setError]=useState(""),[retry,setRetry]=useState(0);
 const generation=useRef(0);
 useEffect(()=>{
   const epoch=++generation.current;setError("");setView(null);
   const promise=sessionId?request<View>("/api/v1/questions/assessment/"+encodeURIComponent(sessionId),{cache:"no-store"}):
    request<View>("/api/v1/questions/assessment/start",{method:"POST",body:JSON.stringify({skill_id:skillId,...(lessonId?{lesson_id:lessonId}:{})})},0);
   promise.then(v=>{if(generation.current!==epoch)return;if(!sessionId){setParams({session:v.session_id,...(lessonId?{lesson:lessonId}:{})},{replace:true});return;}setView(v)})
   .catch(e=>{if(generation.current===epoch)setError(e instanceof Error?e.message:"Assessment unavailable.")});
   return()=>{generation.current++};
 },[skillId,sessionId,lessonId,retry,setParams]);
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
  <header><p className="text-xs font-semibold uppercase tracking-wide text-emerald-700">{view?.repair_phase==="guided"?"Guided repair":view?.retention_review?"Delayed retrieval":"Independent evidence"}</p><h1 className="mt-2 text-2xl font-semibold">{view?.concept_lesson_id?"Concept interview challenge":"Check your understanding"}</h1><p className="mt-2 text-sm opacity-75">{view?.repair_phase==="guided"?"Use the explanation to rebuild your reasoning. This exercise does not award mastery.":"One independently answered question. No hints or tutor assistance. Your first answer contributes to your recorded skill evidence."}</p></header>
  {view?.concept_lesson_id&&<p className="text-sm text-slate-600">Independent interview-style application of this lesson. <Link className="underline" to={"/lessons/"+encodeURIComponent(view.concept_lesson_id)}>Return to concept</Link></p>}
  {view?.check_kind&&<div className="rounded-xl border border-emerald-200 bg-emerald-50/60 p-4"><p className="text-xs font-semibold uppercase tracking-wide text-emerald-800">{view.check_kind==='retention'?'Delayed retrieval':view.check_kind==='transfer'?'Apply it in a new context':'Build independent evidence'}</p><p className="mt-1 text-sm text-slate-700">{view.check_kind==='retention'?'A fresh task after a scheduled interval from earlier demonstrated learning.':view.check_kind==='transfer'?'Use the principle in a different reviewed situation, without hints.':'A new task to establish the source concept before more advanced checks.'}</p></div>}
  {view?.repair_instruction&&!view.completed&&<aside className="rounded-lg border p-4 text-sm">{view.repair_instruction}</aside>}
  {view?.repair_mission_id&&!view.repair_phase&&<p className="rounded-lg border p-3 text-sm">General repair follow-up: this check contributes skill evidence, not proof of a specific misconception’s resolution.</p>}
  {error?<div role="alert" className="rounded-xl border border-red-200 bg-red-50 p-4 text-red-800">{error}<button onClick={()=>setRetry(x=>x+1)} className="ml-3 underline">Retry</button></div>:!view?<p role="status">Opening your concept check…</p>:view.completed&&view.result?<section className="space-y-3 rounded-2xl border border-slate-200 bg-white p-5"><h2 className="text-xl font-semibold">{view.result.correct?"Correct":"More practice will help"}</h2><p>{view.result.feedback}</p>{view.result.context_check_verified&&<p className="text-sm font-medium text-emerald-800">{view.result.correct?"Independent context check passed and recorded.":"Independent check recorded; transfer or retention was not established."}</p>}{typeof view.result.xp_awarded==="number"&&view.result.xp_awarded>0&&<p className="rounded-lg bg-emerald-50 p-3 font-semibold text-emerald-800">+{view.result.xp_awarded} XP · Recorded reward</p>}{view.result.reward_receipt&&<div className="rounded-xl border border-emerald-200 bg-white p-4"><h3 className="font-semibold text-emerald-900">Recorded achievement</h3>{!view.result.formative_only&&view.result.correct&&(view.result.reward_receipt.level_up===true||!!view.result.reward_receipt.new_badges?.length)&&<Suspense fallback={null}><EarnedBadgeMotion key={view.result.attempt_id??"recorded"}/></Suspense>}{view.result.reward_receipt.level_up===true&&<p className="mt-2 font-semibold">Level {view.result.reward_receipt.new_level} reached</p>}{!!view.result.reward_receipt.new_badges?.length&&<p className="mt-2 text-sm">Badges unlocked: {view.result.reward_receipt.new_badges.map(id=>id.replaceAll("_"," ")).join(", ")}</p>}<p className="mt-2 text-sm text-slate-600">{view.result.reward_receipt.coins_earned??0} coins · {view.result.reward_receipt.stars_earned??0} stars</p><div className="mt-3"><RewardHud/></div></div>}{view.result.diagnostic&&<aside className="rounded-lg border border-slate-200 p-3 text-sm" aria-label="Diagnostic evidence"><h3 className="font-semibold">Understanding your reasoning</h3><p className="mt-1">{diagnosticCopy[view.result.diagnostic.state]??diagnosticCopy.unknown}</p>{view.result.diagnostic.state==='confirmed'&&<div className="mt-3 space-y-2"><p>{view.result.diagnostic.targeted_explanation}</p><p className="font-medium">Try this repair activity:</p><p>{view.result.diagnostic.repair_activity}</p></div>}</aside>}<p className="text-sm">{view.result.formative_only?"Guided repair only. No mastery credit awarded.":`Recorded skill mastery: ${view.result.mastery_level?.replace("_"," ")??"not measured"}. A single result does not establish placement readiness.`}</p><div className="flex flex-wrap gap-4"><Link to="/prepare?area=progress" className="underline">View evidence</Link><Link to="/prepare?area=practice" className="underline">Guided practice</Link><Link to="/lessons" className="underline">Review concepts</Link>{(view.result.diagnostic?.state==="confirmed"||(!view.result.correct&&view.result.new_repair_mission_id))&&!view.repair_mission_id&&<Link to={"/repair/"+encodeURIComponent(skillId)} className="rounded-lg border px-3 py-2">Start targeted repair</Link>}{view.repair_mission_id?<Link to={"/repair/"+encodeURIComponent(skillId)} className="rounded-lg border px-3 py-2">{view.repair_phase==="guided"&&view.result.correct?"Continue to independent transfer":view.repair_phase==="guided"?"Try guided repair again":"Return to repair review"}</Link>:<button onClick={()=>setParams(view.concept_lesson_id?{lesson:view.concept_lesson_id}:{},{replace:true})} className="rounded-lg border px-3 py-2">Next unused check</button>}</div>{!view.result.new_repair_mission_id&&!view.repair_mission_id&&view.result.diagnostic?.state!=="confirmed"&&<NextMission excludePath={"/prepare/assessment/"+encodeURIComponent(skillId)}/>}</section>:view.question?<QuestionRenderer key={view.question.encounter_id} question={view.question} mode="assessment" submit={submit}/>:<p role="alert">No active question.</p>}
 </main>
}
