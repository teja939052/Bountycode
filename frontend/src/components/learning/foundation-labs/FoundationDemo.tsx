import {useEffect,useMemo,useRef,useState} from "react";
import {useReducedMotion} from "framer-motion";
import {Play,Pause,RotateCcw,ArrowLeft,ArrowRight,Volume2} from "lucide-react";
import {type Demo,type Language,LANGUAGES,LANGUAGE_LABELS,initialValues,updateControl,selectLanguage} from "./contracts";

export default function FoundationDemo({demo,preferredLanguage}:{demo:Demo;preferredLanguage:string}){
 const [values,setValues]=useState(()=>initialValues(demo));
 const [language,setLanguage]=useState<Language>(()=>selectLanguage(preferredLanguage));
 const [position,setPosition]=useState(0);
 const [playing,setPlaying]=useState(false);
 const [voice,setVoice]=useState(false);
 const [showCode,setShowCode]=useState(false);
 const [prediction,setPrediction]=useState("");
 const [feedback,setFeedback]=useState("");
 const speech=useRef<SpeechSynthesisUtterance|null>(null);
 const reduced=useReducedMotion();
 const frames=useMemo(()=>demo.trace(values),[demo,values]);
 const index=Math.min(position,frames.length-1);
 const frame=frames[index],last=index===frames.length-1;
 const supported=typeof window!=="undefined"&&"speechSynthesis" in window&&"SpeechSynthesisUtterance" in window;
 useEffect(()=>{
  if(!playing||!frame)return;
  let cancelled=false;
  let timer:ReturnType<typeof setTimeout>;
  const advance=()=>{if(cancelled)return;cancelled=true;if(last)setPlaying(false);else setPosition(i=>i+1)};
  if(voice&&supported){
   const u=new SpeechSynthesisUtterance(frame.narration);u.lang="en-IN";u.rate=.95;speech.current=u;
   u.onend=advance;u.onerror=advance;window.speechSynthesis.cancel();window.speechSynthesis.speak(u);
   timer=setTimeout(advance,Math.max(5000,frame.narration.split(/\s+/).length*600));
  }else timer=setTimeout(advance,Math.max(1400,frame.narration.split(/\s+/).length*250));
  return()=>{cancelled=true;clearTimeout(timer);if(speech.current&&supported){window.speechSynthesis.cancel();speech.current=null}};
 },[playing,index,frame,last,voice,supported]);
 const reset=()=>{setPlaying(false);setPosition(0);setPrediction("");setFeedback("")};
 const edit=(key:string,value:number)=>{reset();setValues(old=>updateControl(demo,old,key,value))};
 if(!frame)return null;
 return <section className="my-4 space-y-4 rounded-2xl border border-emerald-500/20 p-4" aria-label={demo.title}>
  <div><p className="text-xs font-semibold text-emerald-600">FORMATIVE VISUAL PREVIEW</p><h3 className="mt-1 text-lg font-semibold">{demo.title}</h3><p className="mt-1 text-sm leading-relaxed">{demo.purpose}</p></div>
  <div className="flex items-center justify-between gap-2"><span className="text-xs">Frame {index+1} of {frames.length}</span><span className="text-xs">{frame.title}</span></div>
  <div className="flex flex-wrap gap-2" aria-label="Simulation state">{frame.cells.map((c,i)=><div key={i} className={`min-w-16 flex-1 rounded-xl border p-3 text-center ${c.active?"border-emerald-500 bg-emerald-500/10":"border-slate-500/20"} ${reduced?"":"transition-colors duration-300"}`}><div className="font-mono text-xs opacity-70">{c.label}</div><strong className="mt-1 block text-lg">{c.value}</strong></div>)}</div>
  <p className="rounded-lg bg-emerald-500/5 p-3 text-sm leading-relaxed" aria-live="polite"><strong>Captain Byte: </strong>{frame.narration}</p>
  <div className="flex flex-wrap items-center gap-2"><button type="button" aria-label={playing?"Pause":"Play"} className="rounded-lg border p-2" onClick={()=>{if(playing)setPlaying(false);else{if(last)setPosition(0);setPlaying(true)}}}>{playing?<Pause size={18}/>:<Play size={18}/>}</button><button type="button" aria-label="Previous frame" className="rounded-lg border p-2 disabled:opacity-40" disabled={index===0} onClick={()=>{setPlaying(false);setPosition(Math.max(0,index-1))}}><ArrowLeft size={18}/></button><button type="button" aria-label="Next frame" className="rounded-lg border p-2 disabled:opacity-40" disabled={last} onClick={()=>{setPlaying(false);setPosition(index+1)}}><ArrowRight size={18}/></button><button type="button" className="rounded-lg border p-2" aria-label="Reset trace" onClick={reset}><RotateCcw size={18}/></button>{supported&&<label className="ml-auto flex items-center gap-2 text-xs"><Volume2 size={15}/><input type="checkbox" checked={voice} onChange={e=>setVoice(e.target.checked)}/>Narrate playback</label>}</div>
  <div className="space-y-3 border-t pt-4"><h4 className="text-sm font-semibold">Try changing the inputs</h4>{demo.controls.map(c=><label key={c.key} className="block text-sm"><span className="flex justify-between"><span>{c.label}</span><strong>{values[c.key]}</strong></span><input className="w-full accent-emerald-600" type="range" min={c.min} max={c.max} step={c.step??1} value={values[c.key]} onChange={e=>edit(c.key,Number(e.target.value))}/></label>)}</div>
  <div className="space-y-2 border-t pt-4"><label className="block text-sm font-semibold" htmlFor={demo.id+"-prediction"}>Predict the final output</label><div className="flex flex-wrap gap-2"><input id={demo.id+"-prediction"} className="min-w-0 flex-1 rounded-lg border bg-transparent p-2 text-sm" value={prediction} onChange={e=>{setPrediction(e.target.value);setFeedback("")}}/><button type="button" disabled={!prediction.trim()} className="rounded-lg border px-3 py-2 text-sm disabled:opacity-40" onClick={()=>{const expected=frames[frames.length-1].output;setFeedback(prediction.trim()===expected?"Matches the illustrative trace.":"Compare your prediction with the final trace.");setPlaying(false);setPosition(frames.length-1)}}>Compare</button></div>{feedback&&<p role="status" className="text-sm">{feedback}</p>}</div>
  <button type="button" className="text-sm font-semibold underline" onClick={()=>setShowCode(v=>!v)} aria-expanded={showCode}>{showCode?"Hide":"Show"} implementation and shortcut</button>
  {showCode&&<div className="space-y-3"><div className="flex flex-wrap gap-2">{LANGUAGES.map(l=><button type="button" key={l} aria-pressed={l===language} onClick={()=>setLanguage(l)} className={`rounded-lg border px-3 py-2 text-xs ${l===language?"border-emerald-500 font-semibold":""}`}>{LANGUAGE_LABELS[l]}</button>)}</div><pre className="overflow-x-auto rounded-lg bg-slate-500/10 p-3 text-xs"><code>{demo.code(values,language)}</code></pre><p className="text-xs opacity-70">Teaching snippet: add the normal imports, entry point or class wrapper for a complete program.</p><p className="text-sm"><strong>Pattern: </strong>{demo.shortcut}</p><p className="text-sm"><strong>Watch out: </strong>{demo.trap}</p></div>}
  <p className="text-xs opacity-70">Local demonstration only; no assessment, mastery, reward or retention evidence is recorded.</p>
 </section>
}
