import {useEffect,useState} from "react";
import type {PracticeFrame} from "../../services/api/releasedPractice";
import VisualState from "./VisualState";

/** One view for neutral data and only the server-unlocked hint illustrations. */
export default function PracticeVisualSequence({neutral,hints=[],revealedCount=0}:{neutral:PracticeFrame;hints?:(PracticeFrame|null)[];revealedCount?:number}){
 const frames=[{label:"Problem",frame:neutral},...hints.slice(0,Math.max(0,revealedCount)).flatMap((frame,i)=>frame?[{label:"Hint "+(i+1),frame}]:[])];
 const [selected,setSelected]=useState(0);
 useEffect(()=>{setSelected(frames.length-1)},[frames.length]);
 const active=frames[Math.min(selected,frames.length-1)];
 return <section className="foundation-visual min-w-0 space-y-3 p-4" aria-label="Problem illustration">
  <h3 className="text-sm font-semibold">Understand the problem</h3>
  {frames.length>1&&<div role="group" aria-label="Revealed illustrations" className="flex flex-wrap gap-2">
   {frames.map((item,index)=><button type="button" key={item.label} aria-pressed={active===item} onClick={()=>setSelected(index)}
    className={"rounded-md border px-3 py-2 text-sm "+(active===item?"border-emerald-700 bg-emerald-50":"bg-white")}>{item.label}</button>)}
  </div>}
  <p className="whitespace-pre-wrap break-words text-sm">{active.frame.caption}</p>
  <VisualState cells={active.frame.cells} layout={active.frame.layout} label={active.label+" illustration"}/>
 </section>;
}
