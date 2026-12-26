import {useEffect,useMemo,useState} from "react";
import {sourceSegments} from "../../utils/revisionSourceVisuals.mjs";
import SourceInlineVisual from "./SourceInlineVisual";
import "./foundation-labs/foundationVisual.css";
export {sourceSegments};
/** Reading navigation over existing prose. No inferred solution states or correctness. */
export default function SourceExplanationReader({text}:{text:string}){
 return <Reader key={text} text={text}/>;
}
function Reader({text}:{text:string}){
 const segments=useMemo(()=>sourceSegments(text),[text]);
 const [index,setIndex]=useState(0),[full,setFull]=useState(false),[playing,setPlaying]=useState(false),[speed,setSpeed]=useState(1.5);
 const last=index===segments.length-1;
 useEffect(()=>{
  if(!playing||full)return;
  if(last){setPlaying(false);return;}
  // Reading duration follows actual source length, rather than flashing prose.
  const delay=Math.max(2000,segments[index].trim().split(/\s+/).length*330)/speed;
  const timer=setTimeout(()=>setIndex(i=>Math.min(segments.length-1,i+1)),delay);
  return()=>clearTimeout(timer);
 },[playing,index,last,full,speed,segments]);
 if(!segments.length)return null;
 const move=(i:number)=>{setPlaying(false);setIndex(Math.max(0,Math.min(segments.length-1,i)))};
 return <section className="foundation-visual space-y-3 p-3 sm:p-4" aria-label="Source explanation">
  <div className="flex flex-wrap items-center justify-between gap-2"><h5 className="font-semibold text-sm">Explore the source explanation</h5>{segments.length>1&&<button type="button" aria-pressed={full} onClick={()=>{setPlaying(false);setFull(v=>!v)}} className="text-sm underline">{full?"Read in segments":"Read all"}</button>}</div>
  {full?<><p className="whitespace-pre-wrap break-words text-sm">{text}</p><SourceInlineVisual text={text}/></>:<>
   <div key={index} className="source-reading-frame rounded-lg border border-slate-200 bg-white p-3 space-y-3">
    <p aria-live={playing?"off":"polite"} className="whitespace-pre-wrap break-words text-sm">{segments[index]}</p>
    <SourceInlineVisual text={segments[index]}/>
   </div>
   {segments.length>1&&<nav aria-label="Explanation playback" className="space-y-2">
    <label className="block text-xs">Reading segment {index+1} / {segments.length}<input aria-label="Reading segment" type="range" min={0} max={segments.length-1} value={index} onChange={e=>move(Number(e.target.value))} className="w-full accent-emerald-700"/></label>
    <div className="flex flex-wrap items-center gap-2">
     <button type="button" disabled={index===0} onClick={()=>move(index-1)} className="rounded border px-3 py-2 text-xs disabled:opacity-40">Previous</button>
     <button type="button" onClick={()=>{if(playing)setPlaying(false);else{if(last)setIndex(0);setPlaying(true)}}} className="rounded border px-3 py-2 text-xs">{playing?"Pause":last?"Replay":"Play"}</button>
     <button type="button" disabled={last} onClick={()=>move(index+1)} className="rounded border px-3 py-2 text-xs disabled:opacity-40">Next</button>
     <label className="ml-auto flex items-center gap-1 text-xs">Speed <select className="rounded border bg-white p-1" value={speed} onChange={e=>setSpeed(Number(e.target.value))}>{[0.5,1,1.5,2].map(n=><option key={n} value={n}>{n}×</option>)}</select></label>
    </div>
   </nav>}
  </>}
  <p className="text-xs text-slate-600">Original source text and literal illustrations; not a recorded execution trace.</p>
 </section>;
}
