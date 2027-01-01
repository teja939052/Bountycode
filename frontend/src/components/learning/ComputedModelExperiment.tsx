import {useId,useState} from "react";
import {runLab} from "../bc2/content_enrichment_v2/engines.mjs";
import type {PracticeFrame,VisualGraphic} from "../../services/api/releasedPractice";
import VisualReplay from "./VisualReplay";

type ModelResult = {
  frames:{title:string;detail:string;source_line?:number;visual?:VisualGraphic;cells:{label:string;value:string}[];board?:{
    rows:string[][];active?:[number,number];path?:[number,number][];selected?:[number,number][];
  }}[];
  result:number|string|null;
  source?:string;
};
type ComputedProfile = {
  engine:string;title:string;predictionLabel?:string;resultLabel?:string;
  fields:{key:string;label:string;initial:string;help:string}[];
};
export default function ComputedModelExperiment({profile}:{profile:ComputedProfile}) {
  const id=useId();
  const initial=()=>Object.fromEntries(profile.fields.map(field=>[field.key,field.initial]));
  const [inputs,setInputs]=useState(initial);
  const [prediction,setPrediction]=useState("");
  const [run,setRun]=useState<ModelResult|null>(null);
  const [error,setError]=useState("");
  const result=run?.result===null?"NULL":String(run?.result);
  const matches=run?.result===null?prediction.trim().toUpperCase()==="NULL":typeof run?.result==="number"?Number(prediction)===run.result:prediction.trim()===run?.result;
  function clear(){setRun(null);setError("")}
  function execute(){
    clear();
    try {setRun(runLab(profile.engine,inputs) as ModelResult)}
    catch(reason){setError(reason instanceof Error?reason.message:"Unable to build this trace.")}
  }
  const frames:PracticeFrame[]=run?.frames.map(frame=>({
    layout:"relation",caption:frame.title+". "+frame.detail,cells:frame.cells,source_line:frame.source_line,
    ...(frame.visual?{visual:frame.visual}:{}),
    ...(frame.board?{visual:{kind:"board",label:profile.title,...frame.board} as const}:{}),
  }))??[];
  return <div className="space-y-4">
    <form className="space-y-4" onSubmit={event=>{event.preventDefault();execute()}}>
      {profile.fields.map(field=><label className="block text-sm font-medium" key={field.key}>
        <span id={id+"-"+field.key+"-label"}>{field.label}</span><input className="mt-1 block w-full rounded-lg border bg-white p-3 font-mono"
          aria-labelledby={id+"-"+field.key+"-label"} aria-describedby={id+"-"+field.key} value={inputs[field.key]} maxLength={100}
          onChange={event=>{setInputs(old=>({...old,[field.key]:event.target.value}));clear();setPrediction("")}}/>
        <span className="mt-1 block text-xs font-normal text-slate-600" id={id+"-"+field.key}>{field.help}</span>
      </label>)}
      <label className="block text-sm font-medium">{profile.predictionLabel??"Predict the number of solutions"}
        <input type={profile.resultLabel?"text":"number"} required min={profile.resultLabel?undefined:0} step={1} value={prediction} className="mt-1 block w-full rounded-lg border bg-white p-3"
          onChange={event=>{setPrediction(event.target.value);clear()}}/>
      </label>
      <div className="flex flex-wrap gap-3">
        <button type="submit" disabled={!prediction.trim()} className="min-h-11 rounded-lg bg-emerald-800 px-4 py-2 text-sm font-semibold text-white disabled:opacity-50">Build and compare trace</button>
        <button type="button" className="min-h-11 rounded-lg border px-4 py-2 text-sm" onClick={()=>{setInputs(initial());setPrediction("");clear()}}>Restore example</button>
      </div>
    </form>
    {error&&<p role="alert" className="text-sm text-red-800">{error}</p>}
    {run&&<><p role="status" className="text-sm font-semibold">
      {matches?"Prediction matched.":`You predicted ${prediction}.`} {profile.resultLabel?`${profile.resultLabel}: ${result}`:`The model found ${result} solution(s).`}
    </p><VisualReplay title={profile.title} frames={frames} source={run.source}/></>}
    <p className="text-xs text-slate-600">Computed teaching model with bounded inputs. Edit one input, predict again and inspect the state changes. Source highlighting illustrates the model; it is not an observed execution trace.</p>
  </div>;
}
