import {useEffect,useMemo,useRef,useState} from "react";
import GuideCreature from "../GuideCreature";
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
 const [mode,setMode]=useState<"teach"|"experiment">("teach");
 const frames=useMemo(()=>demo.trace(values),[demo,values]);
 const index=Math.min(position,frames.length-1);
 const frame=frames[index],last=index===frames.length-1;
 const supported=typeof window!=="undefined"&&"speechSynthesis" in window&&"SpeechSynthesisUtterance" in window;
 useEffect(()=>{
  if(!playing||!frame)return;
  let cancelled=false;
  let timer:ReturnType<typeof setTimeout>;
  const advance=()=>{if(cancelled)return;cancelled=true;if(last)setPlaying(false);else setPosition(i=>i+1)};
  const localVoice=supported?window.speechSynthesis.getVoices().find(v=>v.localService&&v.lang.toLowerCase().startsWith("en")):undefined;
  if(voice&&supported&&localVoice){
   const u=new SpeechSynthesisUtterance(frame.narration);u.voice=localVoice;u.lang=localVoice.lang;u.rate=.95;speech.current=u;
   u.onend=advance;u.onerror=advance;window.speechSynthesis.cancel();window.speechSynthesis.speak(u);
   timer=setTimeout(advance,Math.max(5000,frame.narration.split(/\s+/).length*600));
  }else timer=setTimeout(advance,Math.max(1400,frame.narration.split(/\s+/).length*420));
  return()=>{cancelled=true;clearTimeout(timer);if(speech.current&&supported){window.speechSynthesis.cancel();speech.current=null}};
 },[playing,index,frame,last,voice,supported]);
 const reset=()=>{setPlaying(false);setPosition(0);setPrediction("");setFeedback("")};
 const edit=(key:string,value:number)=>{reset();setValues(old=>updateControl(demo,old,key,value))};
 if(!frame)return null;
 return <section className="my-4 overflow-hidden rounded-lg border border-[#aeb8ce] bg-[#fffdf5] p-3 text-[#20263d] sm:p-4 space-y-4" aria-label={demo.title}>
  <div><p className="text-xs font-mono font-semibold text-[#2846c7]">LEARNING LAB / CONNECT</p><h3 className="mt-1 text-lg font-semibold">{demo.title}</h3><p className="mt-1 text-sm leading-relaxed">{demo.purpose}</p></div>
  <div className="flex flex-wrap items-center gap-2 border-b border-[#ccd3e1] pb-3"><button type="button" aria-pressed={mode==="teach"} className="rounded border px-3 py-2 text-sm" onClick={()=>{reset();setValues(initialValues(demo));setMode("teach")}}>Learn the idea</button><button type="button" aria-pressed={mode==="experiment"} disabled={mode==="teach"&&!last} className="rounded border px-3 py-2 text-sm disabled:opacity-40" onClick={()=>{reset();setMode("experiment")}}>Experiment</button></div>
  <div className="flex items-center justify-between gap-2"><span className="text-xs">Frame {index+1} of {frames.length}</span><span className="text-xs">{frame.title}</span></div>
  <div className="overflow-x-auto rounded border border-[#aeb8ce] bg-[#e5eaf8] p-3" aria-label="Simulation state">
   <div className="flex min-w-full gap-2 border-b-[12px] border-[#2846c7] pb-1">{frame.cells.map((cell,i)=>{const status=cell.status??(cell.active?"active":"idle");return <div key={i} className={`relative min-w-[64px] flex-1 rounded-t border border-[#aeb8ce] p-2 text-center motion-safe:transition-colors motion-safe:duration-300 ${status==="match"?"bg-[#ffc83d]":status==="active"?"bg-[#b8c7ff]":status==="checked"?"bg-[#d4dae9]":"bg-[#fffdf5]"}`}><div className="break-words font-mono text-[10px]">{cell.label}</div><strong className="mt-2 block break-words text-base">{cell.value}</strong><span className="block text-[10px]">{status==="match"?"MATCH":status==="active"?"ACTIVE":status==="checked"?"CHECKED":"\u00a0"}</span></div>})}</div>
   {frame.cells.length===0&&<p className="py-4 text-center text-sm">Empty collection</p>}
   {frame.output!==undefined&&<p className="mt-3 border-l-4 border-[#ff633d] bg-[#fffdf5] p-2 font-mono text-sm">Output: {frame.output}</p>}
  </div>
  <div className="flex items-center gap-3 border-l-4 border-[#2846c7] bg-[#e5eaf8] p-3 text-sm leading-relaxed"><GuideCreature state={playing?"speaking":"idle"} className="w-12 shrink-0"/><p aria-live="polite"><strong>Cresnel: </strong>{frame.narration}</p></div>
  <div className="flex flex-wrap items-center gap-2"><button type="button" aria-label={playing?"Pause":"Play"} className="rounded-lg border p-2" onClick={()=>{if(playing)setPlaying(false);else{if(last)setPosition(0);setPlaying(true)}}}>{playing?<Pause size={18}/>:<Play size={18}/>}</button><button type="button" aria-label="Previous frame" className="rounded-lg border p-2 disabled:opacity-40" disabled={index===0} onClick={()=>{setPlaying(false);setPosition(Math.max(0,index-1))}}><ArrowLeft size={18}/></button><button type="button" aria-label="Next frame" className="rounded-lg border p-2 disabled:opacity-40" disabled={last} onClick={()=>{setPlaying(false);setPosition(index+1)}}><ArrowRight size={18}/></button><button type="button" className="rounded-lg border p-2" aria-label="Reset trace" onClick={reset}><RotateCcw size={18}/></button>{supported&&<label className="ml-auto flex items-center gap-2 text-xs"><Volume2 size={15}/><input type="checkbox" checked={voice} onChange={e=>setVoice(e.target.checked)}/>Local voice if available</label>}</div>
  {mode==="experiment"&&<><div className="space-y-3 border-t pt-4"><h4 className="text-sm font-semibold">Try changing the inputs</h4>{demo.controls.map(c=><label key={c.key} className="block text-sm"><span className="flex justify-between"><span>{c.label}</span><strong>{values[c.key]}</strong></span><input className="w-full accent-[#2846c7]" type="range" min={c.min} max={c.max} step={c.step??1} value={values[c.key]} onChange={e=>edit(c.key,Number(e.target.value))}/></label>)}</div>
  <div className="space-y-2 border-t pt-4"><label className="block text-sm font-semibold" htmlFor={demo.id+"-prediction"}>Predict the final output</label><div className="flex flex-wrap gap-2"><input id={demo.id+"-prediction"} className="min-w-0 flex-1 rounded-lg border bg-transparent p-2 text-sm" value={prediction} onChange={e=>{setPrediction(e.target.value);setFeedback("")}}/><button type="button" disabled={!prediction.trim()} className="rounded-lg border px-3 py-2 text-sm disabled:opacity-40" onClick={()=>{const expected=frames[frames.length-1].output;setFeedback(prediction.trim()===expected?"Matches the illustrative trace.":"Compare your prediction with the final trace.");setPlaying(false);setPosition(frames.length-1)}}>Compare</button></div>{feedback&&<p role="status" className="text-sm">{feedback}</p>}</div>
  <button type="button" className="text-sm font-semibold underline" onClick={()=>setShowCode(v=>!v)} aria-expanded={showCode}>{showCode?"Hide":"Show"} {demo.code?"implementation and shortcut":"reasoning and shortcut"}</button>
  {showCode&&<div className="space-y-3">{demo.code&&<><div className="flex flex-wrap gap-2">{LANGUAGES.map(l=><button type="button" key={l} aria-pressed={l===language} onClick={()=>setLanguage(l)} className={`rounded-lg border px-3 py-2 text-xs ${l===language?"border-[#2846c7] font-semibold":""}`}>{LANGUAGE_LABELS[l]}</button>)}</div><pre className="overflow-x-auto rounded-lg bg-slate-500/10 p-3 text-xs"><code>{demo.code(values,language)}</code></pre><p className="text-xs opacity-70">Teaching snippet: add the normal imports, entry point or class wrapper for a complete program.</p></>}<p className="text-sm"><strong>Pattern: </strong>{demo.shortcut}</p><p className="text-sm"><strong>Watch out: </strong>{demo.trap}</p></div>}
  </>}
  {mode==="teach"&&last&&<p className="text-sm">You have reached the final explanation. Open Experiment to change inputs, predict outcomes and inspect the reasoning.</p>}
  <p className="text-xs opacity-70">Formative learning only; no assessment, mastery, reward or retention evidence is recorded.</p>
 </section>
}
