import {sourceChoice} from "../../utils/revisionSourceVisuals.mjs";
type Option={id:string;text:string};
export default function SourceChoiceCompare({options,answerKey,answerText,selected}:{options:Option[];answerKey:string;answerText:string;selected:string}){
 const match=sourceChoice(options,answerKey,answerText);
 if(!match)return null;
 return <section aria-label="Source option comparison" className="space-y-3 rounded-xl border border-slate-200 p-3">
  <h5 className="font-semibold text-sm">Compare your choice with the source</h5>
  <div className="grid gap-2 sm:grid-cols-2">
   {options.map(option=><div key={option.id} className={"source-reading-frame rounded-lg border p-3 space-y-2 "+(match.id===option.id?"border-emerald-600 bg-emerald-50":"border-slate-200 bg-white")}>
    <div className="flex flex-wrap gap-2 items-center text-xs font-semibold"><span>Option {option.id}</span>
     {match.id===option.id&&<span className="rounded-full border border-emerald-700 px-2 py-0.5 text-emerald-800">Source answer</span>}
     {selected===option.id&&<span className="rounded-full border border-indigo-600 px-2 py-0.5 text-indigo-800">Your choice</span>}
    </div>
    <p className="whitespace-pre-wrap break-words text-sm">{option.text}</p>
   </div>)}
  </div>
  <p className="text-xs text-slate-600">{match.basis==="source_key"?"Matches the authored answer key.":"Matches the exact authored answer text."} Reference comparison only; no independent grade.</p>
 </section>;
}
