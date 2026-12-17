import {useEffect,useRef,useState} from "react";
import {compilerApi} from "../../services/api/coding";
import {normalizeTrace} from "../../utils/tracePresentation.mjs";
import VisualState from "./VisualState";
import TraceControls from "./TraceControls";
import DiagnosticHints from "./DiagnosticHints";
import {clampCursor} from "../../utils/learningTimeline.mjs";
import GuideCreature from "./GuideCreature";
import "./cresnelReview.css";

type Step={line:number|null;action:string;explanation:string;cells:{label:string;value:string}[]};
type Trace={kind:string;source:string;steps:Step[];output:string|null;message:string;truncated?:boolean;diagnostic?:{line:number|null;message:string}};
export default function CodeTracer({code,language="python",stdin="",className="",providedTrace}:{code:string;language?:string;stdin?:string;className?:string;providedTrace?:unknown}){
 const [trace,setTrace]=useState<Trace|null>(null),[index,setIndex]=useState(0),[busy,setBusy]=useState(false);
 const [playing,setPlaying]=useState(false),[speed,setSpeed]=useState(1.5);
 const epoch=useRef(0);
 const lines=code.split("\n");
 useEffect(()=>{
  epoch.current++;setTrace(providedTrace===undefined?null:normalizeTrace(providedTrace,code.split("\n").length));setIndex(0);setPlaying(false);setBusy(false);
  return()=>{epoch.current++};
 },[code,language,stdin,providedTrace]);
 async function requestTrace(){
  const run=++epoch.current;
  setTrace(null);setIndex(0);setPlaying(false);setBusy(true);
  try{
   const raw=await compilerApi.traceCode({code,language,stdin});
   if(epoch.current===run)setTrace(normalizeTrace(raw,code.split("\n").length));
  }catch(e){
   if(epoch.current===run)setTrace({kind:"unavailable",source:"unavailable",steps:[],output:null,message:e instanceof Error?e.message:"Trace unavailable."});
  }finally{if(epoch.current===run)setBusy(false)}
 }
 const steps=trace?.steps??[],step=steps[index],last=index>=steps.length-1;
 useEffect(()=>{
  if(!playing||!steps.length)return;
  if(last){setPlaying(false);return;}
  const timer=setTimeout(()=>setIndex(i=>i+1),1000/speed);
  return()=>clearTimeout(timer);
 },[playing,index,last,speed,steps.length]);
 const move=(i:number)=>{setPlaying(false);setIndex(clampCursor(i,steps.length));};
 return <section className={className+" cresnel-review"} aria-label="Source and trace review">
  <header><p className="cr-kicker">CRESNEL · CODE ANALYSIS</p><h2>Understand the program</h2><p>{language.toUpperCase()} · {trace?.kind==="recorded"?"Recorded execution":trace?.kind==="illustrative"?"Illustrative analysis":trace?.kind==="static"?"Static source structure":"Trace availability"}</p></header>
  {busy?<p role="status">Requesting trace…</p>:<p role="status">{trace?.message??"Request analysis when you are ready. Availability depends on the runtime."}</p>}
  <div className="grid min-w-0 gap-4 lg:grid-cols-2">
   <pre className="cr-code max-h-[30rem] overflow-auto"><code>{lines.map((line,i)=><span key={i} className="block whitespace-pre" aria-current={(step?.line??trace?.diagnostic?.line)===i+1?"step":undefined} style={(step?.line??trace?.diagnostic?.line)===i+1?{background:"var(--cr-line,#c9bbd4)"}:undefined}><span className="mr-3 opacity-60">{i+1}</span>{line||" "}</span>)}</code></pre>
   {step&&<div className="min-w-0 space-y-3"><p className="text-sm">{trace?.kind==="illustrative"?"Suggested event":trace?.kind==="static"?"Source statement":"Recorded event"} {index+1} / {steps.length}{step.line?" · line "+step.line:""}</p>
    <div className="cr-narration"><GuideCreature state={playing?"speaking":"thinking"}/><div><strong>{step.action}</strong>{step.explanation!==step.action&&<p>{step.explanation}</p>}</div></div>
    {step.cells.length?<VisualState cells={step.cells} layout="relation" label={trace?.kind==="recorded"?"Recorded variable state":"Illustrative variable state"}/>:<p className="cr-note">No runtime variable values are available for this item.</p>}
   </div>}
  </div>
  {trace?.diagnostic&&<><p role="alert" className="cr-note">Syntax{trace.diagnostic.line?" · line "+trace.diagnostic.line:""}: {trace.diagnostic.message}</p><DiagnosticHints key={trace.diagnostic.line+":"+trace.diagnostic.message} kind="syntax"/></>}
  <TraceControls index={index} length={steps.length} playing={playing} speed={speed} onSpeed={setSpeed} onMove={move} onReset={()=>move(0)} onToggle={()=>{if(playing)setPlaying(false);else{if(last)setIndex(0);setPlaying(true)}}}/>
  {trace?.truncated&&<p className="cr-note">Only the first 200 events are displayed.</p>}
  {trace?.kind==="recorded"&&trace.output!==null&&<div className="cr-result"><strong>Reported runtime output</strong><pre>{trace.output||"(empty)"}</pre></div>}
  {providedTrace===undefined&&<button type="button" disabled={busy||!code.trim()} onClick={()=>void requestTrace()}>{trace?"Request another trace":"Request analysis"}</button>}
 </section>
}
