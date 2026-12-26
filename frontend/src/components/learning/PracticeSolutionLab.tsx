import {useState} from "react";
import type {PracticeLab} from "../../services/api/releasedPractice";
import VisualReplay from "./VisualReplay";
export default function PracticeSolutionLab({lab}:{lab:PracticeLab}){
  return <section className="space-y-3" aria-label="Solution state practice">
    <h3 className="font-semibold">{lab.title}</h3><p className="text-sm">{lab.goal}</p>
    {lab.scenarios.map(s=><Scenario key={s.label} scenario={s}/>)}
  </section>;
}
function Scenario({scenario}:{scenario:PracticeLab["scenarios"][number]}){
  const [index,setIndex]=useState(0),[choice,setChoice]=useState<number|null>(null),[checked,setChecked]=useState(false);
  const step=scenario.steps[index];
  if (!step) return null;
  return <section className="space-y-3 rounded-xl border border-slate-200 p-3">
    <h4 className="font-semibold">{scenario.label}</h4><p className="text-sm">{scenario.setup}</p>
    <VisualReplay title="Inspect current state" frames={[{layout:"array",cells:step.state,caption:"State before this step"}]}/>
    <p className="font-medium">{step.prompt}</p>
    <div role="group" aria-label="Predict next state" className="grid gap-2">{step.options.map((o,i)=>
      <button type="button" key={i} aria-pressed={choice===i} disabled={checked}
        className="rounded-lg border p-2 text-left aria-pressed:border-teal-700 aria-pressed:bg-teal-50"
        onClick={()=>setChoice(i)}>{o}</button>)}</div>
    {!checked?<button type="button" disabled={choice===null} className="rounded border px-3 py-2 disabled:opacity-50" onClick={()=>setChecked(true)}>Check prediction</button>:
      <><p role="status" className="text-sm">{choice===step.correct_index?"Correct. ":"Review the transition. "}{step.explanation}</p>
       <VisualReplay title="Next state" frames={[{layout:"array",cells:step.next_state,caption:"Authored state after this step"}]}/>
       {index+1<scenario.steps.length&&<button type="button" className="rounded border px-3 py-2" onClick={()=>{setIndex(i=>i+1);setChoice(null);setChecked(false);}}>Next step</button>}</>}
  </section>;
}
