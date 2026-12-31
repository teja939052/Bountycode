import {useState} from "react";
import {runLab} from "../bc2/content_enrichment_v2/engines.mjs";
import {DEFAULT_SCENE_SPEED,SCENE_SPEEDS,useScenePlayback} from "./useScenePlayback";

type WindowFrame={title:string;detail:string;cells:{label:string;value:number;active:boolean}[]};
type WindowRun={frames:WindowFrame[];result:number};
const INITIAL_VALUES="2,1,5,1,3";
const INITIAL_SIZE="3";
function calculate(values:string,size:string):WindowRun{
 return runLab("fixedWindow",{values,k:size}) as WindowRun;
}

/** A local, unscored model; the server remains responsible for independent checks. */
export default function FixedWindowExperiment(){
 const [values,setValues]=useState(INITIAL_VALUES),[size,setSize]=useState(INITIAL_SIZE);
 const [run,setRun]=useState<WindowRun|null>(()=>calculate(INITIAL_VALUES,INITIAL_SIZE));
 const [error,setError]=useState(""),[speed,setSpeed]=useState(DEFAULT_SCENE_SPEED);
 const playback=useScenePlayback(run?.frames.length??0,speed,!!run);
 const frame=run?.frames[playback.index];
 function invalidate(){playback.reset();setRun(null);setError("")}
 function build(){
  playback.reset();setError("");
  try{setRun(calculate(values,size))}
  catch(e){setRun(null);setError(e instanceof Error?e.message:"Unable to build this example.")}
 }
 return <div className="space-y-4">
  <p className="text-sm text-slate-700">Keep exactly k consecutive values. Build the first sum, then remove the outgoing value and add the incoming value.</p>
  <div className="grid gap-3 sm:grid-cols-2">
   <label className="text-sm font-medium">Array values
    <input className="mt-1 block w-full rounded-lg border bg-white p-3 font-mono" value={values} onChange={e=>{invalidate();setValues(e.target.value)}} aria-describedby="window-input-help"/>
   </label>
   <label className="text-sm font-medium">Window size k
    <input className="mt-1 block w-full rounded-lg border bg-white p-3 font-mono" inputMode="numeric" value={size} onChange={e=>{invalidate();setSize(e.target.value)}}/>
   </label>
  </div>
  <p id="window-input-help" className="text-xs text-slate-600">Enter 1–32 comma-separated whole numbers. Choose k from 1 to the number of values.</p>
  <button type="button" className="min-h-11 rounded-lg bg-emerald-800 px-4 py-2 font-semibold text-white" onClick={build}>Build trace</button>
  {error&&<p role="alert" className="rounded-lg bg-red-50 p-3 text-sm text-red-800">{error}</p>}
  {!run&&!error&&<p role="status" className="text-sm">Inputs changed. Build a new trace to see their effect.</p>}
  {frame&&run&&<section aria-label="Fixed-window trace" className="space-y-3 rounded-xl border border-emerald-200 bg-white p-4">
   <p className="text-xs font-semibold text-emerald-800">Computed teaching model · step {playback.index+1} of {run.frames.length}</p>
   <h4 className="font-semibold">{frame.title}</h4>
   <div className="flex flex-wrap gap-2" role="group" aria-label="Window values">
    {frame.cells.map(cell=><div key={cell.label} data-active={cell.active} className={`min-w-12 rounded-lg border p-2 text-center font-mono ${cell.active?"border-emerald-800 bg-emerald-100":"border-slate-200 bg-slate-50"}`} aria-label={`Index ${cell.label}: ${cell.value}, ${cell.active?"in current window":"outside current window"}`}>
     <span className="block text-xs text-slate-600">{cell.label}</span><strong>{cell.value}</strong>
    </div>)}
   </div>
   <p aria-live={playback.playing?"off":"polite"} className="text-sm">{frame.detail}</p>
   {playback.index===run.frames.length-1&&<p className="text-sm font-semibold">Maximum complete-window sum: {run.result}</p>}
   {run.frames.length>1&&<nav aria-label="Fixed-window playback" className="flex flex-wrap items-center gap-2">
    <button type="button" className="min-h-11 rounded-lg border px-3 disabled:opacity-40" disabled={playback.index===0} onClick={()=>playback.seek(playback.index-1)}>Previous</button>
    <button type="button" className="min-h-11 rounded-lg border px-3" onClick={playback.toggle}>{playback.playing?"Pause":playback.index===run.frames.length-1?"Replay":"Play"}</button>
    <button type="button" className="min-h-11 rounded-lg border px-3 disabled:opacity-40" disabled={playback.index===run.frames.length-1} onClick={()=>playback.seek(playback.index+1)}>Next</button>
    <button type="button" className="min-h-11 rounded-lg border px-3" onClick={playback.reset}>Reset</button>
    <label className="text-sm">Speed <select className="rounded border p-2" value={speed} onChange={e=>setSpeed(Number(e.target.value))}>{SCENE_SPEEDS.map(n=><option key={n} value={n}>{n}x</option>)}</select></label>
    <input aria-label="Jump to window step" type="range" min={0} max={run.frames.length-1} value={playback.index} onChange={e=>playback.seek(Number(e.target.value))}/>
   </nav>}
  </section>}
  <p className="text-xs text-slate-600">This is an illustrative computation, not a compiler run or independent assessment.</p>
 </div>;
}
