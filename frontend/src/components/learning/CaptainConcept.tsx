import GuideCreature from './GuideCreature';
import {useCresnelVoice,CresnelVoiceSelect} from "./useCresnelVoice";
import {useEffect,useMemo,useState} from "react";
import {Volume2,Play,Pause,RotateCcw,ChevronLeft,ChevronRight} from "lucide-react";
import {AuthoredText} from "./NotebookText";

/** Narrates authored teaching text, not AI-generated grading material. */


export default function CaptainConcept({title,content}:{title:string;content:string}){
 const beats=useMemo(()=>content.split(/\n\s*\n/).map(s=>s.trim()).filter(Boolean),[content]);
 const [index,setIndex]=useState(0),[playing,setPlaying]=useState(false),[voice,setVoice]=useState(false),[speaking,setSpeaking]=useState(false),[error,setError]=useState(""),[speed,setSpeed]=useState(1.5);
 const [showGuide,setShowGuide]=useState(false);
 const [marked,setMarked]=useState<number[]>([]);
 const profile=useCresnelVoice(),localVoice=profile.localVoice;
 const beat=beats[Math.min(index,Math.max(0,beats.length-1))]??"";
 const last=index>=beats.length-1;
 useEffect(()=>{setIndex(0);setPlaying(false);setError("");setShowGuide(false);setMarked([]);},[title,content]);
 useEffect(()=>{
  if(!playing||!beat)return;
  let active=true, timer:ReturnType<typeof setTimeout>|undefined;
  const advance=()=>{if(!active)return;active=false;setSpeaking(false);if(last)setPlaying(false);else setIndex(i=>i+1)};
  const readingTime=Math.max(2500,beat.trim().split(/\s+/).length*420/speed);
  if(voice&&localVoice){
   const fallback=()=>{if(active){setSpeaking(false);setError("Local voice could not play. Continuing with captions.");if(timer)clearTimeout(timer);timer=setTimeout(advance,readingTime)}};
   const ok=profile.speak(beat,speed,{onStart:()=>{if(active)setSpeaking(true)},onEnd:advance,onError:fallback,onInterrupted:()=>{if(active){setPlaying(false);setSpeaking(false)}}});
   if(ok)timer=setTimeout(()=>{if(active){setPlaying(false);setError("Narration paused because local speech did not finish. Resume with captions.");}},Math.max(15000,readingTime*3));
   else fallback();
  }else timer=setTimeout(advance,readingTime);
  return()=>{active=false;if(timer)clearTimeout(timer);profile.stop();setSpeaking(false)};
 },[playing,beat,last,voice,localVoice,speed]);
 function jump(i:number){setPlaying(false);setIndex(Math.min(Math.max(0,i),Math.max(0,beats.length-1)));}
 if(!beats.length)return null;
 return <section className="mb-4 rounded-lg border border-[var(--bc-border)] bg-[var(--bc-workspace)] p-3 text-[var(--bc-ink)] sm:p-4">
  <header className="flex items-center gap-3"><div className="min-w-0 flex-1"><h3 className="font-semibold">Concept explanation</h3><p className="text-xs text-[var(--bc-ink-secondary)]">Step {index+1} / {beats.length}</p></div><button type="button" aria-label={playing?"Pause explanation":"Play explanation"} className="flex items-center gap-1 rounded border border-[var(--bc-border)] bg-[var(--bc-brand-soft)] px-3 py-2 text-sm font-semibold" onClick={()=>{if(!playing&&last)setIndex(0);setPlaying(p=>!p)}}>{playing?<Pause size={15}/>:<Play size={15}/>} {playing?"Pause":"Play"}</button></header>
  <div className="mt-3 flex gap-1" role="progressbar" aria-label="Narration section" aria-valuemin={1} aria-valuemax={beats.length} aria-valuenow={index+1}>{beats.map((_,i)=><button key={i} type="button" aria-label={"Go to explanation "+(i+1)} aria-current={i===index?"step":undefined} onClick={()=>jump(i)} className={`min-h-[28px] flex-1 rounded-md text-xs ${i===index?"bg-[var(--bc-brand-soft)] text-[var(--bc-ink)] ring-1 ring-[var(--bc-brand)]":i<index?"bg-[var(--bc-brand-soft)] text-[var(--bc-ink)]":"bg-[var(--bc-surface-muted)] text-[var(--bc-ink-secondary)]"}`}>{i+1}</button>)}</div>
  <div className={`mt-4 rounded-lg border-l-4 border-[var(--bc-brand)] px-4 py-4 ${marked.includes(index)?"bg-[var(--bc-brand-soft)]":"bg-[var(--bc-surface-muted)]"}`}><p className="whitespace-pre-wrap text-base font-medium leading-7 text-[var(--bc-ink)]" aria-live={playing?"off":"polite"}><AuthoredText text={beat}/></p><button type="button" aria-pressed={marked.includes(index)} onClick={()=>setMarked(old=>old.includes(index)?old.filter(i=>i!==index):[...old,index])} className="mt-3 min-h-11 rounded border border-[var(--bc-border)] bg-[var(--bc-workspace)] px-3 text-xs font-medium">{marked.includes(index)?"Unmark section":"Mark section"}</button></div>{marked.length>0&&<p className="mt-2 text-xs text-[var(--bc-ink-secondary)]">Marks last for this explanation only and do not affect mastery.</p>}
  <div className="mt-4 flex flex-wrap items-center gap-2"><button type="button" aria-label="Previous explanation section" disabled={index===0} onClick={()=>jump(index-1)} className="rounded border p-2 disabled:opacity-40"><ChevronLeft size={16}/></button><button type="button" aria-label="Next explanation section" disabled={last} onClick={()=>jump(index+1)} className="rounded border p-2 disabled:opacity-40"><ChevronRight size={16}/></button><button type="button" aria-label="Restart explanation" onClick={()=>jump(0)} className="rounded border p-2"><RotateCcw size={16}/></button><label className="flex items-center gap-1 text-xs">Speed<select aria-label="Explanation speed" className="rounded border bg-[var(--bc-workspace)] p-2" value={speed} onChange={e=>setSpeed(Number(e.target.value))}>{[0.75,1,1.5,2].map(n=><option key={n} value={n}>{n}×</option>)}</select></label>{localVoice&&<label className="ml-auto flex items-center gap-2 text-xs"><Volume2 size={15}/><input type="checkbox" checked={voice} onChange={e=>setVoice(e.target.checked)}/>Local voice</label>}</div>
  <div className="mt-2"><CresnelVoiceSelect profile={profile}/></div>
  {beats.length>1&&<details className="mt-3 text-sm"><summary className="cursor-pointer">Read full explanation</summary><p className="mt-2 whitespace-pre-wrap leading-7"><AuthoredText text={content}/></p></details>}
  <button type="button" aria-expanded={showGuide} className="mt-3 text-sm font-medium text-[var(--bc-ink)] underline" onClick={()=>setShowGuide(v=>!v)}>{showGuide?"Hide Cresnel":"Show optional guide"}</button>
  {showGuide&&<div className="mt-2 flex items-center gap-3"><div className="w-16 shrink-0"><GuideCreature state={speaking?"speaking":playing?"thinking":"idle"}/></div><p className="text-sm text-[var(--bc-ink-secondary)]">Cresnel · Replay the explanation or read the full text at your own pace.</p></div>}
  {error&&<p role="status" className="mt-2 text-xs">{error}</p>}
 </section>
}
