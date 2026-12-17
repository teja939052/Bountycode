import {useEffect,useState} from "react";
import type {DryRun} from "../../utils/dryRunModel.mjs";
import {dryRunTable} from "../../utils/dryRunModel.mjs";
import {clampCursor,changedCells} from "../../utils/learningTimeline.mjs";
import TraceControls from "./TraceControls";
import VisualState from "./VisualState";
import SnapshotChanges from "./SnapshotChanges";

export default function DryRunReplay({run}:{run:DryRun}){
 return <Replay key={JSON.stringify(run)} run={run}/>;
}
function Replay({run}:{run:DryRun}){
 const [scenario,setScenario]=useState(0),[cursor,setCursor]=useState(0),[playing,setPlaying]=useState(false),[speed,setSpeed]=useState(1.5);
 const active=run.scenarios[scenario],frames=active.frames,index=clampCursor(cursor,frames.length),current=frames[index],prior=frames[index-1],last=index===frames.length-1;
 const [showTable,setShowTable]=useState(false);
 useEffect(()=>{
  if(!playing)return;
  if(last){setPlaying(false);return;}
  const timer=setTimeout(()=>setCursor(i=>clampCursor(i+1,frames.length)),1000/speed);
  return()=>clearTimeout(timer);
 },[playing,index,last,speed,frames.length]);
 const move=(i:number)=>{setPlaying(false);setCursor(clampCursor(i,frames.length));};
 const table=showTable?dryRunTable(frames):null;
 return <section className="min-w-0 space-y-3 rounded-xl border p-4" aria-label="Worked dry run">
  <header><p className="text-xs font-semibold uppercase tracking-wide text-slate-600">Cresnel · Worked model</p><h3 className="text-lg font-semibold">{run.title}</h3><p className="text-sm text-slate-600">Authored reasoning states, not recorded compiler execution.</p></header>
  {run.scenarios.length>1&&<div className="flex flex-wrap gap-2" role="group" aria-label="Choose example">{run.scenarios.map((s,i)=><button type="button" key={i} aria-pressed={i===scenario} className={"rounded-lg border px-3 py-2 text-sm "+(i===scenario?"bg-emerald-50 border-emerald-700":"")} onClick={()=>{setScenario(i);move(0)}}>{s.label}</button>)}</div>}
  <p aria-live={playing?"off":"polite"} className="whitespace-pre-wrap break-words text-sm">{current.caption}</p>
  <VisualState layout={current.layout} cells={prior?changedCells(prior.cells,current.cells):current.cells} label="Illustrative dry-run state"/>
  {prior&&<SnapshotChanges before={prior.cells} after={current.cells}/>}
  <TraceControls index={index} length={frames.length} playing={playing} speed={speed} onMove={move} onReset={()=>move(0)} onSpeed={setSpeed} onToggle={()=>{if(playing)setPlaying(false);else{if(last)setCursor(0);setPlaying(true)}}}/>
  <button type="button" aria-expanded={showTable} className="rounded border px-3 py-2 text-sm" onClick={()=>setShowTable(v=>!v)}>{showTable?"Hide dry-run table":"Show dry-run table"}</button>
  {table&&<div className="max-h-96 overflow-auto"><table className="w-full border-collapse text-left text-sm"><caption className="sr-only">All authored states; dashes mean not displayed.</caption><thead><tr><th scope="col" className="border p-2">Step</th>{table.columns.map(c=><th key={c} scope="col" className="border p-2">{c}</th>)}</tr></thead><tbody>{table.rows.map(r=><tr key={r.index} className={r.index===index?"bg-emerald-50":""}><th scope="row" className="border p-2"><button type="button" aria-current={r.index===index?"step":undefined} onClick={()=>move(r.index)} className="underline">{r.index+1}</button></th>{r.values.map((v,i)=><td key={i} className="border p-2 whitespace-pre-wrap">{v??"—"}</td>)}</tr>)}</tbody></table></div>}
  {run.complexity&&<section className="rounded-lg border p-3 text-sm"><h4 className="font-semibold">Algorithm cost under stated assumptions</h4><p>Time: {run.complexity.time}</p><p>Auxiliary space: {run.complexity.space}</p><p className="text-slate-600">{run.complexity.assumptions}</p></section>}
  <p className="text-xs text-slate-500">Exploration only; no independent mastery or execution evidence.</p>
 </section>;
}
