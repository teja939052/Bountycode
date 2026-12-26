import {useState} from "react";
import type {Comparison} from "./contracts";
import VisualState from "../VisualState";

export default function ApproachComparison({comparison}:{comparison:Comparison}){
 const {methods,unit,assumption}=comparison;
 const [index,setIndex]=useState(0);
 if(methods.length<2||methods.some(m=>!m.frames.length))return null;
 const last=Math.max(...methods.map(m=>m.frames.length))-1;
 return <section aria-label="Compare solution strategies" className="space-y-3 border-t pt-4">
  <h4 className="font-semibold">What does the shortcut save?</h4>
  <p className="text-sm">{assumption}</p>
  <label className="block text-sm">Inspect step {index+1} of {last+1}
   <input className="block w-full accent-current" type="range" min={0} max={last} value={index}
    onChange={e=>setIndex(Number(e.target.value))}/>
  </label>
  {methods.map(method=>{
   const count=Math.min(index+1,method.frames.length);
   const frame=method.frames[count-1];
   return <div key={method.name} className="space-y-1">
    <div className="flex flex-wrap justify-between gap-2 text-sm"><strong>{method.name}</strong><span>{method.cost}</span></div>
    <VisualState cells={frame.cells} layout={frame.layout} label={method.name}/>
    <p className="text-sm">{count} {unit}{count===method.frames.length?" · Finished":""}. {frame.narration}</p>
   </div>;
  })}
 </section>;
}
