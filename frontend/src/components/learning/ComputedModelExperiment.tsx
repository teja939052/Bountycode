import {useId,useState} from "react";
import {runLab} from "../bc2/content_enrichment_v2/engines.mjs";
import type {PracticeFrame,VisualGraphic} from "../../services/api/releasedPractice";
import VisualReplay from "./VisualReplay";
import {displayPrediction,predictionMatches,projectPrediction,type PredictionValue} from "./modelPrediction";
import {toTeachingFrames,type TeachingCapabilityProfile} from "./teachingCapabilityRegistry";

type ModelResult = {
  frames:{title:string;detail:string;source_line?:number;visual?:VisualGraphic;cells:{label:string;value:string}[];board?:{
    rows:string[][];active?:[number,number];path?:[number,number][];selected?:[number,number][];
  };headers?:string[];rows?:unknown[][];rowIds?:string[];stage?:string;graph?:{n:number;edges:[number,number][];active:number;visited:number[];directed?:boolean};coordinate?:{x:number;y:number}}[];
  result:unknown;
  rows?:unknown;
  source?:string;
};
export default function ComputedModelExperiment({profile}:{profile:TeachingCapabilityProfile}) {
  const id=useId();
  const initial=()=>Object.fromEntries(profile.fields.map(field=>[field.key,field.initial]));
  const [inputs,setInputs]=useState(initial);
  const [prediction,setPrediction]=useState("");
  const [run,setRun]=useState<ModelResult|null>(null);
  const [error,setError]=useState("");
  const [lastRun,setLastRun]=useState<{inputs:Record<string,string>;result:PredictionValue}|null>(null);
  const [comparison,setComparison]=useState<typeof lastRun>(null);
  const result=run&&lastRun?displayPrediction(lastRun.result):"";
  const matches=run&&lastRun?predictionMatches(prediction,lastRun.result):false;
  function clear(){setRun(null);setError("")}
  function execute(){
    if(!prediction.trim())return;
    clear();
    try {
      const next=runLab(profile.engine,inputs) as ModelResult;
      if(lastRun&&profile.fields.some(field=>lastRun.inputs[field.key]!==inputs[field.key]))setComparison(lastRun);
      setLastRun({inputs:{...inputs},result:projectPrediction(next,profile.predictionProjection)});
      setRun(next);
    }
    catch(reason){setError(reason instanceof Error?reason.message:"Unable to build this trace.")}
  }
  const changes=comparison?profile.fields.filter(field=>comparison.inputs[field.key]!==inputs[field.key]):[];
  const frames:PracticeFrame[]=run?toTeachingFrames(run.frames.map(frame=>({
    ...frame,...(frame.board?{visual:{kind:"board",label:profile.title,...frame.board} as const}:{})
  })),profile.title):[];
  return <div className="space-y-4">
    <form className="space-y-4" onSubmit={event=>{event.preventDefault();execute()}}>
      <div className="grid gap-4 sm:grid-cols-2">
      {profile.fields.map(field=><label className="block text-sm font-medium" key={field.key}>
        <span id={id+"-"+field.key+"-label"}>{field.label}</span><input className="mt-1 block w-full rounded-lg border bg-white p-3 font-mono"
          aria-labelledby={id+"-"+field.key+"-label"} aria-describedby={id+"-"+field.key} value={inputs[field.key]} maxLength={100}
          onChange={event=>{setInputs(old=>({...old,[field.key]:event.target.value}));clear();setPrediction("")}}/>
        <span className="mt-1 block text-xs font-normal text-slate-600" id={id+"-"+field.key}>{field.help}</span>
      </label>)}
      </div>
      <label className="block text-sm font-medium">{profile.predictionLabel??"Predict the number of solutions"}
        <input type={profile.resultLabel?"text":"number"} required min={profile.resultLabel?undefined:0} step={1} value={prediction} className="mt-1 block w-full rounded-lg border bg-white p-3"
          onChange={event=>{setPrediction(event.target.value);clear()}}/>
      </label>
      <div className="flex flex-wrap gap-3">
        <button type="submit" disabled={!prediction.trim()} className="min-h-11 rounded-lg bg-emerald-800 px-4 py-2 text-sm font-semibold text-white disabled:opacity-50">Build and compare trace</button>
        <button type="button" className="min-h-11 rounded-lg border px-4 py-2 text-sm" onClick={()=>{setInputs(initial());setPrediction("");setLastRun(null);setComparison(null);clear()}}>Restore example</button>
      </div>
    </form>
    {error&&<p role="alert" className="text-sm text-red-800">{error}</p>}
    {run&&<><p role="status" className="text-sm font-semibold">
      {matches?"Prediction matched.":`You predicted ${prediction}.`} {profile.resultLabel?`${profile.resultLabel}: ${result}`:`The model found ${result} solution(s).`}
    </p>{comparison&&changes.length>0&&<section className="rounded-lg border border-emerald-200 bg-white p-4 text-sm" aria-label="Compare experiments">
      <h4 className="font-semibold">What changed?</h4>
      <dl className="mt-2 grid gap-2">{changes.map(field=><div key={field.key} className="min-w-0"><dt className="text-slate-600">{field.label}</dt><dd className="break-all font-mono">{comparison.inputs[field.key]||"(empty)"} → {inputs[field.key]||"(empty)"}</dd></div>)}
      <div><dt className="text-slate-600">{profile.resultLabel??"Solutions found"}</dt><dd className="font-semibold">{displayPrediction(comparison.result)} → {result}</dd></div></dl>
    </section>}<VisualReplay title={profile.title} frames={frames} source={run.source}/></>}
    <p className="text-xs text-slate-600">Computed teaching model with bounded inputs. Edit one input, predict again and inspect the state changes. Source highlighting illustrates the model; it is not an observed execution trace.</p>
  </div>;
}
