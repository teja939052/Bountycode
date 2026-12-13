import { useEffect, useLayoutEffect, useMemo, useRef, useState, useId } from "react";
import gsap from "gsap";
import {transferTask, TRANSFER_TASKS} from "./ctTransfer";
import LessonLearningHandoff from "../LessonLearningHandoff";
import { initialControls, matchingConcepts, type Concept, type Controls, type Frame, type Node } from "./ctModel";

const ink: Record<Node["kind"],string> = {source:"#2563eb",process:"#7c3aed",decision:"#b45309",result:"#047857",discard:"#64748b"};
const fill: Record<Node["kind"],string> = {source:"#eff6ff",process:"#f5f3ff",decision:"#fffbeb",result:"#ecfdf5",discard:"#f1f5f9"};
const btn = "min-h-11 rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm font-medium text-slate-800 disabled:opacity-40";
const primary = "min-h-11 rounded-lg bg-emerald-800 px-4 py-2 text-sm font-semibold text-white disabled:opacity-40";
function pathBetween(a:Node,b:Node){
 const dx=b.x-a.x,dy=b.y-a.y,len=Math.hypot(dx,dy);
 if(len<1)return "";
 const ux=dx/len,uy=dy/len,r=Math.min(22,len/4);
 const x1=a.x+ux*r,y1=a.y+uy*r,x2=b.x-ux*r,y2=b.y-uy*r;
 return `M ${x1} ${y1} C ${x1+(x2-x1)*.55} ${y1}, ${x2-(x2-x1)*.55} ${y2}, ${x2} ${y2}`;
}
export function TraceScene({frame,speed,replay,paused}:{frame:Frame;speed:number;replay:number;paused:boolean}){
 const marker=useId().replace(/:/g,"");
 const active=frame.nodes.find(n=>n.id===frame.active);
 const from=frame.nodes.find(n=>n.id===frame.from);
 const d=active&&from?pathBetween(from,active):"";
 const path=useRef<SVGPathElement>(null);
 const token=useRef<SVGGElement>(null);
 const tl=useRef<gsap.core.Timeline|null>(null);
 useLayoutEffect(()=>{
  const el=token.current,curve=path.current;
  if(!el||!active)return;
  const reduced=window.matchMedia?.("(prefers-reduced-motion: reduce)")?.matches??false;
  if(reduced||!curve||!d||typeof curve.getTotalLength!=="function"){gsap.set(el,{x:active.x,y:active.y-25,opacity:1});return;}
  const length=curve.getTotalLength();
  if(!length){gsap.set(el,{x:active.x,y:active.y-25,opacity:1});return;}
  const progress={value:0};
  const draw=()=>{const p=curve.getPointAtLength(length*progress.value);gsap.set(el,{x:p.x,y:p.y,opacity:1});};
  draw();
  const t=gsap.timeline({paused:true});
  t.to(progress,{value:1,duration:1.05,ease:"power2.inOut",onUpdate:draw}).to(el,{opacity:0,duration:.22});
  tl.current=t;t.play();
  return()=>{t.kill();tl.current=null;};
 },[frame,d,active,replay]);
 useLayoutEffect(()=>{tl.current?.timeScale(speed);},[speed,frame,replay]);
 useLayoutEffect(()=>{tl.current?.paused(paused);},[paused,frame,replay]);
 return <svg viewBox="0 0 360 280" className="w-full max-h-[440px]" role="img" aria-label={frame.nodes.map(n=>n.label+": "+n.value).join("; ")}>
  <defs><marker id={marker} markerWidth="7" markerHeight="7" refX="6" refY="3.5" orient="auto"><path d="M0 0L7 3.5L0 7" stroke="#94a3b8" strokeWidth="1" fill="none"/></marker></defs>
  {frame.edges.map(([a,b])=>{const start=frame.nodes.find(n=>n.id===a),end=frame.nodes.find(n=>n.id===b);if(!start||!end)return null;const p=pathBetween(start,end);return p?<path key={a+":"+b} d={p} fill="none" stroke={b===frame.active?"#059669":"#cbd5e1"} strokeWidth={b===frame.active?1.8:1.15} markerEnd={`url(#${marker})`} strokeLinecap="round"/>:null;})}
  {d&&<path ref={path} d={d} fill="none" stroke="#059669" strokeWidth="1.5" strokeLinecap="round"/>}
  {frame.nodes.map(n=><g key={n.id} transform={`translate(${n.x},${n.y})`} opacity={n.kind==="discard"?.48:1}>
    {n.id===frame.active&&<circle r="29" fill={ink[n.kind]} opacity=".08"/>}
    {n.id.startsWith("p")&&/^Plant /.test(n.label)?<g><path d="M-12 4L-9 21H9L12 4Z" fill="#e7c6a1" stroke="#a16207" strokeWidth="1"/><path d="M0 4V-18 M0-4Q-22-17-15-24Q-3-23 0-4 M0-10Q18-27 21-19Q16-7 0-10" stroke={n.kind==="result"?"#059669":"#9a7a3d"} strokeWidth="1.5" fill={n.kind==="result"?"#a7f3d0":"#fef3c7"}/>{n.kind==="result"&&<path d="M18-28Q26-15 18-12Q10-15 18-28" fill="#38bdf8"/>}</g>:n.kind==="decision"?<path d="M0-23 27 0 0 23-27 0Z" fill={fill[n.kind]} stroke={ink[n.kind]} strokeWidth="1.3"/>:<circle r="23" fill={fill[n.kind]} stroke={ink[n.kind]} strokeWidth={n.id===frame.active?1.8:1.2}/>}
    {!/^Plant /.test(n.label)&&<text y="4" textAnchor="middle" fontSize={n.value.length>9?"9":"11.5"} fontWeight="600" fill="#172334">{n.value}</text>}
    <text y="39" textAnchor="middle" fontSize="10.5" fontWeight="600" fill="#334155">{n.label}</text>
    {/^Plant /.test(n.label)&&<text y="51" textAnchor="middle" fontSize="9" fill="#475569">{n.value}</text>}
   </g>)}
   <g ref={token} opacity="0"><circle r="5" fill="#f59e0b" stroke="white" strokeWidth="1.2"/></g>
 </svg>;
}
const STAGES = [
 ["Feel","Why it matters"],["Discover","Watch the rule"],["Predict","Think before running"],
 ["Build","Change the system"],["Break","Find the mistake"],["Transfer","Use it somewhere new"],
 ["Return","Independent practice and revision"],["Revision map","Replay and recall the whole idea"]
] as const;

function ExperimentControls({concept,controls,change}:{concept:Concept;controls:Controls;change:(c:Controls)=>void}){
 function move(i:number,delta:number){
  const order=[...controls.order],j=i+delta;if(j<0||j>=order.length)return;
  [order[i],order[j]]=[order[j],order[i]];change({...controls,order});
 }
 return <div className="space-y-3 rounded-xl border border-slate-200 p-3">
  <label className="block font-semibold text-sm">{concept.input.label}: <output>{controls.n}</output><input type="range" className="mt-3 block w-full accent-emerald-700" min={concept.input.min} max={concept.input.max} value={controls.n} onChange={e=>change({...controls,n:Number(e.target.value)})}/></label>
  <label className="flex min-h-11 items-center gap-3 text-sm"><input type="checkbox" checked={controls.alternate} onChange={e=>change({...controls,alternate:e.target.checked})}/>{concept.toggle}</label>
  {controls.order.length>0&&<div className="space-y-2"><p className="text-sm font-semibold">Arrange the instructions</p>{controls.order.map((a,i)=><div key={a} className="flex items-center gap-2"><span className="flex-1 text-sm">{i+1}. {a}</span><button type="button" className={btn} aria-label={"Move "+a+" earlier"} disabled={i===0} onClick={()=>move(i,-1)}>↑</button><button type="button" className={btn} aria-label={"Move "+a+" later"} disabled={i===controls.order.length-1} onClick={()=>move(i,1)}>↓</button></div>)}</div>}
  <button type="button" className={btn} onClick={()=>change(initialControls(concept))}>Reset experiment</button>
 </div>;
}

function Playback({frames,label,recap=false}:{frames:Frame[];label:string;recap?:boolean}){
 const [step,setStep]=useState(0),[speed,setSpeed]=useState(1),[replay,setReplay]=useState(0),[paused,setPaused]=useState(false);
 const [playing,setPlaying]=useState(false);
 const index=Math.min(step,frames.length-1),current=frames[index];
 useEffect(()=>{
  if(!playing||paused)return;
  const delay=Math.max(1000,Math.min(5500,18000/frames.length))/speed;
  const timer=window.setTimeout(()=>{
   if(index>=frames.length-1){setPlaying(false);return;}
   setStep(index+1);
  },delay);
  return()=>window.clearTimeout(timer);
 },[playing,paused,index,speed,frames.length]);
 function jump(i:number){setPlaying(false);setStep(Math.max(0,Math.min(frames.length-1,i)));setPaused(false);}
 function playRecap(){if(playing){setPlaying(false);setPaused(true);return;}if(index===frames.length-1)setStep(0);setPaused(false);setPlaying(true);}
 return <section aria-label={label} className="rounded-xl border border-slate-200 p-3 sm:p-5">
  <div className="flex items-center justify-between gap-3"><h3 className="text-lg font-semibold">{current.title}</h3><span className="text-xs tabular-nums">{index+1}/{frames.length}</span></div>
  <TraceScene frame={current} speed={speed} replay={replay} paused={paused}/>
  <p className="min-h-14 text-base leading-7" aria-live="polite">{current.explanation}</p>
  <div className="mt-3 flex flex-wrap items-center gap-2">{recap&&<button type="button" className={primary} onClick={playRecap}>{playing?"Pause recap":"Play recap"}</button>}<button type="button" className={btn} disabled={index===0} onClick={()=>jump(index-1)}>Previous step</button><button type="button" className={primary} disabled={index===frames.length-1} onClick={()=>jump(index+1)}>Next step</button><button type="button" className={btn} onClick={()=>{setPaused(false);setReplay(r=>r+1);if(recap){setStep(0);setPlaying(true);}}}>Replay</button><button type="button" className={btn} onClick={()=>setPaused(v=>!v)}>{paused?"Resume motion":"Pause motion"}</button><label className="flex items-center gap-2 text-sm">Speed<select className={btn} value={speed} onChange={e=>setSpeed(Number(e.target.value))}>{[.5,1,1.5,2].map(v=><option key={v} value={v}>{v}×</option>)}</select></label></div>
  <div className="mt-3 flex flex-wrap gap-2" role="group" aria-label="Jump to step">{frames.map((f,i)=><button key={i} type="button" className={index===i?primary:btn} aria-current={index===i?"step":undefined} aria-label={"Step "+(i+1)+": "+f.title} onClick={()=>jump(i)}>{i+1}</button>)}</div>
 </section>;
}

function Transfer({concept}:{concept:Concept}){
 const [attempt,setAttempt]=useState(0),[answer,setAnswer]=useState<string|null>(null),[checked,setChecked]=useState(false);
 const q=transferTask(concept.id,attempt), last=attempt===TRANSFER_TASKS[concept.id].length-1;
 return <section className="space-y-4">
  <p className="text-base leading-7">Use the same idea in a different situation. This is a formative exercise, not a mastery test.</p>
  <fieldset className="space-y-2"><legend className="mb-3 text-lg font-semibold">{q.prompt}</legend>{q.options.map(o=><label key={o} className="flex min-h-11 items-center gap-3 rounded-lg border border-slate-200 p-3 text-sm"><input type="radio" name={concept.id+"-transfer"} checked={answer===o} disabled={checked} onChange={()=>setAnswer(o)}/>{o}</label>)}</fieldset>
  <button type="button" className={primary} disabled={answer===null||checked} onClick={()=>setChecked(true)}>Check reasoning</button>
  {checked&&<div className="rounded-lg bg-slate-50 p-4" role="status"><p className="font-semibold">{answer===q.answer?"Correct application":"Review the reasoning"}</p><p className="mt-2 leading-7">{q.reason}</p><p className="mt-2 text-sm">Correct answer: {q.answer}</p></div>}
  {checked&&!last&&<button type="button" className={btn} onClick={()=>{setAttempt(n=>n+1);setAnswer(null);setChecked(false);}}>Try a different scenario</button>}
  {checked&&last&&<p className="text-sm text-slate-600">These examples are now familiar. Use the independent check when available to demonstrate understanding on unseen material.</p>}
 </section>;
}

function RevisionMap({concept,frames,contrast}:{concept:Concept;frames:Frame[];contrast:Frame[]}){
 const summary=useMemo(()=>{
  const first=frames[0],middle=frames[Math.floor((frames.length-1)/2)],last=frames[frames.length-1],other=contrast[contrast.length-1];
  return [first,...(middle!==first&&middle!==last?[middle]:[]),last,{...other,title:"Boundary or changed rule"},{...last,title:"Remember the rule",explanation:concept.definition+" Avoid this mistake: "+concept.misconception}];
 },[concept,frames,contrast]);
 const branches=[
  {title:"Definition",value:concept.definition,color:"#326bb5",x:89,y:45},
  {title:"Purpose",value:concept.why,color:"#047857",x:431,y:45},
  {title:"Prerequisite",value:concept.prerequisite,color:"#b45309",x:89,y:135},
  {title:"Common mistake",value:concept.misconception,color:"#b91c1c",x:431,y:135},
  {title:"Under the hood",value:concept.deep,color:"#7c3aed",x:89,y:225},
  {title:"Recall challenge",value:concept.revision,color:"#0f766e",x:431,y:225},
 ];
 const [opened,setOpened]=useState<number|null>(null);
 return <section className="space-y-4" aria-label="Final revision">
  <p className="text-base leading-7">Watch the normal execution, compare the changed rule, then recall the takeaway. The recap is an animated sequence of the actual teaching snapshots, not a separate decorative video.</p>
  <Playback frames={summary} label="Animated revision recap" recap/>
  <h3 className="text-lg font-bold">Revision mind map</h3>
  <svg viewBox="0 0 520 270" className="w-full max-h-72 rounded-xl bg-slate-50" role="img" aria-label={"Mind map of "+concept.title}>
   {branches.map(b=><path key={b.title} d={`M260 135 C ${b.x<260?180:340} 135,${b.x<260?180:340} ${b.y},${b.x} ${b.y}`} stroke={b.color} strokeWidth="1.4" fill="none"/>)}
   <circle cx="260" cy="135" r="45" fill="#163e32"/><text x="260" y="132" fontSize="14" textAnchor="middle" fill="white">Core</text><text x="260" y="150" fontSize="13" textAnchor="middle" fill="#a7e7c5">concept</text>
   {branches.map(b=><g key={b.title}><rect x={b.x-73} y={b.y-19} width="146" height="38" rx="19" fill="white" stroke={b.color} strokeWidth="1.3"/><text x={b.x} y={b.y+4} textAnchor="middle" fontSize="12" fontWeight="600" fill={b.color}>{b.title}</text></g>)}
  </svg>
  <p className="text-base font-semibold">{concept.title}</p>
  <div className="grid gap-2 sm:grid-cols-2">{branches.map((b,i)=><div key={b.title} className="rounded-lg border border-slate-200 p-3"><button type="button" className="min-h-11 w-full text-left font-semibold" style={{color:b.color}} aria-expanded={opened===i} onClick={()=>setOpened(opened===i?null:i)}>{b.title} {opened===i?"−":"+"}</button>{opened===i&&<p className="text-sm leading-6">{b.value}</p>}</div>)}</div>
  <p className="text-sm leading-6 text-slate-700">Try recalling each answer before expanding it. Review does not award mastery.</p>
 </section>;
}

function Lesson({concept,lessonSlug}:{concept:Concept;lessonSlug:string}){
 const [stage,setStage]=useState(0);
 const [mode,setMode]=useState<"basic"|"deep"|"revision">("basic");
 const [controls,setControls]=useState<Controls>(()=>initialControls(concept));
 const [guess,setGuess]=useState<string|null>(null);
 const [revealed,setRevealed]=useState(false);
 const [runId,setRunId]=useState(0);
 const frames=useMemo(()=>concept.build(controls),[concept,controls]);
 const question=useMemo(()=>concept.predict(controls),[concept,controls]);
 const options=useMemo(()=>[...new Set(question.options)].sort((a,b)=>a.localeCompare(b)),[question]);
 const demoFrames=useMemo(()=>{const c=initialControls(concept);return concept.build({...c,n:c.n===concept.input.min?c.n+1:c.n-1});},[concept]);
 const contrast=useMemo(()=>{
  const c=initialControls(concept);
  if(c.order.length>1)return {...c,order:[...c.order].reverse()};
  if(concept.id==="GL-001-008")return {...c,n:40,alternate:true};
  if(concept.id==="GL-001-009")return {...c,n:0,alternate:false};
  return {...c,alternate:true};
 },[concept]);
 const contrastFrames=useMemo(()=>concept.build(contrast),[concept,contrast]);
 function change(next:Controls){setControls(next);setGuess(null);setRevealed(false);}
 function reveal(){if(guess===null)return;setRevealed(true);setRunId(n=>n+1);}
 const prediction=<fieldset className="space-y-2"><legend className="mb-2 text-lg font-semibold">{question.prompt}</legend>{options.map(o=><label key={o} className="flex min-h-11 items-center gap-3 rounded-lg border border-slate-200 px-3 text-sm"><input type="radio" name={concept.id+"-prediction"} checked={guess===o} onChange={()=>{setGuess(o);setRevealed(false);}}/>{o}</label>)}<button type="button" className={primary} disabled={guess===null||revealed} onClick={reveal}>Run and compare</button></fieldset>;
 const result=revealed?<div className="space-y-3"><div className="rounded-lg bg-slate-50 p-4" role="status"><p className="font-semibold">{guess===question.correct?"Prediction matched":"Compare your prediction with the rule"}</p><p className="mt-2 leading-7">{question.explanation}</p></div><Playback key={runId} frames={frames} label="Your execution trace"/></div>:null;
 return <section aria-label={concept.title+" eight-stage formative lesson"} className="my-5 space-y-5 rounded-xl border border-slate-200 bg-white p-3 text-slate-900 sm:p-6">
  <header><p className="text-xs font-semibold uppercase tracking-wide text-emerald-800">Golden learning · developer preview</p><h2 className="mt-1 text-2xl font-bold">{concept.title}</h2></header>
  <div role="group" aria-label="Learning depth" className="flex flex-wrap gap-2">{(["basic","deep","revision"] as const).map(m=><button key={m} type="button" className={mode===m?primary:btn} aria-pressed={m===mode} onClick={()=>{setMode(m);setStage(m==="revision"?2:0);}}>{m==="basic"?"Learn from zero":m==="deep"?"Deep dive":"Quick revision"}</button>)}</div>
  <nav aria-label="Learning stages" className="grid grid-cols-2 gap-2 sm:grid-cols-4 lg:grid-cols-8">{STAGES.map(([name],i)=><button key={name} type="button" className={stage===i?primary:btn} aria-current={stage===i?"step":undefined} onClick={()=>setStage(i)}>{i+1}. {name}</button>)}</nav>
  <div className="border-b border-slate-200 pb-3"><p className="text-xs font-semibold uppercase tracking-wide text-emerald-800">Stage {stage+1} of 8 · {STAGES[stage][0]}</p><h3 className="mt-1 text-xl font-bold">{STAGES[stage][1]}</h3></div>
  {stage===0&&<div className="space-y-4"><p className="text-lg leading-8">{concept.why}</p><div className="rounded-lg border-l-4 border-emerald-700 bg-slate-50 p-4"><p className="text-xs font-semibold uppercase tracking-wide text-slate-600">Interview definition</p><p className="mt-2 text-base font-semibold leading-7">{concept.definition}</p></div><p className="text-base leading-7"><strong>First, know this.</strong> {concept.prerequisite}</p>{mode==="deep"&&<p className="text-base leading-7"><strong>Under the hood.</strong> {concept.deep}</p>}</div>}
  {stage===1&&<div className="space-y-4"><p className="text-base leading-7">Follow the explanation one step at a time. Notice the cause of each state change.</p><Playback key="demo" frames={demoFrames} label="Worked example"/>{mode==="deep"&&<p className="text-base leading-7">{concept.deep}</p>}</div>}
  {stage===2&&<div className="space-y-4">{mode==="revision"&&<p className="text-base leading-7">{concept.revision}</p>}<p className="text-base leading-7">Predict the outcome before seeing the execution. Use Build to change the inputs.</p><div className="rounded-lg bg-slate-50 p-3 text-sm"><p>{concept.input.label}: {controls.n}</p><p>{concept.toggle}: {controls.alternate?"On":"Off"}</p>{controls.order.length>0&&<p>Order: {controls.order.join(" → ")}</p>}</div>{prediction}{result}</div>}
  {stage===3&&<div className="space-y-4"><p className="text-base leading-7">Change the inputs or instruction order. Each change clears the old prediction and recomputes the trace.</p><ExperimentControls concept={concept} controls={controls} change={change}/>{prediction}{result}</div>}
  {stage===4&&<div className="space-y-4"><p className="text-base leading-7"><strong>Common mistake:</strong> {concept.misconception}</p><p className="text-base leading-7">Compare a boundary or alternative case. {concept.input.label}: {contrast.n}. {concept.toggle}: {contrast.alternate?"On":"Off"}.{contrast.order.length>0?" Order: "+contrast.order.join(" → "):""}</p><Playback key="contrast" frames={contrastFrames} label="Boundary or changed-rule trace"/><button type="button" className={btn} onClick={()=>{change(contrast);setStage(3);}}>Try changing this case yourself</button></div>}
  {stage===5&&<Transfer concept={concept}/>}
  {stage===6&&<><p className="text-base leading-7">Understanding the example is only the beginning. Apply the skill to an unused, released assessment when one is available. Follow your updated study plan for review and repair.</p><LessonLearningHandoff lessonSlug={lessonSlug} entry="teaching"/></>}
  {stage===7&&<RevisionMap concept={concept} frames={demoFrames} contrast={contrastFrames}/>}
  <div className="flex flex-wrap justify-between gap-2 border-t border-slate-200 pt-4"><button type="button" className={btn} disabled={stage===0} onClick={()=>setStage(n=>n-1)}>Previous stage</button><button type="button" className={primary} disabled={stage===7} onClick={()=>setStage(n=>n+1)}>Next stage</button></div>
  <p className="text-xs leading-5 text-slate-600">The eight teaching stages do not award mastery, XP or completion. Only the existing server-owned learning services can record independent evidence.</p>
 </section>;
}
export default function GoldenCTLab({skill,lesson}:{skill:string;lesson:string}){
 const concepts=matchingConcepts(skill,lesson);
 const [selected,setSelected]=useState(0);
 if(!concepts.length)return null;
 const current=concepts[Math.min(selected,concepts.length-1)];
 return <div>{concepts.length>1&&<label className="block text-sm font-medium">Preview concept<select className="mt-1 block w-full rounded-lg border p-2" value={selected} onChange={e=>setSelected(Number(e.target.value))}>{concepts.map((c,i)=><option key={c.id} value={i}>{c.title}</option>)}</select></label>}<Lesson key={current.id} concept={current} lessonSlug={lesson}/></div>;
}
