import { useLayoutEffect, useRef, useState } from "react";
import { gsap } from "gsap";
import { ArrowRight, RotateCcw, ChevronRight } from "lucide-react";
import "./MemoryTheatre.css";

export const memory = [4, 9, 15, 23, 38, 57, 72, 91] as const;
export type Trace = { lo:number; hi:number; comparisons:number; found:boolean; finished:boolean };
export const startTrace = ():Trace => ({lo:0,hi:memory.length-1,comparisons:0,found:false,finished:false});
export function advanceTrace(state:Trace,target:number):Trace {
 if(state.finished)return state;
 const mid=Math.floor((state.lo+state.hi)/2), value=memory[mid];
 if(value===target)return {...state,comparisons:state.comparisons+1,found:true,finished:true};
 const lo=value<target?mid+1:state.lo,hi=value>target?mid-1:state.hi;
 return {lo,hi,comparisons:state.comparisons+1,found:false,finished:lo>hi};
}
export function MemoryTheatre({compact=false}:{compact?:boolean}){
 const root=useRef<HTMLDivElement>(null);
 const [target,setTarget]=useState(57);
 const [state,setState]=useState(startTrace);
 const [feedback,setFeedback]=useState("");
 const mid=state.finished&&!state.found?-1:Math.floor((state.lo+state.hi)/2);
 const value=mid>=0?memory[mid]:undefined;
 const correct=value===target?"found":value!==undefined&&value<target?"right":"left";
 const reset=(n=target)=>{setTarget(n);setState(startTrace());setFeedback("")};
 function choose(direction:string){
  if(state.finished)return;
  if(direction!==correct){setFeedback("Not quite. Compare "+value+" with "+target+". The values are sorted, so which side could still contain the target?");return;}
  setFeedback("");
  setState(previous=>advanceTrace(previous,target));
 }
 useLayoutEffect(()=>{
  if(!root.current||!window.matchMedia||window.matchMedia("(prefers-reduced-motion: reduce)").matches)return;
  const ctx=gsap.context(()=>{
   gsap.fromTo("[data-memory-active]",{scale:.91},{scale:1,duration:.4,ease:"back.out(1.7)",clearProps:"transform"});
   gsap.fromTo("[data-memory-explanation]",{y:5,opacity:.5},{y:0,opacity:1,duration:.28,clearProps:"transform,opacity"});
  },root);
  return()=>ctx.revert();
 },[state,target]);
 return <div ref={root} className={"mt-theatre"+(compact?" mt-compact":"")}>
  <div className="mt-toolbar"><span><i/> LIVE CONCEPT <b>01</b></span><button type="button" onClick={()=>reset()} aria-label="Reset binary search"><RotateCcw size={15}/> Reset</button></div>
  <div className="mt-content">
   <div className="mt-heading"><div><p>ALGORITHMS / BINARY SEARCH</p><h2>Find <em>{target}</em> in memory.</h2></div><label>Target<select value={target} onChange={e=>reset(Number(e.target.value))}>{[...memory,50].map(n=><option key={n} value={n}>{n}</option>)}</select></label></div>
   <div className="mt-memory-label"><span>Sorted array / index</span><span>{state.comparisons} comparisons</span></div>
   <div className="mt-cells" aria-label="Sorted array">{memory.map((n,i)=>{
    const active=mid===i,discarded=i<state.lo||i>state.hi||(state.found&&!active);
    return <div key={n} className={"mt-cell"+(active?" mt-active":"")+(discarded?" mt-discarded":"")+(state.found&&active?" mt-found":"")} data-memory-active={active?"":undefined}><small>{i}</small><strong>{n}</strong>{active&&<span className="mt-pointer">{state.found?"FOUND":"MID"}</span>}</div>;
   })}</div>
   <div className="mt-explanation" data-memory-explanation role="status">
    {state.found?<><strong>Found it at index {mid}.</strong><span>You found {target} in {state.comparisons} comparisons, without checking every cell.</span></>:state.finished?<><strong>Target not present.</strong><span>The search range is empty. No remaining cell can contain {target}.</span></>:<><strong>{value} {value===target?"=":(value ?? 0)<target?"<":">"} {target}</strong><span>{value===target?"The middle value is the target.": "Which part of the array should we keep?"}</span></>}
   </div>
   {!state.finished?<div className="mt-choices"><button type="button" onClick={()=>choose("left")}>Left half</button><button type="button" onClick={()=>choose("right")}>Right half <ChevronRight size={15}/></button><button type="button" onClick={()=>choose("found")}>Found it</button></div>:<button type="button" className="mt-again" onClick={()=>reset(target===57?23:57)}>Try another target <ArrowRight size={16}/></button>}
   {feedback&&<p className="mt-feedback" role="alert">{feedback}</p>}
  </div>
  <div className="mt-footer"><span>YOUR ACTION CHANGES THE ALGORITHM</span><span>Not a video.</span></div>
 </div>
}
