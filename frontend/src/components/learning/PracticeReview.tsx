import {useState} from "react";
import type {PracticeReview as Review} from "../../services/api/releasedPractice";
import VisualReplay from "./VisualReplay";
export default function PracticeReview({review}:{review:Review}){
  const [optimized,setOptimized]=useState(false);
  const run=optimized&&review.optimized_walkthrough?review.optimized_walkthrough:review.walkthrough;
  return <section className="space-y-3 rounded-xl border border-slate-200 p-4" aria-label="Answer review">
    <h3 className="font-semibold">Compare your answer</h3>
    <div className="grid gap-2 sm:grid-cols-2">
      <div className="rounded-lg border p-3"><p className="text-xs text-slate-600">Your choice</p><p>{review.selected.text}</p></div>
      <div className="rounded-lg border border-teal-300 bg-teal-50 p-3"><p className="text-xs text-teal-800">Correct choice</p><p>{review.correct.text}</p></div>
    </div>
    {review.option_feedback&&<p className="text-sm">{review.option_feedback}</p>}
    {review.optimized_walkthrough&&<div role="group" aria-label="Approach" className="flex gap-2">
      {[false,true].map(v=><button key={String(v)} type="button" aria-pressed={optimized===v} className="rounded border px-3 py-2 aria-pressed:border-teal-700 aria-pressed:bg-teal-50" onClick={()=>setOptimized(v)}>{v?"Optimized approach":"First approach"}</button>)}
    </div>}
    {run&&<><VisualReplay key={run.title} frames={run.frames} title={run.title} source={run.source?.code}/>
      <p className="text-xs text-slate-600">Authored walkthrough · source-linked model, not a live execution.</p>
      {run.complexity&&<p className="text-sm">Time {run.complexity.time} · Extra space {run.complexity.space}. {run.complexity.assumptions}</p>}</>}
  </section>;
}
