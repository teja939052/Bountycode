import {useState} from "react";

export type TeachingCase = {label:string;code:string;illustrative_output:string;reasoning:string};
export function normalizeTeachingOutput(value:string){
 return value.replace(/\r\n/g,"\n").trim().split(/\n/).map(line=>line.trim()).join("\n");
}
/** A bounded authored experiment, not an arbitrary code execution service. */
export default function TeachingCaseLab({cases}:{cases:TeachingCase[]}){
 const [selected,setSelected]=useState(0),[prediction,setPrediction]=useState(""),[revealed,setRevealed]=useState(false);
 const current=cases[selected];
 if(!current)return null;
 const select=(i:number)=>{setSelected(i);setPrediction("");setRevealed(false)};
 const matches=normalizeTeachingOutput(prediction)===normalizeTeachingOutput(current.illustrative_output);
 const attempted=prediction.trim().length>0;
 return <section aria-label="Compare runnable teaching cases" className="my-4 space-y-4 rounded-xl border border-[#aeb8ce] bg-[#fffdf5] p-3 text-[#20263d] sm:p-5">
  <header><p className="font-mono text-xs text-[#2846c7]">EXPLORE / PREDICT / COMPARE</p><h3 className="mt-1 text-lg font-semibold">Change the example</h3><p className="mt-1 text-sm">Choose a case. Inspect the changed code, predict its output and compare with the authored explanation.</p></header>
  <div className="flex flex-wrap gap-2" role="group" aria-label="Example variants">{cases.map((item,i)=><button type="button" key={item.label} aria-pressed={selected===i} onClick={()=>select(i)} className={`min-h-11 rounded-lg border px-3 py-2 text-sm ${selected===i?"border-[#2846c7] bg-[#e5eaf8] font-semibold":"border-[#aeb8ce]"}`}>{item.label}</button>)}</div>
  <pre className="overflow-x-auto rounded-lg bg-[#20263d] p-3 text-xs leading-6 text-[#fffdf5]"><code>{current.code}</code></pre>
  <label className="block text-sm font-medium">Your predicted output<textarea value={prediction} onChange={e=>{setPrediction(e.target.value);setRevealed(false)}} rows={2} placeholder="Write the output here" spellCheck={false} className="mt-2 block w-full rounded-lg border border-[#aeb8ce] bg-white p-3 font-mono text-sm"/></label>
  <button type="button" onClick={()=>setRevealed(true)} className="min-h-11 rounded-lg border border-[#20263d] bg-[#ffc83d] px-4 py-2 text-sm font-semibold">{attempted?"Compare prediction":"Reveal teaching result"}</button>
  {revealed&&<div className="space-y-2 rounded-lg border border-[#aeb8ce] bg-[#e5eaf8] p-3 motion-safe:animate-[appear_180ms_ease-out]" aria-live="polite"><p className="text-sm font-semibold">{attempted?(matches?"Your prediction matches.":"Compare your reasoning with the example."):"Authored example output"}</p><pre className="overflow-x-auto whitespace-pre-wrap rounded bg-[#fffdf5] p-2 font-mono text-sm">{current.illustrative_output}</pre><p className="text-sm leading-relaxed">{current.reasoning}</p></div>}
  <p className="text-xs">These are authored examples, not a live compiler. Prediction and comparison are formative only and do not award mastery or XP.</p>
 </section>;
}
