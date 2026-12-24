import {useMemo,useState} from "react";
/** Reading navigation over existing prose. No inferred solution states or correctness. */
export function sourceSegments(text:string):string[]{
 if(!text.trim())return [];
 // Intl.Segmenter preserves punctuation, spacing and decimal values. Keep
 // the original full text available and cap navigation without dropping bytes.
 const segments=typeof Intl.Segmenter==="function"
  ?Array.from(new Intl.Segmenter("en",{granularity:"sentence"}).segment(text),s=>s.segment)
  :text.split(/(?<=\n)/);
 const nonempty:string[]=[];
 for(const part of segments){
  if(!part.trim()&&nonempty.length)nonempty[nonempty.length-1]+=part;
  else nonempty.push(part);
 }
 return nonempty.length>80?[...nonempty.slice(0,79),nonempty.slice(79).join("")]:nonempty;
}
export default function SourceExplanationReader({text}:{text:string}){
 return <Reader key={text} text={text}/>;
}
function Reader({text}:{text:string}){
 const segments=useMemo(()=>sourceSegments(text),[text]);
 const [index,setIndex]=useState(0),[full,setFull]=useState(false);
 if(!segments.length)return null;
 if(segments.length===1)return <p className="whitespace-pre-wrap break-words text-sm">{text}</p>;
 return <section className="space-y-3 rounded-lg border p-3" aria-label="Source explanation">
  <div className="flex flex-wrap items-center justify-between gap-2"><h5 className="font-semibold text-sm">Read the source explanation</h5><button type="button" aria-pressed={full} onClick={()=>setFull(v=>!v)} className="text-sm underline">{full?"Read in segments":"Read all"}</button></div>
  {full?<p className="whitespace-pre-wrap break-words text-sm">{text}</p>:<>
   <p aria-live="polite" className="whitespace-pre-wrap break-words text-sm">{segments[index]}</p>
   <div className="flex items-center gap-3"><button type="button" disabled={index===0} onClick={()=>setIndex(i=>i-1)} className="rounded border px-3 py-2 text-xs disabled:opacity-40">Previous</button><label className="min-w-0 flex-1 text-xs">Reading segment {index+1} / {segments.length}<input type="range" min={0} max={segments.length-1} value={index} onChange={e=>setIndex(Number(e.target.value))} className="w-full accent-emerald-700"/></label><button type="button" disabled={index===segments.length-1} onClick={()=>setIndex(i=>i+1)} className="rounded border px-3 py-2 text-xs disabled:opacity-40">Next</button></div>
   <p className="text-xs text-slate-500">Source text in its original order, not a recorded execution trace.</p>
  </>}
 </section>;
}
