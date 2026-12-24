import CresnelDoubts from "../components/learning/CresnelDoubts";
import {practiceContextFacts} from "../utils/cresnelContext.mjs";
import PracticeVisualSequence from "../components/learning/PracticeVisualSequence";
import PracticeExplanation from "../components/learning/PracticeExplanation";
import NextMission from '../components/learning/NextMission';
import {useEffect,useRef,useState} from "react";
import {Link,useParams} from "react-router-dom";
import {QuestionRenderer,type Answer,type Result} from "../components/learning/QuestionRenderer";
import {releasedPracticeApi,type PracticeView,type PracticeFrame} from "../services/api/releasedPractice";
import {publicContent} from "../utils/publicContent.mjs";
export default function ReleasedPracticePage(){
 const {questionId=""}=useParams();
 return <ReleasedPracticeSession key={questionId} questionId={questionId}/>;
}
function ReleasedPracticeSession({questionId}:{questionId:string}){
 const [publicPreview,setPublicPreview]=useState<{prompt:string;options:string[];neutral?:PracticeFrame;neutralSequence?:PracticeFrame[]}|null>(null);
 const [view,setView]=useState<PracticeView|null>(null);
 const [loading,setLoading]=useState(true),[error,setError]=useState(""),[reload,setReload]=useState(0),[busy,setBusy]=useState(false);
 const epoch=useRef(0),lock=useRef(false),hintOperation=useRef<string|null>(null),answerOperation=useRef<string|null>(null);
 useEffect(()=>{
  const e=++epoch.current;lock.current=false;hintOperation.current=null;answerOperation.current=null;setView(null);setPublicPreview(null);setLoading(true);setError("");setBusy(false);
  // A public statement is only a read-only preview while the server opens the encounter.
  // Never construct a QuestionView, grade, hint or award evidence from CDN data.
  void publicContent.get("question",questionId).then(payload=>{
   if(epoch.current===e&&typeof payload?.prompt==="string"&&Array.isArray(payload.options))setPublicPreview({prompt:payload.prompt,options:payload.options,neutral:payload.neutral,neutralSequence:payload.neutral_sequence});
  }).catch(()=>{});
  releasedPracticeApi.start(questionId).then(v=>{if(epoch.current===e)setView(v)}).catch(err=>{if(epoch.current===e)setError(err instanceof Error?err.message:"Practice unavailable.")}).finally(()=>{if(epoch.current===e)setLoading(false)});
  return()=>{epoch.current++};
 },[questionId,reload]);
 async function submit(a:Answer,operationId:string):Promise<Result>{
  if(!view||lock.current||hintOperation.current||(answerOperation.current!==null&&answerOperation.current!==operationId)||!("option_ids" in a)||a.option_ids.length!==1)throw Error("Choose one option. Resolve any pending hint first.");
  const e=epoch.current;lock.current=true;answerOperation.current=operationId;setBusy(true);setError("");
  try{const v=await releasedPracticeApi.answer(view.session_id,view.question.version,operationId,a.option_ids[0]);if(!v.result)throw Error("No verdict");if(epoch.current===e){setView(v);answerOperation.current=null}return v.result}
  finally{if(epoch.current===e){lock.current=false;setBusy(false)}}
 }
 async function hint(){
  if(!view||lock.current||answerOperation.current||view.result||view.hints_remaining<=0)return;
  const e=epoch.current;lock.current=true;setBusy(true);setError("");hintOperation.current??=crypto.randomUUID();
  try{const v=await releasedPracticeApi.hint(view.session_id,view.question.version,hintOperation.current);if(epoch.current===e){setView(v);hintOperation.current=null}}
  catch(err){if(epoch.current===e)setError("Hint not confirmed. Retry the hint or reload before answering.")}
  finally{if(epoch.current===e){lock.current=false;setBusy(false)}}
 }
 return <main className="mx-auto max-w-3xl space-y-5 p-4 text-slate-900 sm:p-6">
  <Link to="/prepare?area=practice" className="text-sm underline">Back to practice</Link>
  <header><p className="text-xs uppercase tracking-wide opacity-70">Released question · formative practice</p><h1 className="mt-1 text-2xl font-semibold">Apply your understanding</h1><p className="mt-2 text-sm opacity-75">Your answer and hint use are saved on the server. This practice does not award independent mastery.</p></header>
  {loading&&<p role="status">Opening practice…</p>}
  {loading&&!view&&!error&&publicPreview&&<section aria-label="Public question preview" className="space-y-3 rounded-2xl border border-slate-200 bg-white p-4"><p className="text-sm text-slate-600">Read-only public preview · awaiting server confirmation</p><p className="whitespace-pre-wrap break-words">{publicPreview.prompt}</p>{publicPreview.neutral&&<PracticeVisualSequence neutral={publicPreview.neutral} neutralSequence={publicPreview.neutralSequence}/>}<ol className="space-y-2">{publicPreview.options.map((option,i)=><li key={i} className="rounded-lg border p-3 text-sm break-words">{String.fromCharCode(65+i)}. {option}</li>)}</ol><p className="text-xs text-slate-600">Answering, hints and explanations unlock when the server confirms this session.</p></section>}{error&&<div role="alert" className="rounded-xl border border-red-200 bg-red-50 p-3 text-red-800"><p>{error}</p><button onClick={()=>setReload(n=>n+1)} className="mt-2 underline">Reload session</button></div>}
  {view&&<>{view.result?<section className="space-y-3 rounded-2xl border border-slate-200 bg-white p-5"><h2 className="font-semibold">{view.question.prompt}</h2><p role="status" className="text-lg font-semibold">{view.result.correct?"Correct":"Review this concept"}</p><p>{view.result.feedback}</p>{view.visuals?.neutral&&<PracticeVisualSequence neutral={view.visuals.neutral} neutralSequence={view.visuals.neutral_sequence} hintSequences={view.visuals.hint_sequences}/>}{!!view.visuals?.solution_sequence?.length&&<PracticeVisualSequence title="Reviewed solution animation" neutral={view.visuals.solution_sequence[0]} neutralSequence={view.visuals.solution_sequence}/>}<PracticeExplanation key={view.session_id+":"+view.question.version} review={view.review} lab={view.visuals?.solution}/><Link to="/prepare?area=practice" className="inline-block rounded-lg border px-4 py-2">Choose another question</Link><Link to="/prepare?area=journey" className="ml-3 underline">Review concepts</Link><NextMission excludePath={"/prepare/practice/"+encodeURIComponent(questionId)}/></section>:<>{view.visuals?.neutral&&<PracticeVisualSequence neutral={view.visuals.neutral} neutralSequence={view.visuals.neutral_sequence} hintSequences={view.visuals.hint_sequences} hints={view.visuals.hints} revealedCount={view.hints.length}/>}<QuestionRenderer key={view.session_id+":"+view.question.version} question={view.question} mode="practice" submit={submit}/><section className="rounded-2xl border border-slate-200 bg-white p-5"><h2 className="font-semibold">Progressive hints</h2>{view.hints.map((h,i)=><div key={i} className="mt-3 space-y-2"><p className="text-sm">{i+1}. {h}</p></div>)}<button disabled={busy||!!answerOperation.current||!view.hints_remaining} className="mt-3 rounded-lg border px-4 py-2 text-sm disabled:opacity-50" onClick={()=>void hint()}>{hintOperation.current?"Retry hint":view.hints_remaining?"Reveal next hint":"No more hints"}</button></section></>}</>}
  {view&&<CresnelDoubts key={view.session_id+":"+view.question.version} scope="practice" reviewOnly lessonSlug={questionId} title={view.result?.status==="accepted"?"Review your reasoning":"Understand the problem"} facts={practiceContextFacts(view)} feedback={view.result?.status==="accepted"?view.result.correct:null}/>}
 </main>
}
