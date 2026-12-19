import {useMemo,useState} from "react";
import type {TeachingCase} from "./TeachingCaseLab";
import {alignContrastLines,comparePredictions,type Prediction} from "./contrastModel";

const blank=():[Prediction,Prediction]=>[{text:"",noOutput:false},{text:"",noOutput:false}];
export default function ContrastReasoningLab({cases}:{cases:[TeachingCase,TeachingCase]}){
 const [selected,setSelected]=useState<number[]>([]),[showChanges,setShowChanges]=useState(false),[answers,setAnswers]=useState(blank),[reason,setReason]=useState(""),[result,setResult]=useState<ReturnType<typeof comparePredictions>|null>(null);
 const lines=useMemo(()=>alignContrastLines(cases[0].code,cases[1].code),[cases]);
 const ready=answers.every(a=>a.noOutput||a.text.length>0);
 const changed=lines.flatMap((l,i)=>l.changed?[i]:[]);
 const selectedCount=selected.filter(i=>lines[i]?.changed).length;
 const reset=()=>{setSelected([]);setShowChanges(false);setAnswers(blank());setReason("");setResult(null)};
 const update=(i:number,p:Prediction)=>{setAnswers(old=>i===0?[p,old[1]]:[old[0],p]);setResult(null)};
 return <section aria-label="Contrast reasoning lab" className="my-4 space-y-5 rounded-xl border border-emerald-200 bg-white p-4 text-slate-900">
  <header><p className="text-xs font-semibold text-emerald-800">OBSERVE / PREDICT / EXPLAIN</p><h3 className="text-lg font-semibold">What changes the outcome?</h3><p className="mt-1 text-sm">Compare the two authored programs. Find the changed lines, predict both outputs independently, and explain the rule before revealing the results.</p></header>
  <div className="grid grid-cols-2 gap-2 text-sm font-semibold"><span>{cases[0].label}</span><span>{cases[1].label}</span></div>
  {lines.length? <div className="overflow-x-auto rounded border border-slate-200" aria-label="Aligned source comparison">
   {lines.map((line,i)=><button key={i} type="button" aria-pressed={selected.includes(i)} aria-label={"Select comparison row "+(i+1)} onClick={()=>setSelected(old=>old.includes(i)?old.filter(n=>n!==i):[...old,i])} className={"grid w-full grid-cols-2 gap-2 border-b border-slate-100 text-left font-mono text-xs "+(showChanges&&line.changed?"bg-emerald-100":selected.includes(i)?"bg-slate-100":"bg-white")}>
    <span className="whitespace-pre-wrap break-all p-2"><span className="mr-2 text-slate-500">{line.lineA??"—"}</span>{line.a??"—"}</span>
    <span className="whitespace-pre-wrap break-all p-2"><span className="mr-2 text-slate-500">{line.lineB??"—"}</span>{line.b??"—"}</span>
   </button>)}
  </div>:<div className="grid gap-2 sm:grid-cols-2">{cases.map((item,i)=><pre key={i} className="overflow-auto whitespace-pre-wrap rounded bg-slate-50 p-3 text-xs">{item.code}</pre>)}</div>}
  {lines.length>0&&<div><button type="button" className="rounded border border-emerald-700 px-3 py-2 text-sm" onClick={()=>setShowChanges(v=>!v)}>{showChanges?"Hide line differences":"Check changed lines"}</button>{showChanges&&<p role="status" className="mt-2 text-sm">{selectedCount} of {changed.length} differing rows selected; {selected.length-selectedCount} unchanged rows selected. Green rows show textual differences, not proof of semantic causation.</p>}</div>}
  <div className="grid gap-4 sm:grid-cols-2">{cases.map((item,i)=><div key={i}><label className="block text-sm font-semibold">Prediction for {item.label}<textarea rows={3} spellCheck={false} disabled={answers[i].noOutput} value={answers[i].text} onChange={e=>update(i,{text:e.target.value,noOutput:false})} className="mt-1 block w-full rounded border border-slate-300 p-2 font-mono text-sm"/></label><label className="mt-2 flex items-center gap-2 text-sm"><input type="checkbox" checked={answers[i].noOutput} onChange={e=>update(i,{text:"",noOutput:e.target.checked})}/>Predict no output for {item.label}</label></div>)}</div>
  <label className="block text-sm font-semibold">Which operation or rule explains the difference (or lack of difference)?<textarea rows={3} value={reason} onChange={e=>setReason(e.target.value)} placeholder="Write your reasoning before comparison" className="mt-1 block w-full rounded border border-slate-300 p-2 text-sm"/></label>
  <div className="flex flex-wrap gap-2"><button type="button" disabled={!ready||!reason.trim()} onClick={()=>setResult(comparePredictions(cases,answers))} className="rounded bg-emerald-700 px-4 py-2 font-semibold text-white disabled:opacity-50">Compare both predictions</button><button type="button" onClick={reset} className="rounded border border-slate-300 px-4 py-2 text-sm">Reset experiment</button></div>
  {result&&<div aria-live="polite" className="space-y-3 rounded border border-emerald-200 bg-emerald-50 p-3"><p className="font-semibold">{result.feedback}</p>{cases.map((item,i)=><article key={i}><h4 className="text-sm font-semibold">{item.label}: {result.correct[i]?"Matches":"Does not match"}</h4><pre className="mt-1 whitespace-pre-wrap rounded bg-white p-2 font-mono text-sm">{item.illustrative_output||"(no output)"}</pre><p className="mt-1 text-sm">{item.reasoning}</p></article>)}<p className="text-sm">Compare your written reasoning with these explanations. Written reasoning is not automatically graded.</p></div>}
  <p className="text-xs text-slate-600">Authored case comparison, not a live compiler or independent assessment. This local interaction records no XP, mastery, or retention evidence.</p>
 </section>;
}
