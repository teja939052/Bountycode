import { useLayoutEffect, useMemo, useRef, useState, useId } from "react";
import gsap from "gsap";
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
function Lesson({concept}:{concept:Concept}){
 const [controls,setControls]=useState<Controls>(()=>initialControls(concept));
 const [mode,setMode]=useState<"basic"|"deep"|"revision">("basic");
 const [step,setStep]=useState(0);
 const [demoStep,setDemoStep]=useState(0);
 const [replay,setReplay]=useState(0);
 const [paused,setPaused]=useState(false);
 const [speed,setSpeed]=useState(1);
 const [guess,setGuess]=useState<string|null>(null);
 const [revealed,setRevealed]=useState(false);
 const frames=useMemo(()=>concept.build(controls),[concept,controls]);
 const demoFrames=useMemo(()=>{const baseline=initialControls(concept);return concept.build({...baseline,n:baseline.n===concept.input.min?baseline.n+1:baseline.n-1,alternate:true});},[concept]);
 const demo=demoFrames[Math.min(demoStep,demoFrames.length-1)];
 const question=useMemo(()=>concept.predict(controls),[concept,controls]);
 const options=useMemo(()=>[...new Set(question.options)].sort((a,b)=>a.localeCompare(b)),[question]);
 const current=frames[Math.min(step,frames.length-1)];
 function change(next:Controls){setControls(next);setStep(0);setGuess(null);setRevealed(false);setPaused(false);}
 function move(index:number,dir:number){const order=[...controls.order],other=index+dir;if(other<0||other>=order.length)return;[order[index],order[other]]=[order[other],order[index]];change({...controls,order});}
 function jump(i:number){setStep(Math.max(0,Math.min(frames.length-1,i)));setPaused(false);}
 return <section aria-label={concept.title+" formative preview"} className="my-5 space-y-5 rounded-xl border border-slate-200 bg-white p-3 text-slate-900 sm:p-6">
  <header><p className="text-xs font-semibold uppercase tracking-wide text-emerald-800">Golden learning · developer preview · formative only</p><h2 className="mt-1 text-2xl font-bold">{concept.title}</h2><p className="mt-2 text-base leading-7">{concept.why}</p></header>
  <div role="group" aria-label="Learning depth" className="flex flex-wrap gap-2">{(["basic","deep","revision"] as const).map(m=><button key={m} type="button" className={mode===m?primary:btn} aria-pressed={m===mode} onClick={()=>setMode(m)}>{m==="basic"?"Learn from zero":m==="deep"?"Deep dive":"Quick revision"}</button>)}</div>
  <div className="rounded-lg border-l-4 border-emerald-700 bg-slate-50 p-4"><p className="text-xs font-semibold uppercase tracking-wide text-slate-600">Interview definition</p><p className="mt-2 text-base font-semibold leading-7">{concept.definition}</p></div>
  {mode==="basic"&&<p className="text-base leading-7"><strong>First, know this.</strong> {concept.prerequisite}</p>}
  {mode==="deep"&&<p className="text-base leading-7"><strong>Under the hood.</strong> {concept.deep}</p>}
  {mode==="revision"&&<p className="text-base leading-7"><strong>Recall without looking.</strong> {concept.revision}</p>}
  {mode!=="revision"&&<div className="rounded-xl border border-slate-200 p-3 sm:p-4"><p className="text-xs font-semibold uppercase tracking-wide text-emerald-800">Worked example — before your turn</p><h3 className="mt-2 font-semibold">{demo.title}</h3><TraceScene frame={demo} speed={speed} replay={demoStep} paused={false}/><p className="text-base leading-7">{demo.explanation}</p><div className="mt-3 flex flex-wrap gap-2"><button type="button" className={btn} disabled={demoStep===0} onClick={()=>setDemoStep(i=>i-1)}>Previous example step</button><button type="button" className={btn} disabled={demoStep===demoFrames.length-1} onClick={()=>setDemoStep(i=>i+1)}>Next example step</button><span className="self-center text-sm text-slate-600">{demoStep+1}/{demoFrames.length}</span></div></div>}
  <div className="space-y-3 rounded-lg border border-slate-200 p-3">
   <label className="block text-sm font-semibold">{concept.input.label}: <output>{controls.n}</output><input className="mt-2 block w-full accent-emerald-700" type="range" min={concept.input.min} max={concept.input.max} value={controls.n} onChange={e=>change({...controls,n:Number(e.target.value)})}/></label>
   <label className="flex min-h-11 items-center gap-3 text-sm"><input type="checkbox" checked={controls.alternate} onChange={e=>change({...controls,alternate:e.target.checked})}/>{concept.toggle}</label>
   {controls.order.length>0&&<div className="space-y-2"><p className="text-sm font-semibold">Arrange the instructions</p>{controls.order.map((a,i)=><div key={a} className="flex items-center gap-2"><span className="flex-1 text-sm">{i+1}. {a}</span><button type="button" className={btn} aria-label={"Move "+a+" earlier"} disabled={i===0} onClick={()=>move(i,-1)}>↑</button><button type="button" className={btn} aria-label={"Move "+a+" later"} disabled={i===controls.order.length-1} onClick={()=>move(i,1)}>↓</button></div>)}</div>}
   <button type="button" className={btn} onClick={()=>change(initialControls(concept))}>Reset experiment</button>
  </div>
  <fieldset className="space-y-2"><legend className="mb-2 text-base font-semibold">Predict: {question.prompt}</legend>{options.map(o=><label key={o} className="flex min-h-11 items-center gap-3 rounded-lg border border-slate-200 px-3 text-sm"><input type="radio" name={concept.id+"-prediction"} checked={guess===o} onChange={()=>{setGuess(o);setRevealed(false);setStep(0);setPaused(false);}}/>{o}</label>)}
   <button type="button" className={primary} disabled={guess===null||revealed} onClick={()=>{setRevealed(true);setStep(0);}}>Reveal and explore</button>
  </fieldset>
  {revealed&&<><div className="rounded-lg bg-slate-50 px-3 py-4" aria-live="polite"><p className="font-semibold">{guess===question.correct?"Prediction matched.":"Compare with the rule."}</p><p className="mt-1 text-sm leading-6">{question.explanation}</p></div>
   <div className="overflow-hidden rounded-xl border border-slate-200 p-2 sm:p-4"><div className="flex items-center justify-between gap-2"><h3 className="text-base font-semibold">{current.title}</h3><span className="text-xs tabular-nums">{step+1}/{frames.length}</span></div>
    <TraceScene frame={current} speed={speed} replay={replay} paused={paused}/>
    <p className="min-h-14 text-base leading-7" aria-live="polite">{current.explanation}</p>
    <div className="mt-3 flex flex-wrap items-center gap-2"><button type="button" className={btn} disabled={step===0} onClick={()=>jump(step-1)}>Previous</button><button type="button" className={primary} disabled={step===frames.length-1} onClick={()=>jump(step+1)}>Next step</button><button type="button" className={btn} onClick={()=>{setPaused(false);setReplay(r=>r+1);}}>Replay</button><button type="button" className={btn} onClick={()=>setPaused(p=>!p)}>{paused?"Resume":"Pause"}</button><label className="flex items-center gap-2 text-sm">Speed<select className={btn} value={speed} onChange={e=>setSpeed(Number(e.target.value))}>{[.5,1,1.5,2].map(s=><option key={s} value={s}>{s}×</option>)}</select></label></div>
    <div className="mt-3 flex flex-wrap gap-2" role="group" aria-label="Jump to step">{frames.map((f,i)=><button key={i} type="button" className={step===i?primary:btn} aria-current={step===i?"step":undefined} aria-label={"Step "+(i+1)+": "+f.title} onClick={()=>jump(i)}>{i+1}</button>)}</div>
   </div><p className="text-sm leading-6"><strong>Common mistake:</strong> {concept.misconception}</p></>}
  <p className="text-xs leading-5 text-slate-600">This experiment is a teaching simulation. Answers and mode selection do not change mastery, XP or assessment eligibility. Independent checks remain server-owned.</p>
 </section>;
}
export default function GoldenCTLab({skill,lesson}:{skill:string;lesson:string}){
 const concepts=matchingConcepts(skill,lesson);
 const [selected,setSelected]=useState(0);
 if(!concepts.length)return null;
 const current=concepts[Math.min(selected,concepts.length-1)];
 return <div>{concepts.length>1&&<label className="block text-sm font-medium">Preview concept<select className="mt-1 block w-full rounded-lg border p-2" value={selected} onChange={e=>setSelected(Number(e.target.value))}>{concepts.map((c,i)=><option key={c.id} value={i}>{c.title}</option>)}</select></label>}<Lesson key={current.id} concept={current}/></div>;
}
