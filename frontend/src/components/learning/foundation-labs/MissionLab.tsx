import {useMemo,useState,type CSSProperties} from "react";
import {ArrowRight,RotateCcw,FlaskConical,Play} from "lucide-react";
import AnimationStage from "../../visual-primitives/AnimationStage";
import PacketTracer from "../../visual-primitives/PacketTracer";
import MathCanvas,{mathSceneIds} from "../../visual-primitives/MathCanvas";
import RelationalGrid,{relationalSceneIds} from "../../visual-primitives/RelationalGrid";
import SchedulerTrack,{schedulerSceneIds} from "../../visual-primitives/SchedulerTrack";
import ElasticContainer,{elasticSceneIds} from "../../visual-primitives/ElasticContainer";
import ArrayShiftScene,{arrayShiftSceneIds} from "../../visual-primitives/ArrayShiftScene";
import MemoryAllocationScene,{memoryAllocationSceneIds} from "../../visual-primitives/MemoryAllocationScene";
import QueryOperationScene,{queryOperationIds} from "../../visual-primitives/QueryOperationScene";
import NetworkProtocolScene,{networkSceneIds} from "../../visual-primitives/NetworkProtocolScene";
import AlgorithmTrackScene,{algorithmSceneIds} from "../../visual-primitives/AlgorithmTrackScene";
import DependencyScene,{dependencySceneIds} from "../../visual-primitives/DependencyScene";
import GitHistoryScene,{gitHistorySceneIds} from "../../visual-primitives/GitHistoryScene";
import ObjectReferenceScene,{objectReferenceIds} from "../../visual-primitives/ObjectReferenceScene";
import TransactionScene,{transactionSceneIds} from "../../visual-primitives/TransactionScene";
import MissionPicture from "../../visual-primitives/MissionPicture";
import {themeFor} from "./missionPictureModel";
import {buildTrace} from "./simulationTrace";
import {initialValues,updateControl,type Demo} from "./contracts";
import "./animatedTraceQuiz.css";
import "../../visual-primitives/missionPicture.css";
type Props={demo:Demo;domain:string};
/** Existing formative simulation only. Does not write completion, mastery or rewards. */
export default function MissionLab({demo,domain}:Props){
 const theme=themeFor(domain),[values,setValues]=useState(()=>initialValues(demo)),[index,setIndex]=useState(0),[mode,setMode]=useState<"teach"|"experiment">("teach"),[prediction,setPrediction]=useState(""),[committed,setCommitted]=useState(false),[speed,setSpeed]=useState(2),[settled,setSettled]=useState(true);
 const built=useMemo(()=>{try{return {trace:buildTrace(demo,values,"observe"),error:false}}catch{return {trace:[],error:true}}},[demo,values]);
 const trace=built.trace,last=Math.max(0,trace.length-1),step=Math.min(index,last),final=last>0?trace[last]?.frame.output:undefined,finished=step===last,locked=mode==="experiment"&&!committed;
 const reset=()=>{setSettled(true);setValues(initialValues(demo));setIndex(0);setMode("teach");setPrediction("");setCommitted(false)};
 const edit=(key:string,value:number)=>{setSettled(true);setIndex(0);setCommitted(false);setPrediction("");setValues(v=>updateControl(demo,v,key,value))};
 const experiment=()=>{setSettled(true);setMode("experiment");setIndex(0);setCommitted(false);setPrediction("")};
 const submit=()=>{setSettled(last===0);setCommitted(true);setIndex(Math.min(1,last))};
 if(built.error||!trace.length)return <section className="bc-aq" aria-label={demo.title}><p>This simulation is not available for this input. The existing lesson explanation remains the reference.</p><button type="button" onClick={reset}>Reset inputs</button></section>;
 return <section className="bc-aq bc-mission" aria-label={demo.title} style={{"--mission-accent":theme.accent,"--mission-surface":theme.surface} as CSSProperties}>
 <header className="bc-aq-head"><div><p className="bc-aq-eyebrow">{theme.name} · GUIDED MISSION</p><h3>{demo.title}</h3><p>{demo.purpose}</p></div><button className="bc-aq-quiet" type="button" onClick={reset}><RotateCcw size={16}/> Reset</button></header>
 <div className="bc-mission-map" aria-label="Mission phases"><span data-active={mode==="teach"}>1 · Learn</span><span data-active={mode==="experiment"&&!committed}>2 · Manipulate</span><span data-active={mode==="experiment"&&committed}>3 · Test your idea</span></div>
 <div className="bc-aq-meter"><span>Step {step+1} of {trace.length}</span><label>Speed <select aria-label="Motion speed" value={speed} onChange={e=>setSpeed(Number(e.target.value))}><option value={1}>1×</option><option value={2}>2×</option></select></label></div>
 <div className="bc-mission-steps" aria-label="Explored mission steps">{trace.map((s,i)=><span key={s.step} data-done={i<=step}>{i+1}</span>)}</div>
 {mode==="experiment"&&<div className="bc-mission-controls"><strong>Change the picture</strong><p className="text-sm">Adjust an input. The same deterministic model rebuilds the starting state.</p>{demo.controls.map(c=><label key={c.key}><span>{c.label}<input type="number" aria-label={c.label+" numeric value"} min={c.min} max={c.max} step={c.step??1} value={values[c.key]} onChange={e=>{if(e.target.value!=="")edit(c.key,Number(e.target.value))}}/></span><input type="range" aria-label={c.label} min={c.min} max={c.max} step={c.step??1} value={values[c.key]} onChange={e=>edit(c.key,Number(e.target.value))}/></label>)}</div>}
 <AnimationStage trace={trace} questionIndex={step} revealed={false} choice={null} kind="memory" speed={speed} onChoose={()=>{}} onReset={reset} observation onSettled={setSettled} renderScene={sample=>demo.id==="cn-ipv4-ttl"?<PacketTracer before={sample.before} after={sample.after} phase={sample.phase} hops={values.hops} initialTTL={values.ttl}/>:mathSceneIds.includes(demo.id)?<MathCanvas id={demo.id} values={values} before={sample.before} after={sample.after} phase={sample.phase}/>:relationalSceneIds.includes(demo.id)?<RelationalGrid id={demo.id} values={values} before={sample.before} after={sample.after} phase={sample.phase}/>:schedulerSceneIds.includes(demo.id)?<SchedulerTrack id={demo.id} values={values} before={sample.before} after={sample.after} phase={sample.phase}/>:elasticSceneIds.includes(demo.id)?<ElasticContainer before={sample.before} after={sample.after} phase={sample.phase}/>:arrayShiftSceneIds.includes(demo.id)?<ArrayShiftScene id={demo.id} before={sample.before} after={sample.after} phase={sample.phase}/>:memoryAllocationSceneIds.includes(demo.id)?<MemoryAllocationScene id={demo.id} values={values} before={sample.before} after={sample.after} phase={sample.phase}/>:queryOperationIds.includes(demo.id)?<QueryOperationScene id={demo.id} before={sample.before} after={sample.after} phase={sample.phase} initial={trace[0].frame}/>:networkSceneIds.includes(demo.id)?<NetworkProtocolScene id={demo.id} values={values} before={sample.before} after={sample.after} phase={sample.phase} initial={trace[0].frame}/>:algorithmSceneIds.includes(demo.id)?<AlgorithmTrackScene id={demo.id} values={values} before={sample.before} after={sample.after} phase={sample.phase} initial={trace[0].frame}/>:dependencySceneIds.includes(demo.id)?<DependencyScene before={sample.before} after={sample.after} phase={sample.phase} initial={trace[0].frame}/>:gitHistorySceneIds.includes(demo.id)?<GitHistoryScene id={demo.id} values={values} before={sample.before} after={sample.after} phase={sample.phase} initial={trace[0].frame}/>:objectReferenceIds.includes(demo.id)?<ObjectReferenceScene id={demo.id} values={values} before={sample.before} after={sample.after} phase={sample.phase} initial={trace[0].frame}/>:transactionSceneIds.includes(demo.id)?<TransactionScene id={demo.id} before={sample.before} after={sample.after} phase={sample.phase} history={trace.slice(0,Math.min(step+1,Math.floor(sample.position)+2)).map(s=>s.frame)}/>:<MissionPicture domain={domain} before={sample.before} after={sample.after} phase={sample.phase}/>}/>
 {locked&&<div className="bc-mission-controls">{final!==undefined?<><label htmlFor={"mission-pred-"+demo.id}>Predict the final output before running the experiment</label><input id={"mission-pred-"+demo.id} className="bc-mission-prediction" value={prediction} onChange={e=>setPrediction(e.target.value)} placeholder="Your prediction"/></>:<p>Try this changed input and inspect each state. This trace does not define a final answer.</p>}<button type="button" className="bc-mission-action" disabled={final!==undefined&&!prediction.trim()} onClick={submit}><Play size={16} className="inline mr-1"/> Run experiment</button></div>}
 {!locked&&!finished&&<button type="button" className="bc-mission-action" disabled={!settled} onClick={()=>{setSettled(false);setIndex(i=>Math.min(last,i+1))}}>Next mission step <ArrowRight size={16} className="inline ml-1"/></button>}
 {mode==="teach"&&finished&&<button type="button" className="bc-mission-action" disabled={!settled} onClick={experiment}><FlaskConical size={17} className="inline mr-1"/> Your turn: manipulate the picture</button>}
 {mode==="experiment"&&committed&&finished&&settled&&<div className="bc-mission-result" data-correct={final===undefined?undefined:prediction.trim()===final}><strong>{final===undefined?"Experiment explored":prediction.trim()===final?"Your prediction matches":"Compare your prediction with the result"}</strong>{final!==undefined&&<p className="mt-2">You predicted: {prediction}. Trace output: {final}.</p>}<p className="mt-2">{demo.trap}</p><button type="button" className="bc-aq-quiet mt-3" onClick={experiment}>Try another input</button></div>}
 <small>Guided practice only. Independent assessment and earned rewards remain separate.</small>
 </section>
}
