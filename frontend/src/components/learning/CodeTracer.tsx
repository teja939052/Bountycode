import {useEffect,useRef,useState} from "react";
import {compilerApi} from "../../services/api/coding";
import {normalizeTrace, type NormalizedTrace} from "../../utils/tracePresentation.mjs";
import VisualState from "./VisualState";
import TraceControls from "./TraceControls";
import DiagnosticHints from "./DiagnosticHints";
import {clampCursor, changedCells, snapshotDelta} from "../../utils/learningTimeline.mjs";
import GuideCreature from "./GuideCreature";
import "./cresnelReview.css";

type Props={code:string;language?:string;stdin?:string;className?:string;providedTrace?:unknown};
export default function CodeTracer(props:Props){
 // Remount synchronously when the source/input identity changes. An older
 // async response or playback cursor must never appear against new source.
 const identity=JSON.stringify([props.code,props.language??"python",props.stdin??""]);
 return <TraceSession key={identity} {...props}/>;
}
function TraceSession({code,language="python",stdin="",className="",providedTrace}:Props){
 const [trace,setTrace]=useState<NormalizedTrace|null>(null),[index,setIndex]=useState(0),[busy,setBusy]=useState(false);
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
 const previous=index>0?steps[index-1]:undefined;
 const comparable=trace?.kind==="recorded"&&previous&&step&&previous.cells.length>0&&step.cells.length>0;
 const cells=comparable?changedCells(previous.cells,step.cells):step?.cells??[];
 const changes=comparable?snapshotDelta(previous.cells,step.cells):[];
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
    {step.structure&&<div className="rounded border p-3 text-sm space-y-1"><strong>Lexical structure</strong><p>{step.structure.parentKind===null?"Top-level statement":`Inside ${step.structure.parentKind} at line ${step.structure.parentLine}`} · depth {step.structure.depth}</p><p>Source span: line {step.line}{step.structure.endLine!==step.line?`–${step.structure.endLine}`:""}. This is source nesting, not a runtime call stack.</p></div>}
    {step.cells.length?<VisualState cells={cells} layout="relation" label={trace?.kind==="recorded"?"Recorded variable state":"Illustrative variable state"}/>:<p className="cr-note">No runtime variable values are available for this item.</p>}
    {comparable&&<div className="rounded border p-3 text-sm"><strong>Changes in displayed snapshot</strong>{changes.length?<ul className="mt-2 space-y-1">{changes.map((change,i)=><li key={i} className="break-words"><code>{change.label}</code> · {change.kind}: {change.before??"(not shown)"} → {change.after??"(not shown)"}</li>)}</ul>:<p>No displayed values changed.</p>}<p className="mt-2 text-xs opacity-75">Missing values are not proof that a variable was deleted. Snapshots may be partial.</p></div>}
   </div>}
  </div>
  {trace?.diagnostic&&<><p role="alert" className="cr-note">Syntax{trace.diagnostic.line?" · line "+trace.diagnostic.line:""}: {trace.diagnostic.message}</p><DiagnosticHints key={trace.diagnostic.line+":"+trace.diagnostic.message} kind="syntax"/></>}
  <TraceControls index={index} length={steps.length} playing={playing} speed={speed} onSpeed={setSpeed} onMove={move} onReset={()=>move(0)} onToggle={()=>{if(playing)setPlaying(false);else{if(last)setIndex(0);setPlaying(true)}}}/>
  {trace?.truncated&&<p className="cr-note">This trace is truncated; additional events or statements may not be shown.</p>}
  {trace?.kind==="recorded"&&trace.output!==null&&<div className="cr-result"><strong>Reported runtime output</strong><pre>{trace.output||"(empty)"}</pre></div>}
  {providedTrace===undefined&&<button type="button" disabled={busy||!code.trim()} onClick={()=>void requestTrace()}>{trace?"Request another trace":"Request analysis"}</button>}
 </section>
}
