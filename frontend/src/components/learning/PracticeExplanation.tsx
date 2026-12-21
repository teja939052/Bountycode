import {lazy,Suspense,useState} from "react";
const CodeTracer=lazy(()=>import("./CodeTracer"));
import type {PracticeReview} from "../../services/api/releasedPractice";
import GuidedTraceLab,{type TraceLab} from "./GuidedTraceLab";
import DryRunReplay from "./DryRunReplay";
import {labRuns,reviewedRun,reviewedVisualRun} from "../../utils/dryRunModel.mjs";

export default function PracticeExplanation({review,lab,solutionSequence}:{review?:PracticeReview;lab?:TraceLab;solutionSequence?:unknown}){
 const baseline=reviewedRun(review?.walkthrough);
 const optimized=baseline && reviewedRun(review?.optimized_walkthrough);
 const [strategy,setStrategy]=useState<"baseline"|"optimized">("baseline");
 const run=(strategy==="optimized" && optimized ? optimized : baseline)??labRuns(lab)??reviewedVisualRun(solutionSequence);
 const [mode,setMode]=useState<"dry_run"|"predict">("dry_run");
 const [inspect,setInspect]=useState(false);
 if(!review&&!lab&&!run)return null;
 return <section className="space-y-4" aria-label="Understand your answer">
  {review&&<div className="rounded-xl border p-4 space-y-2"><h3 className="font-semibold">Compare answers</h3><dl className="grid gap-2 sm:grid-cols-2"><div className="rounded-lg border p-3"><dt className="text-xs text-slate-600">Your choice</dt><dd className="whitespace-pre-wrap break-words">{review.selected.text}</dd></div><div className="rounded-lg border border-emerald-600 bg-emerald-50 p-3"><dt className="text-xs text-emerald-800">Correct choice</dt><dd className="whitespace-pre-wrap break-words">{review.correct.text}</dd></div></dl>{review.option_feedback&&<div className="text-sm"><strong>About your choice</strong><p className="whitespace-pre-wrap break-words">{review.option_feedback}</p></div>}</div>}
  {baseline&&optimized&&mode==="dry_run"&&<section aria-label="Compare approaches" className="grid gap-3 sm:grid-cols-2">
   {([["baseline",baseline],["optimized",optimized]] as const).map(([id,example])=>
    <button type="button" key={id} aria-pressed={strategy===id} onClick={()=>setStrategy(id)}
     className="rounded-lg border p-3 text-left aria-pressed:border-emerald-700 aria-pressed:bg-emerald-50">
     <strong>{id==="baseline"?"First approach":"Optimized approach"} · {example.title}</strong>
     {example.complexity&&<span className="block text-sm">Time {example.complexity.time} · Extra space {example.complexity.space}
      <span className="block">{example.complexity.assumptions}</span></span>}
    </button>)}
  </section>}
  {run&&lab&&<div role="group" aria-label="Solution study mode" className="flex flex-wrap gap-2">{(["dry_run","predict"] as const).map(m=><button type="button" key={m} aria-pressed={mode===m} onClick={()=>setMode(m)} className={"rounded-lg border px-4 py-2 text-sm "+(mode===m?"border-emerald-700 bg-emerald-50":"")}>{m==="dry_run"?"Step-by-step dry run":"Predict and explore"}</button>)}</div>}
  {run&&(mode==="dry_run"||!lab)?<><DryRunReplay run={run} source={run.source?.code}/>{run.source&&<section className="space-y-2"><button type="button" aria-expanded={inspect} className="rounded border px-3 py-2 text-sm" onClick={()=>setInspect(x=>!x)}>{inspect?"Hide source analysis":"Inspect solution source"}</button>{inspect&&<Suspense fallback={<p role="status">Opening source analysis…</p>}><CodeTracer code={run.source.code} language={run.source.language}/></Suspense>}</section>}</>:lab?<GuidedTraceLab lab={lab}/>:null}
  {!run&&!lab&&<p className="text-sm text-slate-600">A reviewed visual walkthrough is not available for this question yet.</p>}
 </section>;
}
