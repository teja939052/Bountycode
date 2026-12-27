import {useState,useId,type ReactNode} from "react";
import {eliminationPrompts,initialOptionNotes,updateOptionNote,readyForChoice,reviewSelection,type Mark,type EliminationMode} from "./eliminationModel";
type Props={mode:EliminationMode;options:string[];children:ReactNode;submitted:boolean;selectedIndex:number|null;correct:boolean|null;saving?:boolean};
export default function EliminationWorkspace({mode,options,children,submitted,selectedIndex,correct,saving=false}:Props){
 const id=useId(),[clue,setClue]=useState(""),[notes,setNotes]=useState(()=>initialOptionNotes(options.length)),[opened,setOpened]=useState(false),[skipped,setSkipped]=useState(false);
 const prompts=eliminationPrompts[mode],frozen=submitted||saving;
 const summary=reviewSelection(notes,selectedIndex,correct);
 const reset=()=>{setClue("");setNotes(initialOptionNotes(options.length));setOpened(false);setSkipped(false)};
 return <section aria-label="Evaluate the answer choices" className="mb-4 space-y-4 rounded-xl border border-emerald-200 bg-white p-4 text-slate-900">
  <header><p className="text-xs font-semibold text-emerald-800">EVIDENCE / ELIMINATE / DECIDE</p><h3 className="text-lg font-semibold">Which choices survive the evidence?</h3><p className="text-sm">Use the question above. Keep or eliminate candidates and write why. Your markings are notes, not automatic grading.</p></header>
  <label className="block text-sm font-medium">{prompts.clue}<textarea rows={3} maxLength={1500} disabled={frozen} value={clue} onChange={e=>setClue(e.target.value)} className="mt-1 block w-full rounded border border-slate-300 p-2"/></label>
  <p className="text-sm font-medium">{prompts.test}</p>
  {!skipped&&<div className="space-y-3">{options.map((option,i)=>{const note=notes[i]??{mark:"undecided",reason:""};return <fieldset key={i} disabled={frozen} className="rounded-lg border border-slate-200 p-3"><legend className="px-1 text-xs font-semibold">Option {String.fromCharCode(65+i)}</legend><p className="mb-2 whitespace-pre-wrap text-sm">{option}</p><div className="flex flex-wrap gap-3">{(["undecided","keep","eliminate"] as Mark[]).map(mark=><label key={mark} className="flex items-center gap-1 text-sm"><input type="radio" name={id+"-"+i} checked={note.mark===mark} onChange={()=>setNotes(old=>updateOptionNote(old,i,{mark}))}/>{mark==="undecided"?"Unsure":mark==="keep"?"Keep":"Eliminate"}</label>)}</div><label className="mt-2 block text-sm">Reason for option {String.fromCharCode(65+i)}<textarea rows={2} maxLength={1000} value={note.reason} onChange={e=>setNotes(old=>updateOptionNote(old,i,{reason:e.target.value}))} className="mt-1 block w-full rounded border border-slate-300 p-2"/></label></fieldset>})}</div>}
  {!opened&&!submitted&&<div className="flex flex-wrap gap-2"><button type="button" disabled={!readyForChoice(clue,notes)} onClick={()=>setOpened(true)} className="rounded bg-emerald-700 px-4 py-2 text-sm font-semibold text-white disabled:opacity-50">Choose my final answer</button><button type="button" onClick={()=>{setSkipped(true);setOpened(true)}} className="rounded border border-slate-300 px-4 py-2 text-sm">Skip notes and answer</button></div>}
  {(opened||submitted)&&<div className="space-y-2"><p className="text-sm font-semibold">Submit your answer using the normal choices below.</p>{children}</div>}
  {submitted&&summary&&<p role="status" className="rounded border border-emerald-200 bg-emerald-50 p-3 text-sm">{summary} This is a comparison with your own notes, not a confirmed diagnosis.</p>}
  {!frozen&&opened&&<button type="button" onClick={reset} className="text-sm underline">Start elimination again</button>}
  <p className="text-xs text-slate-600">Only the existing server submission is scored. Notes stay local to this visit and do not award XP or mastery.</p>
 </section>
}
