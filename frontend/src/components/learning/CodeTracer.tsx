import {useEffect,useRef,useState} from "react";
import {compilerApi} from "../../services/api/coding";
import {browserCompilerEnabled,runBrowserCode} from "../../services/browserCompiler";
import {buildPythonTraceProgram,parsePythonTrace} from "../../utils/pythonTraceHarness.mjs";
import {normalizeTrace, type NormalizedTrace} from "../../utils/tracePresentation.mjs";
import VisualState from "./VisualState";
import SnapshotChanges from "./SnapshotChanges";
import TraceControls from "./TraceControls";
import DiagnosticHints from "./DiagnosticHints";
import {clampCursor, changedCells} from "../../utils/learningTimeline.mjs";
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
 const epoch=useRef(0),localTrace=useRef<AbortController|null>(null);
 useEffect(()=>()=>localTrace.current?.abort(),[]);
 const lines=code.split("\n");
 useEffect(()=>{
  localTrace.current?.abort();localTrace.current=null;
  epoch.current++;setTrace(providedTrace===undefined?null:normalizeTrace(providedTrace,code.split("\n").length));setIndex(0);setPlaying(false);setBusy(false);
  return()=>{epoch.current++};
 },[code,language,stdin,providedTrace]);
 async function requestTrace(){
  const run=++epoch.current;
  setTrace(null);setIndex(0);setPlaying(false);setBusy(true);
  try{
   const raw=await compilerApi.analyzeSource({code,language});
   if(epoch.current===run)setTrace(normalizeTrace(raw,code.split("\n").length));
  }catch(e){
   if(epoch.current===run)setTrace({kind:"unavailable",source:"unavailable",steps:[],output:null,message:e instanceof Error?e.message:"Trace unavailable."});
  }finally{if(epoch.current===run)setBusy(false)}
 }
 async function observePython(){
  if(busy||localTrace.current||language!=="python"||!browserCompilerEnabled(language))return;
  const run=++epoch.current,controller=new AbortController();localTrace.current=controller;
  setTrace(null);setIndex(0);setPlaying(false);setBusy(true);
  try{
   const nonce=crypto.randomUUID().replaceAll("-","");
   const result=await runBrowserCode("python",buildPythonTraceProgram(code,nonce),stdin,controller.signal);
   if(epoch.current===run)setTrace(normalizeTrace(parsePythonTrace(result,nonce,lines.length),lines.length));
  }catch(e){
   if(epoch.current===run)setTrace({kind:"unavailable",source:"unavailable",steps:[],output:null,message:e instanceof Error?e.message:"Instrumented browser run unavailable."});
  }finally{if(localTrace.current===controller)localTrace.current=null;if(epoch.current===run)setBusy(false)}
 }
 const steps=trace?.steps??[],step=steps[index],last=index>=steps.length-1;
 const previous=index>0?steps[index-1]:undefined;
 const sameObservedFrame=trace?.kind==="observed"&&previous?.observation&&step?.observation&&
  previous.observation.frameId===step.observation.frameId;
 const comparable=(trace?.kind==="recorded"||sameObservedFrame)&&previous&&step&&previous.cells.length>0&&step.cells.length>0;
 const parentStep=step?.structure?.parentId===undefined||step.structure.parentId===null?-1:
  steps.findIndex(s=>s.structure?.nodeId===step.structure?.parentId);
 const cells=comparable?changedCells(previous.cells,step.cells):step?.cells??[];
 useEffect(()=>{
  if(!playing||!steps.length)return;
  if(last){setPlaying(false);return;}
  const timer=setTimeout(()=>setIndex(i=>i+1),1000/speed);
  return()=>clearTimeout(timer);
 },[playing,index,last,speed,steps.length]);
 const move=(i:number)=>{setPlaying(false);setIndex(clampCursor(i,steps.length));};
 return <section className={className+" cresnel-review"} aria-label="Source and trace review">
  <header><p className="cr-kicker">CRESNEL · CODE ANALYSIS</p><h2>Understand the program</h2><p>{language.toUpperCase()} · {trace?.kind==="recorded"?"Recorded execution":trace?.kind==="observed"?"Instrumented browser observation":trace?.kind==="illustrative"?"Illustrative analysis":trace?.kind==="static"?(trace.source==="static_lexical"?"Lexical source landmarks":"Static AST structure"):"Trace availability"}</p></header>
  {busy?<p role="status">{localTrace.current?"Running instrumented browser observation…":"Inspecting source…"}</p>:<p role="status">{trace?.message??"Request source analysis when you are ready. Runtime variable tracing requires an isolated runtime."}</p>}
  <div className="grid min-w-0 gap-4 lg:grid-cols-2">
   <pre className="cr-code max-h-[30rem] overflow-auto"><code>{lines.map((line,i)=><span key={i} className="block whitespace-pre" aria-current={(step?.line??trace?.diagnostic?.line)===i+1?"step":undefined} style={(step?.line??trace?.diagnostic?.line)===i+1?{background:"var(--cr-line,#c9bbd4)"}:undefined}><span className="mr-3 opacity-60">{i+1}</span>{line||" "}</span>)}</code></pre>
   {step&&<div className="min-w-0 space-y-3"><p className="text-sm">{trace?.kind==="observed"?"Observed event":trace?.kind==="illustrative"?"Suggested event":trace?.kind==="static"?(trace.source==="static_lexical"?"Source token":"Source statement"):"Recorded event"} {index+1} / {steps.length}{step.line?" · line "+step.line:""}</p>
    <div className="cr-narration"><GuideCreature state={playing?"speaking":"thinking"}/><div><strong>{step.action}</strong>{step.explanation!==step.action&&<p>{step.explanation}</p>}</div></div>
    {step.structure&&<div className="rounded border p-3 text-sm space-y-1"><strong>Lexical structure</strong><p>{step.structure.parentKind===null?"Top-level statement":`Inside ${step.structure.parentKind} at line ${step.structure.parentLine}`} · depth {step.structure.depth}</p><p>Source span: line {step.line}{step.structure.endLine!==step.line?`–${step.structure.endLine}`:""}. This is source nesting, not a runtime call stack.</p>{parentStep>=0&&<button type="button" onClick={()=>move(parentStep)}>Inspect containing statement</button>}</div>}
    {step.observation&&<section className="rounded border p-3 space-y-2" aria-label="Observed call stack">
     <h3 className="font-semibold text-sm">Observed call stack</h3>
     <VisualState layout="flow" label="Student frames, outermost to current" cells={step.observation.stack.map(f=>({label:f.scope+" · frame "+f.id,value:"Line "+f.line,active:f.id===step.observation?.frameId}))}/>
     {step.observation.stackTruncated&&<p className="cr-note">Only the nearest captured frames are displayed.</p>}
     {step.observation.exception&&<p role="status">Observed exception: {step.observation.exception}. It may be handled by the program.</p>}
    </section>}
    {step.cells.length?<VisualState cells={cells} layout="relation" label={trace?.kind==="recorded"?"Recorded variable state":trace?.kind==="observed"?"Observed local values":"Illustrative variable state"}/>:<p className="cr-note">No runtime variable values are available for this item.</p>}
    {comparable&&<SnapshotChanges before={previous.cells} after={step.cells} recorded={trace?.kind==="recorded"||trace?.kind==="observed"}/>}
   </div>}
  </div>
  {trace?.diagnostic&&<><p role="alert" className="cr-note">Syntax{trace.diagnostic.line?" · line "+trace.diagnostic.line:""}{trace.diagnostic.column?":"+trace.diagnostic.column:""}: {trace.diagnostic.message}</p><DiagnosticHints key={trace.diagnostic.line+":"+trace.diagnostic.message} kind="syntax"/></>}
  {trace?.kind==="static"&&trace.source==="static_ast"&&steps.length>0&&<label className="block text-sm">Source statement
   <select className="block w-full rounded border p-2" value={index} onChange={e=>move(Number(e.target.value))}>
    {steps.map((s,i)=><option key={i} value={i}>{s.line!==null?"Line "+s.line+" · ":""}{s.action} ({i+1})</option>)}
   </select>
  </label>}
  <TraceControls index={index} length={steps.length} playing={playing} speed={speed} onSpeed={setSpeed} onMove={move} onReset={()=>move(0)} onToggle={()=>{if(playing)setPlaying(false);else{if(last)setIndex(0);setPlaying(true)}}}/>
  {trace?.truncated&&<p className="cr-note">This trace is truncated; additional events or statements may not be shown.</p>}
  {trace?.guestError&&<p role="alert">Guest ended with {trace.guestError}. The observed events may be partial.</p>}
  {trace?.guestStderr&&<pre className="cr-note whitespace-pre-wrap">{trace.guestStderr}</pre>}
  {(trace?.kind==="recorded"||trace?.kind==="observed")&&trace.output!==null&&<div className="cr-result"><strong>{trace.kind==="observed"?"Instrumented run output":"Reported runtime output"}</strong><pre>{trace.output||"(empty)"}</pre></div>}
  {language==="python"&&browserCompilerEnabled(language)&&<div className="space-y-2"><p className="cr-note">Optional: run the current source in the isolated browser with line instrumentation. Captures up to 80 events and five local values per event; instrumentation can alter behavior and is not used for grading.</p><button type="button" disabled={busy||!code.trim()} onClick={()=>void observePython()}>Observe Python execution</button>{busy&&localTrace.current&&<button type="button" onClick={()=>localTrace.current?.abort()}>Stop observation</button>}</div>}
  {providedTrace===undefined&&<button type="button" disabled={busy||!code.trim()} onClick={()=>void requestTrace()}>{trace?"Inspect source again":"Inspect source"}</button>}
 </section>
}
