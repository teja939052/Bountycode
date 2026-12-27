import {useState} from "react";
import CaptainConcept from "./CaptainConcept";

type Props={lessonId:string;stepId:string;intervention?:boolean;content?:string;example?:string;reason?:string;hints?:string[]};
/** Only authored lesson material and server-returned feedback. No model request,
 * grading, progress write or fabricated explanation is permitted here. */
export default function LessonExplanation({intervention=false,content,example,reason,hints=[]}:Props){
 const [selected,setSelected]=useState<"concept"|"example"|"reason">("concept");
 const [revealed,setRevealed]=useState(0);
 const options=[{key:"concept" as const,label:"Revisit the idea",text:content},{key:"example" as const,label:"Worked example",text:example},{key:"reason" as const,label:"Why it works / feedback",text:reason}].filter(o=>o.text?.trim());
 const current=options.find(o=>o.key===selected)??options[0];
 const authoredHints=hints.filter(h=>h.trim());
 if(!current&&!authoredHints.length)return null;
 return <details open={intervention||undefined} className="mt-4 rounded-lg border border-[var(--bc-border)] bg-[var(--bc-workspace)] p-3 text-[var(--bc-ink)]">
  <summary className="cursor-pointer font-semibold">{intervention?"Repair the reasoning":"Revisit the concept"}</summary>
  <div className="mt-3 flex flex-wrap gap-2">{options.map(o=><button key={o.key} type="button" aria-pressed={current?.key===o.key} onClick={()=>setSelected(o.key)} className={`rounded border px-3 py-2 text-sm ${current?.key===o.key?"border-[var(--bc-brand)] bg-[var(--bc-brand-soft)]":""}`}>{o.label}</button>)}</div>
  {current?.text&&<div className="mt-3"><CaptainConcept key={current.key+current.text} title={current.label} content={current.text}/></div>}
  {authoredHints.length>0&&<div className="space-y-2">{authoredHints.slice(0,revealed).map((h,i)=><p key={i} className="border-l-2 border-[var(--bc-brand)] pl-3 text-sm">{h}</p>)}{revealed<authoredHints.length&&<button type="button" onClick={()=>setRevealed(n=>Math.min(n+1,authoredHints.length))} className="rounded border px-3 py-2 text-sm">Reveal next teaching hint</button>}</div>}
  <p className="mt-3 text-xs">Authored guidance only. This does not record assessment or mastery credit.</p>
 </details>;
}
