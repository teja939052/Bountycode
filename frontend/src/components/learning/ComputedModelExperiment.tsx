import {useCallback,useEffect,useId,useState} from "react";
import {runLab} from "../bc2/content_enrichment_v2/engines.mjs";
import type {PracticeFrame,VisualGraphic} from "../../services/api/releasedPractice";
import VisualReplay from "./VisualReplay";
import {displayPrediction,predictionMatches,projectPrediction,validWindowPrediction,type PredictionValue} from "./modelPrediction";
import {toTeachingFrames,type TeachingCapabilityProfile} from "./teachingCapabilityRegistry";
import {defaultExperimentCursor,experimentSignature,readExperimentDraft,sameInputs,writeExperimentDraft,type ExperimentCursor} from "./experimentDraft";

type ModelResult = {
  frames:{title:string;detail:string;source_line?:number;visual?:VisualGraphic;cells:{label:string;value:string;active?:boolean}[];board?:{
    rows:string[][];active?:[number,number];path?:[number,number][];selected?:[number,number][];
  };headers?:string[];rows?:unknown[][];rowIds?:string[];stage?:string;graph?:{n:number;edges:[number,number][];active:number;visited:number[];directed?:boolean};coordinate?:{x:number;y:number}}[];
  result:unknown;
  rows?:unknown;
  source?:string;
};
type RunSnapshot = {inputs:Record<string,string>;result:PredictionValue;frames:ModelResult["frames"];signature:string};

export function firstChangedState(before:ModelResult["frames"],after:ModelResult["frames"]) {
  for(let index=0;index<Math.max(before.length,after.length);index++) {
    const left=before[index],right=after[index];
    if(!left||!right||left.title!==right.title) return {index,label:"Recorded step",before:left?.title??"No step",after:right?.title??"No step"};
    const labels=new Set([...left.cells.map(cell=>cell.label),...right.cells.map(cell=>cell.label)]);
    for(const label of labels) {
      const previous=left.cells.find(cell=>cell.label===label)?.value;
      const current=right.cells.find(cell=>cell.label===label)?.value;
      if(previous!==current)return {index,label,before:previous??"Not present",after:current??"Not present"};
      const wasActive=left.cells.find(cell=>cell.label===label)?.active===true;
      const isActive=right.cells.find(cell=>cell.label===label)?.active===true;
      if(wasActive!==isActive)return {index,label:`${label} active state`,before:wasActive?"Active":"Inactive",after:isActive?"Active":"Inactive"};
    }
    for(const [label,key] of [["Table rows","rows"],["Board","board"],["Graph","graph"],["Coordinates","coordinate"],["Visual","visual"]] as const){
      if(JSON.stringify(left[key])!==JSON.stringify(right[key]))return {index,label,before:JSON.stringify(left[key]??null),after:JSON.stringify(right[key]??null)};
    }
  }
  return null;
}
function buildSnapshot(profile:TeachingCapabilityProfile,inputs:Record<string,string>){
  const model=runLab(profile.engine,inputs) as ModelResult;
  const result=projectPrediction(model,profile.predictionProjection);
  const snapshot:RunSnapshot={inputs:{...inputs},result,frames:model.frames,signature:experimentSignature([model.frames,model.source,result])};
  return {model,snapshot};
}
function savedSignature(last:RunSnapshot|null,comparison:RunSnapshot|null){
  return last?experimentSignature([last.signature,comparison?.signature??null]):null;
}
function validPrediction(profile:TeachingCapabilityProfile,inputs:Record<string,string>,prediction:string){
  return profile.predictionFormat==="window-integer"?validWindowPrediction(prediction,inputs.output):!!prediction.trim();
}
function restore(profile:TeachingCapabilityProfile,draftKey?:string){
  const defaults={inputs:Object.fromEntries(profile.fields.map(field=>[field.key,field.initial])),prediction:"",run:null as ModelResult|null,lastRun:null as RunSnapshot|null,comparison:null as RunSnapshot|null,cursor:defaultExperimentCursor,restored:false};
  const draft=readExperimentDraft(draftKey,profile);
  if(!draft)return defaults;
  const edited={...defaults,inputs:draft.inputs,prediction:draft.prediction,restored:true};
  try{
    if(!draft.lastInputs)return edited;
    const last=buildSnapshot(profile,draft.lastInputs);
    const comparison=draft.comparisonInputs?buildSnapshot(profile,draft.comparisonInputs).snapshot:null;
    if(draft.signature!==savedSignature(last.snapshot,comparison))return edited;
    const revealed=draft.revealed&&sameInputs(draft.inputs,draft.lastInputs,profile)&&validPrediction(profile,draft.inputs,draft.prediction);
    return {...edited,lastRun:last.snapshot,comparison,run:revealed?last.model:null,
      cursor:revealed&&draft.cursor.index<last.model.frames.length?draft.cursor:defaultExperimentCursor};
  }catch{return edited;}
}
export default function ComputedModelExperiment({profile,draftKey,onPredictionCommitChange}:{profile:TeachingCapabilityProfile;draftKey?:string;onPredictionCommitChange?:(committed:boolean)=>void}) {
  const id=useId();
  const initial=()=>Object.fromEntries(profile.fields.map(field=>[field.key,field.initial]));
  const windowGuide:Record<string,{heading:string;body:string}>={
    minimumFixedWindow:{heading:"Keep width; change comparison",body:"Remove the outgoing value and add the incoming value. A strict minimum comparison keeps the earliest equal window; an inclusive comparison keeps the latest."},
    oddWindowCounts:{heading:"Count odd values, not their sum",body:"Each odd input contributes one. Restore the count budget and count every valid suffix; subtract adjacent at-most counts to isolate exactly k."},
    requiredSymbolsWindow:{heading:"The oldest last position controls the starts",body:"A start must be at or before each required symbol's last position. Once all symbols appear, the smallest last position determines the number of valid starts."},
    binaryFlipWindow:{heading:"A zero is one required change",body:"The window can become all ones if its zero count is within the budget. Preserve the earliest maximum-length range, then recover the exact zero indices."},
    fixedWindowBounds:{heading:"Start and end",body:"A window [start, end) includes its start but excludes its end. Zero-length windows are excluded here."},
    fixedWindow:{heading:"A fixed-width range",body:"Keep the width constant. Remove the outgoing value, then add the incoming value."},
    shortestPositiveWindow:{heading:"Shrink while feasible",body:"After the sum reaches the target, record the range before removing its left value. This model requires positive values."},
    variableWindow:{heading:"A flexible range",body:"Expand right; when the sum exceeds the limit, shrink left. This rule requires nonnegative values."},
    longestUniqueWindow:{heading:"Remember last positions",body:"Move the left boundary past a repeated value only when needed; never move it backwards."},
    replacementBudgetWindow:{heading:"Count the changes",body:"Range length minus the largest symbol frequency is the number of replacements required."},
    windowAverageThreshold:{heading:"Compare exact ratios",body:"For positive q, average ≥ p/q exactly when q × sum ≥ p × window length; no rounding is needed."},
    windowMax:{heading:"Keep useful candidates",body:"Expire indices outside the range; remove smaller or equal candidates from the back. The front holds the maximum."},
    frequencyWindow:{heading:"A moving frequency table",body:"Track only values in the active range. A key disappears when its count becomes zero."},
    atMostDistinct:{heading:"Count valid suffixes",body:"Shrink until the distinct count fits. Each suffix ending at the right boundary adds one subarray."},
    exactDistinct:{heading:"Exactly by subtraction",body:"Count at most k distinct values, then subtract the count with at most k−1."},
    signedWindowComparison:{heading:"Test the assumption",body:"Compare the shrinking rule with exhaustive search; negative values can make a discarded start useful again."},
  };
  const guide=windowGuide[profile.engine];
  const [saved]=useState(()=>restore(profile,draftKey));
  const [inputs,setInputs]=useState(saved.inputs);
  const [prediction,setPrediction]=useState(saved.prediction);
  const [run,setRun]=useState<ModelResult|null>(saved.run);
  const [error,setError]=useState("");
  const [lastRun,setLastRun]=useState<RunSnapshot|null>(saved.lastRun);
  const [comparison,setComparison]=useState<RunSnapshot|null>(saved.comparison);
  const [cursor,setCursor]=useState<ExperimentCursor>(saved.cursor);
  const [generation,setGeneration]=useState(0);
  const [draftSaved,setDraftSaved]=useState(false);
  const updateCursor=useCallback((next:ExperimentCursor)=>setCursor(old=>old.index===next.index&&old.speed===next.speed?old:next),[]);
  const result=run&&lastRun?displayPrediction(lastRun.result):"";
  const matches=run&&lastRun?predictionMatches(prediction,lastRun.result):false;
  useEffect(()=>{
    if(!draftKey)return;
    setDraftSaved(writeExperimentDraft(draftKey,profile,{inputs,prediction,lastInputs:lastRun?.inputs??null,
      comparisonInputs:comparison?.inputs??null,revealed:!!run,signature:savedSignature(lastRun,comparison),cursor}));
  },[draftKey,profile,inputs,prediction,lastRun,comparison,run,cursor]);
  useEffect(()=>{onPredictionCommitChange?.(!!run)},[onPredictionCommitChange,run]);
  function clear(){setRun(null);setError("");setCursor(defaultExperimentCursor);onPredictionCommitChange?.(false)}
  function execute(){
    if(!prediction.trim())return;
    clear();
    if(!validPrediction(profile,inputs,prediction)){
      setError(inputs.output==="start-and-sum"?"Predict two whole numbers: index, sum.":"Predict one whole-number sum using the selected output contract.");
      return;
    }
    try {
      const next=buildSnapshot(profile,inputs);
      setComparison(lastRun&&!sameInputs(lastRun.inputs,inputs,profile) ? lastRun : null);
      setLastRun(next.snapshot);
      setRun(next.model);
      setGeneration(value=>value+1);
    }
    catch(reason){setError(reason instanceof Error?reason.message:"Unable to build this trace.")}
  }
  const changes=comparison?profile.fields.filter(field=>comparison.inputs[field.key]!==inputs[field.key]):[];
  const divergence=comparison&&run&&changes.length?firstChangedState(comparison.frames,run.frames):null;
  const frames:PracticeFrame[]=run?toTeachingFrames(run.frames.map(frame=>({
    ...frame,...(frame.board?{visual:{kind:"board",label:profile.title,...frame.board} as const}:{})
  })),profile.title,guide?"array":"relation"):[];
  return <div className="space-y-4">
    {guide&&<aside aria-label="Window strategy" className="rounded-xl border border-[#b9cce2] bg-[#eef5fc] p-4 text-[#1f3654]"><p className="text-xs font-semibold uppercase tracking-wider">Window strategy</p><h4 className="mt-1 font-semibold">{guide.heading}</h4><p className="mt-1 text-sm leading-relaxed">{guide.body}</p></aside>}
    <form className="space-y-4" onSubmit={event=>{event.preventDefault();execute()}}>
      <div className="grid gap-4 sm:grid-cols-2">
      {profile.fields.map(field=><label className="block text-sm font-medium" key={field.key}>
        <span id={id+"-"+field.key+"-label"}>{field.label}</span><input className="mt-1 block w-full rounded-lg border bg-white p-3 font-mono"
          aria-labelledby={id+"-"+field.key+"-label"} aria-describedby={id+"-"+field.key} value={inputs[field.key]} maxLength={256}
          onChange={event=>{setInputs(old=>({...old,[field.key]:event.target.value}));clear();setPrediction("")}}/>
        <span className="mt-1 block text-xs font-normal text-slate-600" id={id+"-"+field.key}>{field.help}</span>
      </label>)}
      </div>
      <label className="block text-sm font-medium">{profile.predictionLabel??"Predict the number of solutions"}
        <input type={profile.resultLabel?"text":"number"} required maxLength={256} min={profile.resultLabel?undefined:0} step={1} value={prediction} className="mt-1 block w-full rounded-lg border bg-white p-3"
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
      {divergence&&<div className="mt-3 border-t border-slate-200 pt-3" aria-label="First changed recorded state">
        <h5 className="font-semibold">First changed recorded state · Step {divergence.index+1}</h5>
        <p className="mt-1 text-slate-600">{divergence.label}</p>
        <div className="mt-1 grid gap-2 sm:grid-cols-2">
          <div className="rounded-md bg-slate-100 p-2"><span className="block text-xs text-slate-600">Previous</span><span className="break-all font-mono">{divergence.before}</span></div>
          <div className="rounded-md bg-emerald-50 p-2"><span className="block text-xs text-emerald-900">Current</span><span className="break-all font-mono">{divergence.after}</span></div>
        </div>
        <p className="mt-2 text-xs text-slate-600">Recorded model steps are compared in order; different paths can contain different steps.</p>
      </div>}
    </section>}<VisualReplay key={generation} title={profile.title} frames={frames} source={run.source} resume={cursor} onCursorChange={updateCursor}/></>}
    {draftKey&&<p className="text-xs text-slate-600">{draftSaved?(saved.restored?"Exploration draft restored in this browser tab.":"Exploration draft kept in this browser tab."):"Browser-tab draft unavailable."} This is not synchronized progress or assessment evidence.</p>}
    <p className="text-xs text-slate-600">Computed teaching model with bounded inputs. Edit one input, predict again and inspect the state changes. Source highlighting illustrates the model; it is not an observed execution trace.</p>
  </div>;
}
