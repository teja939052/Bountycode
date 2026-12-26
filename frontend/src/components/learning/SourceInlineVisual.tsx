import {useMemo} from "react";
import {sourceVisuals} from "../../utils/revisionSourceVisuals.mjs";
import VisualState from "./VisualState";

const labels={list:"Values from the source",equality:"Calculation as written",arrow:"Source relationship",clauses:"Source statements"};
export default function SourceInlineVisual({text}:{text:string}){
 const models=useMemo(()=>sourceVisuals(text),[text]);
 if(!models.length)return null;
 return <section className="space-y-3" aria-label="Structured source illustrations">
  {models.map(model=><div className="rounded-xl border border-slate-200 p-3 space-y-2" key={model.kind+":"+model.fragment}>
   <h4 className="font-semibold text-sm">{labels[model.kind]}</h4>
   {model.kind==="equality"?<div className="flex flex-wrap items-center gap-2" aria-label={model.fragment}>
    {model.cells.map((c,i)=><div className="flex items-center gap-2" key={i}>{i>0&&<span aria-hidden="true" className="text-slate-500">=</span>}<span className="rounded-lg border border-indigo-200 bg-indigo-50 px-3 py-2 font-mono text-sm break-all">{c.value}</span></div>)}
   </div>:<VisualState cells={model.cells} layout={model.kind==="arrow"?"flow":model.kind==="clauses"?"relation":"array"} label={labels[model.kind]}/>}
   <p className="text-xs text-slate-600 whitespace-pre-wrap break-words">{model.fragment}</p>
  </div>)}
 </section>;
}
