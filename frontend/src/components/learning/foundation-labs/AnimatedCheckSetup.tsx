import {useEffect,useRef} from "react";
import {animate,stagger} from "animejs";
import type {CheckScene} from "./beginnerCheckScenes";
import "./animatedTraceQuiz.css";
/** Shows only the authored input. Never predicts, grades, hints or reveals a result. */
export default function AnimatedCheckSetup({scene}:{scene:CheckScene}){
 const ref=useRef<HTMLDivElement>(null);
 useEffect(()=>{if(!ref.current||window.matchMedia?.("(prefers-reduced-motion: reduce)").matches)return;const nodes=ref.current.querySelectorAll<HTMLElement>("[data-input]");const animation=animate(nodes,{translateY:[-12,0],opacity:[0,1],duration:420,delay:stagger(65),ease:"out(3)"});return()=>{animation.cancel();nodes.forEach(n=>{n.style.transform="";n.style.opacity=""})}},[scene]);
 return <div className="bc-aq-stage my-4" ref={ref} aria-label={scene.label}><p className="mb-2 text-xs font-semibold text-emerald-800">STARTING STATE · {scene.label}</p><pre className="mb-3 overflow-x-auto rounded-lg border border-emerald-100 bg-white p-3 text-sm whitespace-pre-wrap">{scene.code}</pre><div className="bc-aq-cells">{scene.cells.map(([label,value])=><div data-input key={label} className="bc-aq-cell"><small>{label}</small><strong>{value}</strong></div>)}</div><p className="mt-3 text-xs text-slate-600">The input is shown. Work out the result before submitting.</p></div>
}
