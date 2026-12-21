import {useEffect,useState} from "react";
import type {PracticeFrame} from "../../services/api/releasedPractice";
import VisualState from "./VisualState";

type Props={neutral:PracticeFrame;hints?:(PracticeFrame|null)[];revealedCount?:number;neutralSequence?:PracticeFrame[];hintSequences?:(PracticeFrame[]|null)[]};
/** One view for neutral data and only the server-unlocked hint illustrations. */
export default function PracticeVisualSequence(props:Props){
 // A changed question resets selection, without resetting on hint unlock.
 return <Illustrations key={JSON.stringify([props.neutral,props.neutralSequence])} {...props}/>;
}
function Illustrations({neutral,hints=[],revealedCount=0,neutralSequence,hintSequences}:Props){
 const frames=[{label:"Problem",frames:neutralSequence?.length?neutralSequence:[neutral]},...hints.slice(0,Math.max(0,revealedCount)).flatMap((frame,i)=>frame?[{label:"Hint "+(i+1),frames:hintSequences?.[i]?.length?hintSequences[i]!:[frame]}]:[])];
 const [selection,setSelection]=useState({length:frames.length,index:frames.length-1,step:0});
 // When a new server-authorized hint arrives select it; never retain a stale
 // cursor after a server refresh removes a hint or changes question.
 const current=selection.length===frames.length?selection:{length:frames.length,index:frames.length-1,step:0};
 useEffect(()=>{setSelection(s=>s.length===frames.length?s:{length:frames.length,index:frames.length-1,step:0})},[frames.length]);
 const active=frames[Math.min(current.index,frames.length-1)],index=Math.min(current.step,active.frames.length-1),item=active.frames[index];
 const choose=(index:number,step=0)=>setSelection({length:frames.length,index,step});
 return <section className="foundation-visual min-w-0 space-y-3 p-4" aria-label="Problem illustration">
  <h3 className="text-sm font-semibold">Understand the problem</h3>
  {frames.length>1&&<div role="group" aria-label="Revealed illustrations" className="flex flex-wrap gap-2">
   {frames.map((group,i)=><button type="button" key={group.label} aria-pressed={active===group} onClick={()=>choose(i)}
    className={"rounded-md border px-3 py-2 text-sm "+(active===group?"border-emerald-700 bg-emerald-50":"bg-white")}>{group.label}</button>)}
  </div>}
  <p className="whitespace-pre-wrap break-words text-sm">{item.caption}</p>
  <VisualState cells={item.cells} layout={item.layout} visual={item.visual} label={active.label+" illustration"}/>
  {active.frames.length>1&&<nav aria-label="Illustration pages" className="flex flex-wrap items-center gap-3 text-sm">
   <button type="button" className="rounded border px-3 py-2" disabled={index===0} onClick={()=>choose(current.index,index-1)}>Previous view</button>
   <span aria-live="polite">{index+1} of {active.frames.length}</span>
   <button type="button" className="rounded border px-3 py-2" disabled={index===active.frames.length-1} onClick={()=>choose(current.index,index+1)}>Next view</button>
  </nav>}
 </section>
}
