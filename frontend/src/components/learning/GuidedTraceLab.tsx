import {useId,useState} from 'react';
import {ArrowRight,CheckCircle2,RotateCcw} from 'lucide-react';
import './guidedTraceLab.css';
import VisualState from './VisualState';
import SnapshotChanges from './SnapshotChanges';
import {validGuidedLab,changedCells} from '../../utils/learningTimeline.mjs';
type Cell={label:string;value:string};
type Step={state:Cell[];prompt:string;options:string[];correct_index:number;explanation:string;next_state:Cell[]};
export type TraceLab={version:'guided-trace-v1';title:string;goal:string;scenarios:{label:string;setup:string;steps:Step[]}[]};
export default function GuidedTraceLab({lab}:{lab:TraceLab}){
 if(!validGuidedLab(lab))return <p role="status">This guided experiment is unavailable.</p>;
 return <GuidedTraceContent key={JSON.stringify(lab)} lab={lab}/>;
}
function GuidedTraceContent({lab}:{lab:TraceLab}){
 const radioGroup=useId();
 const [scenario,setScenario]=useState(0),[index,setIndex]=useState(0),[choice,setChoice]=useState<number|null>(null),[revealed,setRevealed]=useState(false);
 const active=lab.scenarios[scenario],step=active.steps[index],last=index===active.steps.length-1;
 function reset(s:number){setScenario(s);setIndex(0);setChoice(null);setRevealed(false)}
 function next(){if(last){reset(scenario);return}setIndex(i=>i+1);setChoice(null);setRevealed(false)}
 const cells=revealed?step.next_state:step.state;
 return <section className="bc-trace-lab" aria-label={lab.title}>
  <header><p className="bc-trace-eyebrow">CRESNEL · {lab.scenarios.length===1?"WORKED CASE":"GUIDED EXPERIMENT"}</p><h4>{lab.title}</h4><p>{lab.goal}</p></header>
  {lab.scenarios.length>1&&<div className="bc-trace-scenarios" role="group" aria-label="Choose a scenario">{lab.scenarios.map((s,i)=><button type="button" key={s.label} aria-pressed={i===scenario} onClick={()=>reset(i)}>{s.label}</button>)}</div>}
  <p className="bc-trace-setup">{active.setup}</p>
  <div className="bc-trace-meter"><span>Prediction {index+1} of {active.steps.length}</span><button type="button" onClick={()=>reset(scenario)}><RotateCcw size={14}/> Reset</button></div>
  <div className="bc-trace-progress" aria-hidden="true">{active.steps.map((_,i)=><span key={i} data-active={i<=index}/>)}</div>
  <VisualState cells={revealed?changedCells(step.state,cells):cells} layout="relation" label={revealed?"Resulting illustrative state":"Current illustrative state"}/>
  <fieldset disabled={revealed}><legend>{step.prompt}</legend><div className="bc-trace-choices">{step.options.map((o,i)=><label key={i} data-selected={choice===i} data-correct={revealed&&i===step.correct_index}><input type="radio" name={radioGroup} checked={choice===i} onChange={()=>setChoice(i)}/><span>{o}</span>{revealed&&i===step.correct_index&&<CheckCircle2 size={16}/>}</label>)}</div></fieldset>
  {revealed&&<SnapshotChanges before={step.state} after={step.next_state}/>}
  {revealed?<div className="bc-trace-feedback" role="status"><strong>{choice===step.correct_index?'Prediction matched':'Compare your prediction with the actual state'}</strong><p>Correct: {step.options[step.correct_index]}</p><p>{step.explanation}</p></div>:null}
  <button className="bc-trace-action" type="button" disabled={choice===null&&!revealed} onClick={()=>revealed?next():setRevealed(true)}>{revealed?(last?'Replay experiment':'Next state'):'Reveal what happens'}<ArrowRight size={16}/></button>
  {revealed&&last&&<p className="bc-trace-note">{lab.scenarios.length>1?"Try another scenario or continue to the next activity.":"Replay this worked case, then try a fresh question independently."}</p>}
  <p className="bc-trace-note">Exploration only. Your predictions here do not award XP, mastery or independent assessment credit.</p>
 </section>
}
