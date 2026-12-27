import {useId} from "react";
import {clampCursor} from "../../utils/learningTimeline.mjs";
type Props={index:number;length:number;playing:boolean;onMove:(n:number)=>void;onToggle:()=>void;onReset:()=>void;speed:number;onSpeed:(n:number)=>void};
export default function TraceControls({index,length,playing,onMove,onToggle,onReset,speed,onSpeed}:Props){
 const id=useId(),cursor=clampCursor(index,length);
 if(length<=0)return null;
 const end=cursor===length-1;
 return <nav className="space-y-2" aria-label="Trace playback">
  <div className="flex items-center justify-between gap-2 text-xs"><label htmlFor={id}>Frame {cursor+1} of {length}</label><span>{Math.round(100*(cursor+1)/length)}%</span></div>
  <input id={id} aria-label="Seek trace frame" type="range" min={0} max={length-1} step={1} value={cursor} disabled={length===1} onChange={e=>onMove(Number(e.target.value))} className="w-full accent-current"/>
  <div className="flex flex-wrap items-center gap-2">
   <button type="button" className="rounded border px-3 py-2 text-xs" onClick={onReset}>Reset</button>
   <button type="button" className="rounded border px-3 py-2 text-xs disabled:opacity-40" disabled={cursor===0} onClick={()=>onMove(cursor-1)}>Back</button>
   <button type="button" className="rounded border px-3 py-2 text-xs" disabled={length===1} onClick={onToggle}>{playing?"Pause":end?"Replay":"Play"}</button>
   <button type="button" className="rounded border px-3 py-2 text-xs disabled:opacity-40" disabled={end} onClick={()=>onMove(cursor+1)}>Next</button>
   <label className="ml-auto flex items-center gap-1 text-xs">Speed <select className="rounded border bg-transparent p-1" value={speed} onChange={e=>onSpeed(Number(e.target.value))}>{[0.5,1,1.5,2].map(n=><option key={n} value={n}>{n}×</option>)}</select></label>
  </div>
 </nav>;
}
