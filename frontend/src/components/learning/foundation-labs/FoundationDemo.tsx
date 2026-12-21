import ApproachComparison from "./ApproachComparison";
import {useEffect,useMemo,useRef,useState} from "react";
import GuideCreature from "../GuideCreature";
import {useCresnelVoice,CresnelVoiceSelect} from "../useCresnelVoice";
import VisualState from "../VisualState";
import SnapshotChanges from "../SnapshotChanges";
import DryRunStateTable from "../DryRunStateTable";
import "./foundationVisual.css";
import {Volume2} from "lucide-react";
import TraceControls from "../TraceControls";
import {clampCursor} from "../../../utils/learningTimeline.mjs";
import {type Demo,type Language,LANGUAGES,LANGUAGE_LABELS,initialValues,updateControl,selectLanguage} from "./contracts";

export default function FoundationDemo(props:{demo:Demo;preferredLanguage:string}){
 return <FoundationSession key={JSON.stringify([props.demo.id,props.preferredLanguage])} {...props}/>;
}
function FoundationSession({demo,preferredLanguage}:{demo:Demo;preferredLanguage:string}){
 const [values,setValues]=useState(()=>initialValues(demo));
 const [language,setLanguage]=useState<Language>(()=>selectLanguage(preferredLanguage));
 const [position,setPosition]=useState(0);
 const [playing,setPlaying]=useState(false);
 const [speed,setSpeed]=useState(1.5);
 const [voice,setVoice]=useState(false);
 const [showCode,setShowCode]=useState(false);
 const [prediction,setPrediction]=useState("");
 const [feedback,setFeedback]=useState("");
 const profile=useCresnelVoice(),localVoice=profile.localVoice;
 const [mode,setMode]=useState<"teach"|"experiment">("teach");
 const frames=useMemo(()=>demo.trace(values),[demo,values]);
 const tableFrames=useMemo(()=>frames.map(f=>({caption:f.narration,cells:f.cells})),[frames]);
 const index=clampCursor(position,frames.length);
 const frame=frames[index],last=index===frames.length-1;
 useEffect(()=>{
  if(!playing||!frame)return;
  let cancelled=false;
  let timer:ReturnType<typeof setTimeout>;
  const advance=()=>{if(cancelled)return;cancelled=true;if(last)setPlaying(false);else setPosition(i=>i+1)};
  const readingTime=Math.max(800,frame.narration.split(/\s+/).length*420/speed);
  if(voice&&localVoice){
   const fallback=()=>{if(!cancelled){clearTimeout(timer);timer=setTimeout(advance,readingTime)}};
   const ok=profile.speak(frame.narration,speed,{onEnd:advance,onError:fallback,onInterrupted:()=>{if(!cancelled)setPlaying(false)}});
   if(ok)timer=setTimeout(()=>{if(!cancelled)setPlaying(false)},Math.max(15000,readingTime*3));
   else fallback();
  }else timer=setTimeout(advance,readingTime);
  return()=>{cancelled=true;clearTimeout(timer);profile.stop()};
 },[playing,index,frame,last,voice,localVoice,speed]);
 const reset=()=>{setPlaying(false);setPosition(0);setPrediction("");setFeedback("")};
 const edit=(key:string,value:number)=>{reset();setValues(old=>updateControl(demo,old,key,value))};
 if(!frame)return null;
 return <section className="foundation-visual my-4 overflow-hidden p-3 sm:p-4 space-y-4" aria-label={demo.title}>
  <div><p className="text-xs font-mono font-semibold text-[#2846c7]">LEARNING LAB / CONNECT</p><h3 className="mt-1 text-lg font-semibold">{demo.title}</h3><p className="mt-1 text-sm leading-relaxed">{demo.purpose}</p></div>
  <div className="flex flex-wrap items-center gap-2 border-b border-[#ccd3e1] pb-3"><button type="button" aria-pressed={mode==="teach"} className="rounded border px-3 py-2 text-sm" onClick={()=>{reset();setValues(initialValues(demo));setMode("teach")}}>Learn the idea</button><button type="button" aria-pressed={mode==="experiment"} disabled={mode==="teach"&&!last} className="rounded border px-3 py-2 text-sm disabled:opacity-40" onClick={()=>{reset();setMode("experiment")}}>Experiment</button></div>
  <div className="flex items-center justify-between gap-2"><span className="text-xs">Frame {index+1} of {frames.length}</span><span className="text-xs">{frame.title}</span></div>
  <VisualState cells={frame.cells} layout={frame.layout} output={frame.output} visual={frame.visual} label="Illustrative simulation state"/>
  {index>0&&!playing&&<details className="text-sm"><summary className="cursor-pointer py-2">Compare with the previous frame</summary><SnapshotChanges before={frames[index-1].cells} after={frame.cells}/></details>}
  <div className="foundation-narration flex items-center gap-3 p-3 text-sm leading-relaxed"><GuideCreature state={playing?"speaking":"idle"} className="w-12 shrink-0"/><p aria-live="polite"><strong>Cresnel: </strong>{frame.narration}</p></div>
  <TraceControls index={index} length={frames.length} playing={playing} speed={speed} onSpeed={setSpeed} onMove={i=>{setPlaying(false);setPosition(clampCursor(i,frames.length))}} onReset={reset} onToggle={()=>{if(playing)setPlaying(false);else{if(last)setPosition(0);setPlaying(true)}}}/>
  {(mode==="experiment"||last)&&<DryRunStateTable frames={tableFrames} index={index} onMove={i=>{setPlaying(false);setPosition(clampCursor(i,frames.length))}}/>}
  {localVoice&&<label className="flex items-center gap-2 text-xs"><Volume2 size={15}/><input type="checkbox" checked={voice} onChange={e=>setVoice(e.target.checked)}/>Local voice</label>}
  <CresnelVoiceSelect profile={profile}/>
  {mode==="experiment"&&<><div className="space-y-3 border-t pt-4"><h4 className="text-sm font-semibold">Try changing the inputs</h4>{demo.controls.map(c=><label key={c.key} className="block text-sm"><span className="flex justify-between"><span>{c.label}</span><strong>{values[c.key]}</strong></span><input className="w-full accent-[#2846c7]" type="range" min={c.min} max={c.max} step={c.step??1} value={values[c.key]} onChange={e=>edit(c.key,Number(e.target.value))}/></label>)}</div>
  <div className="space-y-2 border-t pt-4"><label className="block text-sm font-semibold" htmlFor={demo.id+"-prediction"}>Predict the final output</label><div className="flex flex-wrap gap-2"><input id={demo.id+"-prediction"} className="min-w-0 flex-1 rounded-lg border bg-transparent p-2 text-sm" value={prediction} onChange={e=>{setPrediction(e.target.value);setFeedback("")}}/><button type="button" disabled={!prediction.trim()} className="rounded-lg border px-3 py-2 text-sm disabled:opacity-40" onClick={()=>{const expected=frames[frames.length-1].output;setFeedback(prediction.trim()===expected?"Matches the illustrative trace.":"Compare your prediction with the final trace.");setPlaying(false);setPosition(frames.length-1)}}>Compare</button></div>{feedback&&<p role="status" className="text-sm">{feedback}</p>}</div>
  <button type="button" className="text-sm font-semibold underline" onClick={()=>setShowCode(v=>!v)} aria-expanded={showCode}>{showCode?"Hide":"Show"} {demo.code?"implementation and shortcut":"reasoning and shortcut"}</button>
  {showCode&&<div className="space-y-3">{demo.code&&<><div className="flex flex-wrap gap-2">{LANGUAGES.map(l=><button type="button" key={l} aria-pressed={l===language} onClick={()=>setLanguage(l)} className={`rounded-lg border px-3 py-2 text-xs ${l===language?"border-[#2846c7] font-semibold":""}`}>{LANGUAGE_LABELS[l]}</button>)}</div><pre className="overflow-x-auto rounded-lg bg-slate-500/10 p-3 text-xs"><code>{demo.code(values,language)}</code></pre><p className="text-xs opacity-70">Teaching snippet: add the normal imports, entry point or class wrapper for a complete program.</p></>}<p className="text-sm"><strong>Pattern: </strong>{demo.shortcut}</p><p className="text-sm"><strong>Watch out: </strong>{demo.trap}</p></div>}
  </>}
  {last&&demo.compare&&<ApproachComparison key={JSON.stringify(values)} comparison={demo.compare(values)}/>}
  {mode==="teach"&&last&&<p className="text-sm">You have reached the final explanation. Open Experiment to change inputs, predict outcomes and inspect the reasoning.</p>}
  <p className="text-xs opacity-70">Formative learning only; no assessment, mastery, reward or retention evidence is recorded.</p>
 </section>
}
