import {useEffect,useRef,useState,type KeyboardEvent,type ReactNode} from "react";
import {gsap} from "gsap";
import {Play,Pause,RotateCcw,ChevronLeft,ChevronRight} from "lucide-react";
import type {Demo,Prediction,Frame} from "./contracts";
import {sampleTrace,unlockedStep,clampPosition,ghostFor,type Snapshot} from "./simulationTrace";
import CodeSyncRibbon from "../../visual-primitives/CodeSyncRibbon";
import SemanticScene from "./SemanticScene";
type Props={onSettled?:(settled:boolean)=>void;observation?:boolean;renderScene?:(sample:ReturnType<typeof sampleTrace>)=>ReactNode;sourceCode?:Demo["sourceCode"];trace:readonly Snapshot[];questionIndex:number;revealed:boolean;choice:string|null;kind:NonNullable<Demo["quizScene"]>;speed:number;onChoose:(s:string)=>void;onReset:()=>void;spatial?:(cells:Frame["cells"],active?:string)=>ReactNode};
/** One clock for SVG, HUD, controls, and optional WebGL. No grading or reward writes. */
export default function SimulationStage({onSettled,observation=false,renderScene,sourceCode,trace,questionIndex,revealed,choice,kind,speed,onChoose,onReset,spatial}:Props){
 const max=unlockedStep(trace,questionIndex,observation?false:revealed),waiting=!observation&&!revealed&&questionIndex<trace.length-1;
 const [position,setPosition]=useState(questionIndex),[playing,setPlaying]=useState(false),[reduced,setReduced]=useState(()=>typeof window!=="undefined"&&!!window.matchMedia?.("(prefers-reduced-motion: reduce)").matches);
 const clock=useRef<gsap.core.Timeline|null>(null),positionRef=useRef(questionIndex);
 const write=(v:number)=>{positionRef.current=v;setPosition(v)};
 const halt=()=>{clock.current?.kill();clock.current=null;setPlaying(false)};
 const seek=(v:number)=>{halt();write(clampPosition(v,max))};
 function playFrom(from:number,to:number){
  halt();if(to<=from||reduced){write(to);return}
  const cursor={value:from};const tl=gsap.timeline({paused:true,onUpdate:()=>write(cursor.value),onComplete:()=>{write(to);setPlaying(false);clock.current=null}});
  tl.to(cursor,{value:to,duration:(to-from)*2.2,ease:"none"});clock.current=tl;tl.timeScale(speed);setPlaying(true);tl.play();
 }
 useEffect(()=>{
  const media=window.matchMedia?.("(prefers-reduced-motion: reduce)");if(!media)return;
  const change=()=>setReduced(media.matches);media.addEventListener?.("change",change);return()=>media.removeEventListener?.("change",change);
 },[]);
 useEffect(()=>{
  halt();if(observation){const start=Math.max(0,questionIndex-1);write(start);if(questionIndex>0)playFrom(start,max)}else{write(questionIndex);if(revealed)playFrom(questionIndex,max)}
  return()=>{clock.current?.kill();clock.current=null};
 },[trace,questionIndex,revealed,reduced,observation]);
 useEffect(()=>{clock.current?.timeScale(speed)},[speed]);
 const current=sampleTrace(trace,position,max,waiting);
 useEffect(()=>{onSettled?.(Math.abs(position-max)<.001)},[position,max,onSettled]);
 const atQuestion=waiting&&Math.abs(current.position-questionIndex)<.00001;
 const pending:Prediction|undefined=atQuestion?trace[questionIndex+1]?.frame.prediction:undefined;
 const comparing=!observation&&revealed&&current.current.step===questionIndex+1;
 const ghost=ghostFor(trace[questionIndex+1]?.frame.prediction,choice,comparing);
 function toggle(){if(reduced){seek(max);return}if(playing){clock.current?.pause();setPlaying(false);return}
  if(clock.current){clock.current.play();setPlaying(true);return}
  playFrom(positionRef.current>=max?Math.max(0,max-1):positionRef.current,max);
 }
 function keyboard(e:KeyboardEvent<HTMLElement>){
  if(e.altKey||e.ctrlKey||e.metaKey||e.shiftKey||e.repeat)return;
  const target=e.target as HTMLElement;
  if(target.closest("input,textarea,select,button,[contenteditable=true],[role=button]"))return;
  if(e.key===" "){e.preventDefault();if(max>0)toggle()}
  else if(e.key==="ArrowLeft"){e.preventDefault();seek(Math.ceil(positionRef.current)-1)}
  else if(e.key==="ArrowRight"){e.preventDefault();seek(Math.floor(positionRef.current)+1)}
  else if(e.key.toLowerCase()==="r"){e.preventDefault();onReset()}
 }
 return <section className="bc-aq-simulation" tabIndex={0} aria-label="Simulation stage" onKeyDown={keyboard}>
 <div className="bc-aq-stage-top"><span>State {current.current.step+1} / {trace.length}</span><strong>{current.current.instruction}</strong><span>{atQuestion?"Awaiting prediction":playing?"Executing":"Review"}</span></div>
 {renderScene?renderScene(current):<SemanticScene kind={kind} before={current.before} after={current.after} prediction={current.prediction} phase={current.phase} pending={pending} choice={choice} onChoose={onChoose} ghost={ghost}/>}
 {observation&&<aside className="bc-mission-coach" aria-label="Current step explanation"><span className="bc-mission-coach-mark" aria-hidden="true">D</span><div><strong>DOOM · {current.current.instruction}</strong><p>{current.current.frame.narration}</p></div></aside>}
 {sourceCode&&current.before.codeState&&current.after.codeState&&<CodeSyncRibbon lines={sourceCode.lines} language={sourceCode.language} before={current.before.codeState} after={current.after.codeState} phase={current.phase} committed={current.phase>=.85}/>}
 <div className="bc-aq-watch" aria-label="Variable watchers">{current.current.watch.map((c,i)=><div key={c.label+":"+i}><small>{c.label}</small><strong>{c.value}</strong></div>)}</div>
 {ghost&&<div className="bc-aq-ghost" role="status"><span><small>Your prediction</small><strong>{ghost.choice}</strong></span><span><small>Actual answer</small><strong>{ghost.actual}</strong></span></div>}
 <div className="bc-aq-playback">
 <button type="button" className="bc-aq-quiet" aria-label="Previous state" disabled={current.position<=0} onClick={()=>seek(Math.ceil(positionRef.current)-1)}><ChevronLeft size={18}/></button>
 <button type="button" className="bc-aq-quiet" disabled={max===0} onClick={toggle}>{playing?<Pause size={15}/>:<Play size={15}/>} {playing?"Pause":"Play"}</button>
 <button type="button" className="bc-aq-quiet" aria-label="Next revealed state" disabled={current.position>=max} onClick={()=>seek(Math.floor(positionRef.current)+1)}><ChevronRight size={18}/></button>
 <button type="button" className="bc-aq-quiet" disabled={max===0} onClick={()=>playFrom(Math.max(0,max-1),max)}><RotateCcw size={15}/> Replay</button>
 <label>Execution timeline<input aria-label="Execution timeline" type="range" min="0" max={Math.max(1,max)} step={reduced?1:.01} disabled={max===0} value={current.position} onChange={e=>seek(Number(e.target.value))}/></label>
 </div>
 <div className="bc-aq-step-jumps" aria-label="Jump to revealed state">{trace.map((s,i)=><button key={s.step} type="button" disabled={i>max} aria-current={current.current.step===i?"step":undefined} onClick={()=>seek(i)} aria-label={"State "+(i+1)}>{i+1}</button>)}</div>
 <small>Focus this stage: Space plays/pauses · ←/→ review revealed states · R resets. {observation?" Use the mission controls to unlock the next step.":" Future states unlock only after a prediction."}</small>
 {spatial?.(current.current.frame.cells,current.phase>=.85?current.prediction?.target:undefined)}
 <details className="bc-aq-inputs"><summary>Revealed instruction history</summary><ol className="bc-aq-instructions">{trace.slice(0,max+1).map(s=><li key={s.step} data-active={current.current.step===s.step}><button type="button" onClick={()=>seek(s.step)} aria-current={current.current.step===s.step?"step":undefined}>{s.step+1}. {s.instruction}</button></li>)}</ol></details>
 </section>
}
