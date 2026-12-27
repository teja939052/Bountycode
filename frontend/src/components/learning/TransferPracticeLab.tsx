import {useState,useId} from "react";
import {blankTransfer,predictionReady,reflectionReady,transferModes,type TransferMode,type TransferDraft,type CheckKind} from "./transferPracticeModel";
const checkLabels:Record<CheckKind,string>={manual:"Manual walkthrough or calculation",executed:"Ran or observed independently",hypothetical:"Hypothetical example",unchecked:"Not independently checked"};
export default function TransferPracticeLab({mode}:{mode:TransferMode}){
 const id=useId(),[draft,setDraft]=useState(blankTransfer),[stage,setStage]=useState<"predict"|"compare"|"review">("predict"),[kind,setKind]=useState<CheckKind|null>(null);
 const labels=transferModes[mode];
 const update=(i:number,value:string)=>setDraft(old=>old.map((v,j)=>i===j?value:v) as TransferDraft);
 const reset=()=>{setDraft(blankTransfer());setStage("predict");setKind(null)};
 const field=(i:number,disabled=false)=><label className="block text-sm font-medium" key={i}>{labels[i]}<textarea value={draft[i]} disabled={disabled} maxLength={2400} rows={3} onChange={e=>update(i,e.target.value)} className="mt-1 block w-full rounded border border-slate-300 bg-white p-2 text-sm disabled:bg-slate-50"/></label>;
 return <section aria-label="Transfer practice lab" className="my-4 space-y-4 rounded-xl border border-emerald-200 bg-white p-4 text-slate-900">
 <header><p className="text-xs font-semibold text-emerald-800">APPLY / CHECK / REFLECT</p><h3 className="text-lg font-semibold">{mode==="interview"?"Rehearse a concrete response":"Apply the rule to a new case"}</h3><p className="text-sm">Use the authored task above. Commit your reasoning before recording a check. This optional activity is not an assessment.</p></header>
 <ol className="grid grid-cols-3 gap-2 text-xs" aria-label="Practice stages">{(["predict","compare","review"] as const).map((s,i)=><li key={s} aria-current={stage===s?"step":undefined} className={"rounded border p-2 "+(stage===s?"border-emerald-700 bg-emerald-50 font-semibold":"border-slate-200")}>{i+1}. {s==="predict"?"Plan and predict":s==="compare"?"Check":"Reflect"}</li>)}</ol>
 <div className="space-y-3">{[0,1,2].map(i=>field(i,stage!=="predict"))}</div>
 {stage==="predict"&&<button type="button" disabled={!predictionReady(draft)} onClick={()=>setStage("compare")} className="rounded bg-emerald-700 px-4 py-2 text-sm font-semibold text-white disabled:opacity-50">Lock prediction and continue</button>}
 {stage!=="predict"&&<div className="space-y-3 border-t border-slate-200 pt-3"><fieldset disabled={stage==="review"} className="space-y-2"><legend className="text-sm font-semibold">How did you check the result?</legend>{(Object.keys(checkLabels) as CheckKind[]).map(value=><label key={value} className="flex items-center gap-2 text-sm"><input type="radio" name={id} checked={kind===value} onChange={()=>setKind(value)}/>{checkLabels[value]}</label>)}</fieldset>{field(3,stage==="review")}{field(4,stage==="review")}
 {stage==="compare"&&<button type="button" disabled={!reflectionReady(draft,kind)} onClick={()=>setStage("review")} className="rounded bg-emerald-700 px-4 py-2 text-sm font-semibold text-white disabled:opacity-50">Review my reasoning</button>}</div>}
 {stage==="review"&&<div role="status" className="rounded border border-emerald-200 bg-emerald-50 p-3 text-sm"><p className="font-semibold">Reflection recorded locally</p><p>{kind==="unchecked"||kind==="hypothetical"?"This outcome is not independently verified.":"You reported a check; the platform has not independently validated it."} Review the original rule before continuing. No correctness score, mastery or XP is awarded here.</p></div>}
 <button type="button" onClick={reset} className="text-sm underline">Clear and start another case</button><p className="text-xs text-slate-600">Notes are held only during this visit. No automatic grading, code execution, audio capture, or submission takes place.</p>
 </section>
}
