import {useEffect,useRef,useState} from "react";
import type {DryRun} from "../../utils/dryRunModel.mjs";
import DryRunStateTable from "./DryRunStateTable";
import {clampCursor,changedCells} from "../../utils/learningTimeline.mjs";
import TraceControls from "./TraceControls";
import VisualState from "./VisualState";
import SnapshotChanges from "./SnapshotChanges";

export default function DryRunReplay({run,source}:{run:DryRun;source?:string}){
 return <Replay key={JSON.stringify([run,source])} run={run} source={source}/>;
}
function Replay({run,source}:{run:DryRun;source?:string}){
 const [scenario,setScenario]=useState(0),[cursor,setCursor]=useState(0),[playing,setPlaying]=useState(false),[speed,setSpeed]=useState(1.5);
 const active=run.scenarios[scenario],frames=active.frames,index=clampCursor(cursor,frames.length),current=frames[index],prior=frames[index-1],last=index===frames.length-1;
 useEffect(()=>{
  if(!playing)return;
  if(last){setPlaying(false);return;}
  const timer=setTimeout(()=>setCursor(i=>clampCursor(i+1,frames.length)),1000/speed);
  return()=>clearTimeout(timer);
 },[playing,index,last,speed,frames.length]);
 const sourcePane=useRef<HTMLPreElement>(null);
 useEffect(()=>{
  const pane=sourcePane.current;
  const active=pane?.querySelector<HTMLElement>('[aria-current="step"]');
  if(!pane||!active)return;
  // Scroll only the code pane, not the lesson page or keyboard focus.
  const outer=pane.getBoundingClientRect(),inner=active.getBoundingClientRect();
  if(inner.top<outer.top||inner.bottom>outer.bottom){
   pane.scrollTop+=inner.top-outer.top-(outer.height-inner.height)/2;
  }
 },[current.sourceLine,source]);
 const move=(i:number)=>{setPlaying(false);setCursor(clampCursor(i,frames.length));};
 return <section className="min-w-0 space-y-3 rounded-xl border p-4" aria-label="Worked dry run">
  <header><p className="text-xs font-semibold uppercase tracking-wide text-slate-600">Cresnel · Worked model</p><h3 className="text-lg font-semibold">{run.title}</h3><p className="text-sm text-slate-600">Authored reasoning states, not recorded compiler execution.</p></header>
  {run.scenarios.length>1&&<div className="flex flex-wrap gap-2" role="group" aria-label="Choose example">{run.scenarios.map((s,i)=><button type="button" key={i} aria-pressed={i===scenario} className={"rounded-lg border px-3 py-2 text-sm "+(i===scenario?"bg-emerald-50 border-emerald-700":"")} onClick={()=>{setScenario(i);move(0)}}>{s.label}</button>)}</div>}
  <p aria-live={playing?"off":"polite"} className="whitespace-pre-wrap break-words text-sm">{current.caption}</p>
  <div className={source?"grid min-w-0 gap-3 lg:grid-cols-2":"min-w-0"}>
  {source&&<div className="min-w-0" data-comparator-slot="reserved"><h4 className="mb-2 text-sm font-semibold">Code · active line</h4><pre ref={sourcePane} tabIndex={0} aria-label="Synchronized authored code" className="max-h-80 overflow-auto rounded-lg border bg-[#f8f4e9] p-2 text-xs leading-6 text-[#273d35]"><code>{source.split("\n").map((line,i)=><span key={i} aria-current={current.sourceLine===i+1?"step":undefined} className={"block whitespace-pre "+(current.sourceLine===i+1?"border-l-4 border-amber-600 bg-[#f5e6b4]":"border-l-4 border-transparent")}><span aria-hidden="true" className="mr-3 inline-block w-6 text-right text-slate-500">{i+1}</span>{line||" "}</span>)}</code></pre></div>}
  <VisualState layout={current.layout} visual={current.visual} cells={prior?changedCells(prior.cells,current.cells):current.cells} label="Illustrative dry-run state"/></div>
  {prior&&<SnapshotChanges before={prior.cells} after={current.cells} recorded/>}
  <TraceControls index={index} length={frames.length} playing={playing} speed={speed} onMove={move} onReset={()=>move(0)} onSpeed={setSpeed} onToggle={()=>{if(playing)setPlaying(false);else{if(last)setCursor(0);setPlaying(true)}}}/>
  <DryRunStateTable frames={frames} index={index} onMove={move}/>
  {run.complexity&&<section className="rounded-lg border p-3 text-sm"><h4 className="font-semibold">Algorithm cost under stated assumptions</h4><p>Time: {run.complexity.time}</p><p>Auxiliary space: {run.complexity.space}</p><p className="text-slate-600">{run.complexity.assumptions}</p></section>}
  <p className="text-xs text-slate-500">Exploration only; no independent mastery or execution evidence.</p>
 </section>;
}
