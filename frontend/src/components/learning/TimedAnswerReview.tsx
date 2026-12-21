import {useEffect,useState} from "react";
import {timedPracticeApi,type TimedReviewItem,type TimedQuestionReview} from "../../services/api/timedPractice";
import PracticeExplanation from "./PracticeExplanation";
import PracticeVisualSequence from "./PracticeVisualSequence";
export default function TimedAnswerReview({sessionId,items}:{sessionId:string;items:TimedReviewItem[]}){
 const [selected,setSelected]=useState(""),[detail,setDetail]=useState<TimedQuestionReview|null>(null),[error,setError]=useState(""),[retry,setRetry]=useState(0);
 const choices=items.filter(x=>x.outcome!=="unanswered").sort((a,b)=>Number(a.outcome==="correct")-Number(b.outcome==="correct"));
 useEffect(()=>{let live=true;setDetail(null);setError("");if(selected)timedPracticeApi.review(sessionId,selected).then(v=>{if(live&&v.question.id===selected)setDetail(v)}).catch(e=>{if(live)setError(e instanceof Error?e.message:"Review unavailable")});return()=>{live=false}},[sessionId,selected,retry]);
 if(!choices.length)return null;
 return <section className="space-y-3 rounded-xl border p-3"><h2 className="font-semibold">Review submitted answers</h2><p className="text-sm">Revisit your reasoning after the timer has ended.</p><label className="block text-sm">Question<select value={selected} onChange={e=>{setSelected(e.target.value);setDetail(null)}} className="mt-1 block w-full rounded border p-2"><option value="">Choose a submitted question</option>{choices.map(x=><option key={x.id} value={x.id}>{x.outcome==="incorrect"?"Incorrect":"Correct"} · {x.skill_id.replaceAll("_"," ")} · {items.findIndex(i=>i.id===x.id)+1}</option>)}</select></label>
 {selected&&error?<p role="alert" className="text-sm">{error} <button className="underline" onClick={()=>setRetry(v=>v+1)}>Retry</button></p>:selected&&!detail?<p role="status" className="text-sm">Loading reviewed answer…</p>:null}
 {detail?.question.id===selected&&<div className="space-y-3"><p className="whitespace-pre-wrap break-words">{detail.question.question}</p>{detail.explanation&&<p className="whitespace-pre-wrap break-words text-sm">{detail.explanation}</p>}{detail.visuals?.neutral&&<PracticeVisualSequence key={selected+":visual"} neutral={detail.visuals.neutral} neutralSequence={detail.visuals.neutral_sequence} hintSequences={detail.visuals.hint_sequences}/>}<PracticeExplanation key={selected} review={detail.review} lab={detail.visuals?.solution} solutionSequence={detail.visuals?.solution_sequence}/></div>}
 </section>;
}
