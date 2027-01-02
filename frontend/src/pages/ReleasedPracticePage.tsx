import VisualReplay from "../components/learning/VisualReplay";
import PracticeReview from "../components/learning/PracticeReview";
import PracticeSolutionLab from "../components/learning/PracticeSolutionLab";
import NextMission from '../components/learning/NextMission';
import {useEffect,useRef,useState} from "react";
import {Link,useParams} from "react-router-dom";
import {QuestionRenderer,type Answer,type Result} from "../components/learning/QuestionRenderer";
import {releasedPracticeApi,type PracticeView} from "../services/api/releasedPractice";
// Rendering guard only. The server owns eligibility, hint exposure and grading.
function confirmedView(value:PracticeView,questionId:string,previous?:PracticeView){
 if(value.mode!=="formative"||value.verified_completion!==false||!value.session_id||
   value.question?.id!==questionId||value.question.encounter_id!==value.session_id||!value.question.version||
   (previous&&(value.session_id!==previous.session_id||value.question.version!==previous.question.version))||
   !Array.isArray(value.hints)||value.hints.some(hint=>typeof hint!=="string")||
   !Number.isSafeInteger(value.hints_remaining)||value.hints_remaining<0||
   (value.result!==null&&(value.result?.status!=="accepted"||typeof value.result.correct!=="boolean"||value.result.can_retry!==false))){
   throw Error("Practice session or graded result was not confirmed. Reload the session.");
 }
 return value;
}
export default function ReleasedPracticePage(){
 const {questionId=""}=useParams();
 return <PracticeSession key={questionId} questionId={questionId}/>;
}
function PracticeSession({questionId}:{questionId:string}){
 const [view,setView]=useState<PracticeView|null>(null);
 const [loading,setLoading]=useState(true),[error,setError]=useState(""),[reload,setReload]=useState(0),[busy,setBusy]=useState(false);
 const epoch=useRef(0),lock=useRef(false),hintOperation=useRef<string|null>(null),answerOperation=useRef<string|null>(null);
 useEffect(()=>{
  const e=++epoch.current;lock.current=false;hintOperation.current=null;answerOperation.current=null;setView(null);setLoading(true);setError("");setBusy(false);
  releasedPracticeApi.start(questionId).then(v=>{if(epoch.current===e)setView(confirmedView(v,questionId))}).catch(err=>{if(epoch.current===e)setError(err instanceof Error?err.message:"Practice unavailable.")}).finally(()=>{if(epoch.current===e)setLoading(false)});
  return()=>{epoch.current++};
 },[questionId,reload]);
 async function submit(a:Answer,operationId:string):Promise<Result>{
  if(!view||lock.current||hintOperation.current||(answerOperation.current!==null&&answerOperation.current!==operationId)||!("option_ids" in a)||a.option_ids.length!==1)throw Error("Choose one option. Resolve any pending hint first.");
  const e=epoch.current;lock.current=true;answerOperation.current=operationId;setBusy(true);setError("");
  try{const v=confirmedView(await releasedPracticeApi.answer(view.session_id,view.question.version,operationId,a.option_ids[0]),questionId,view);if(!v.result)throw Error("No confirmed verdict");if(epoch.current===e){setView(v);answerOperation.current=null}return v.result}
  finally{if(epoch.current===e){lock.current=false;setBusy(false)}}
 }
 async function hint(){
  if(!view||lock.current||answerOperation.current||view.result||view.hints_remaining<=0)return;
  const e=epoch.current;lock.current=true;setBusy(true);setError("");hintOperation.current??=crypto.randomUUID();
  try{const v=confirmedView(await releasedPracticeApi.hint(view.session_id,view.question.version,hintOperation.current),questionId,view);if(epoch.current===e){setView(v);hintOperation.current=null}}
  catch(err){if(epoch.current===e)setError("Hint not confirmed. Retry the hint or reload before answering.")}
  finally{if(epoch.current===e){lock.current=false;setBusy(false)}}
 }
 return <main className="mx-auto max-w-3xl space-y-5 p-4 text-slate-900 sm:p-6">
  <Link to="/prepare?area=practice" className="text-sm underline">Back to practice</Link>
  <header><p className="text-xs uppercase tracking-wide opacity-70">Released question · formative practice</p><h1 className="mt-1 text-2xl font-semibold">Apply your understanding</h1><p className="mt-2 text-sm opacity-75">Your answer and hint use are saved on the server. This practice does not award independent mastery.</p></header>
  {loading&&<p role="status">Opening practice…</p>}{error&&<div role="alert" className="rounded-xl border border-red-200 bg-red-50 p-3 text-red-800"><p>{error}</p><button onClick={()=>setReload(n=>n+1)} className="mt-2 underline">Reload session</button></div>}
  {view&&<>{view.result?<section className="space-y-3 rounded-2xl border border-slate-200 bg-white p-5"><h2 className="font-semibold">{view.question.prompt}</h2><p role="status" className="text-lg font-semibold">{view.result.correct?"Correct":"Review this concept"}</p><p>{view.result.feedback}</p>{view.review&&<PracticeReview key={view.session_id+":review"} review={view.review}/>} {view.visuals?.solution_sequence&&<VisualReplay key={view.session_id+":solution"} frames={view.visuals.solution_sequence} title="Solution walkthrough"/>}{view.visuals?.solution&&<PracticeSolutionLab key={view.session_id+":lab"} lab={view.visuals.solution}/>}<Link to="/prepare?area=practice" className="inline-block rounded-lg border px-4 py-2">Choose another question</Link><Link to="/prepare?area=journey" className="ml-3 underline">Review concepts</Link><NextMission excludePath={"/prepare/practice/"+encodeURIComponent(questionId)}/></section>:<>{view.visuals&&<VisualReplay key={view.session_id+":problem"} frames={view.visuals.neutral_sequence??[view.visuals.neutral]} title="Understand the problem" extra={(view.visuals.hint_sequences??view.visuals.hints.map(f=>f?[f]:null)).slice(0,view.hints.length)}/>}<QuestionRenderer key={view.session_id+":"+view.question.version} question={view.question} mode="practice" submit={submit} submissionBlocked={hintOperation.current!==null}/><section className="rounded-2xl border border-slate-200 bg-white p-5"><h2 className="font-semibold">Progressive hints</h2><p className="mt-1 text-sm text-slate-600" aria-live="polite">{view.hints.length} of {view.hints.length+view.hints_remaining} hints revealed</p>{hintOperation.current!==null&&busy&&<p role="status" className="mt-2 text-sm">Confirming hint exposure. You can edit your answer while you wait.</p>}{view.hints.length>0&&<ol aria-label="Authored hints revealed" aria-live="polite" aria-relevant="additions" className="mt-2 list-decimal space-y-2 pl-5">{view.hints.map((h,i)=><li key={i} className="text-sm">{h}</li>)}</ol>}<button disabled={busy||!!answerOperation.current||!view.hints_remaining} className="mt-3 rounded-lg border px-4 py-2 text-sm disabled:opacity-50" onClick={()=>void hint()}>{hintOperation.current?"Retry hint":view.hints_remaining?"Reveal next hint":"No more hints"}</button></section></>}</>}
 </main>
}
