import {useId,useMemo,useState,lazy,Suspense} from "react";
import {motion,useReducedMotion} from "framer-motion";
import SemanticScene from "./SemanticScene";
import {ArrowRight,CheckCircle2,RotateCcw,Lightbulb,Box as BoxIcon} from "lucide-react";
import {type Demo,initialValues,updateControl} from "./contracts";
import "./animatedTraceQuiz.css";
const SpatialMemory=lazy(()=>import("./SpatialMemory"));
const semanticLabel={write:"Write into memory",copy:"Copy a value",calculate:"Compute then write",branch:"Choose a path",visit:"Visit next item",skip:"Skip this action",stop:"Stop execution"};
export default function AnimatedTraceQuiz({demo}:{demo:Demo}){
 const id=useId(),[values,setValues]=useState(()=>initialValues(demo)),[index,setIndex]=useState(0),[choice,setChoice]=useState<string|null>(null),[revealed,setRevealed]=useState(false),[hint,setHint]=useState(false),[spatial,setSpatial]=useState(false),[speed,setSpeed]=useState(2);
 const frames=useMemo(()=>demo.trace(values),[demo,values]);const before=frames[index],next=frames[index+1],prediction=next?.prediction,visible=revealed&&next?next:before;
 const reduced=useReducedMotion();
 const reset=()=>{setIndex(0);setChoice(null);setRevealed(false);setHint(false)};
 function advance(){setIndex(i=>Math.min(i+1,frames.length-1));setChoice(null);setRevealed(false);setHint(false)}
 if(!before||!visible)return null;
 const last=!next,correct=choice===prediction?.correct;
 return <section className="bc-aq" aria-label={demo.title}>
  <header className="bc-aq-head"><div><p className="bc-aq-eyebrow">INTERACTIVE MISSION</p><h3>{demo.title}</h3><p>{demo.purpose}</p></div><button type="button" className="bc-aq-quiet" onClick={()=>{reset();setValues(initialValues(demo))}}><RotateCcw size={16}/> Reset</button></header>
  <div className="bc-aq-meter"><span>Prediction {Math.min(index+1,frames.length-1)} of {frames.length-1}</span><label className="flex items-center gap-2">Motion speed <select aria-label="Motion speed" value={speed} onChange={e=>setSpeed(Number(e.target.value))} className="rounded border bg-white px-2 py-1"><option value={1}>1×</option><option value={2}>2×</option></select></label><span>{last?"Complete":revealed?"Observe":"Predict"}</span></div><progress aria-label="Predictions explored" max={Math.max(1,frames.length-1)} value={index+(revealed?1:0)}/>
  <div className={"bc-aq-stage bc-aq-"+demo.quizScene}>
    <div className="bc-aq-command"><span>{revealed&&prediction?semanticLabel[prediction.operation]:last?"Result":"Predict the next state"}</span><code>{revealed||last?visible.title:next&&/^(Inspect |Read |Check |Compare |Visit index |Print receipt |total = |x = |Row |marks >= |balance >= |range\(|Test i < )/.test(next.title)?next.title:demo.quizScene==="memory"?next?.title:before.title}</code></div>
    {demo.quizScene&&<SemanticScene key={index+":"+String(revealed)} kind={demo.quizScene} before={before} after={next} revealed={revealed} speed={speed}/>}
    <details className="bc-aq-inputs"><summary>Inspect exact state as text</summary><div className="bc-aq-cells" aria-label={revealed?"State after execution":"Current state"}>{visible.cells.map(cell=><div className="bc-aq-cell" key={cell.label}><small>{cell.label}</small><strong>{cell.value}</strong></div>)}</div></details>
  </div>
  {demo.quizScene==="track"&&<p className="text-xs text-slate-600">✓ means inspected, not necessarily printed or accepted.</p>}
  {!last&&!revealed&&<p className="bc-aq-note">{before.narration}</p>}
  {!last&&prediction&&<fieldset disabled={revealed} className="bc-aq-predict"><legend>{prediction.prompt}</legend><div className="bc-aq-options">{prediction.choices.map(value=><motion.label key={value} whileTap={reduced||revealed?undefined:{scale:.97}} animate={{scale:revealed&&value===prediction.correct&&!reduced?1.025:1}} transition={{type:"spring",stiffness:320,damping:24}} data-selected={choice===value} data-correct={revealed&&value===prediction.correct}><input type="radio" name={id} checked={choice===value} onChange={()=>setChoice(value)}/><span>{value}</span>{revealed&&value===prediction.correct&&<CheckCircle2 size={18}/>}</motion.label>)}</div></fieldset>}
  {!last&&!revealed&&prediction&&<><button type="button" className="bc-aq-quiet" onClick={()=>setHint(v=>!v)}><Lightbulb size={16}/> {hint?"Hide clue":"Need a clue?"}</button>{hint&&<p className="bc-aq-note">{prediction.misconception}</p>}<button type="button" className="bc-aq-primary" disabled={choice===null} onClick={()=>setRevealed(true)}>Run this instruction <ArrowRight size={16}/></button></>}
  {revealed&&prediction&&<div className="bc-aq-feedback" role="status"><strong>{correct?"Prediction matched":"Compare with the actual result"}</strong>{!correct&&<p>{prediction.misconception}</p>}<p>{prediction.why}</p><button type="button" className="bc-aq-primary" onClick={advance}>{index+1===frames.length-1?"See result":"Next prediction"} <ArrowRight size={16}/></button></div>}
  {last&&<div className="bc-aq-feedback" role="status"><strong>Mission explored · result: {visible.output??"see state"}</strong><p>{demo.trap}</p><p>Change a starting value and predict a new run. This is practice, not independent mastery.</p><button type="button" className="bc-aq-primary" onClick={reset}>Replay this case</button></div>}
  <details className="bc-aq-inputs"><summary>Change the inputs</summary>{demo.controls.map(c=><label key={c.key}>{c.label}: <strong>{values[c.key]}</strong><input type="range" min={c.min} max={c.max} step={c.step??1} value={values[c.key]} onChange={e=>{reset();setValues(v=>updateControl(demo,v,c.key,Number(e.target.value)))}}/></label>)}</details>
  {demo.quizScene==="memory"&&<><button type="button" className="bc-aq-quiet" aria-expanded={spatial} onClick={()=>setSpatial(v=>!v)}><BoxIcon size={16}/>{spatial?"Hide":"Show"} 3D memory model</button>{spatial&&<Suspense fallback={<p role="status">Loading optional 3D model…</p>}><SpatialMemory cells={visible.cells} active={revealed?prediction?.target:undefined}/></Suspense>}</>}
  <small>Guided quiz · no XP, mastery or independent evidence awarded.</small>
 </section>
}
