import {useEffect,useRef} from "react";
import {gsap} from "gsap";
import type {CheckScene} from "./beginnerCheckScenes";
import "./animatedTraceQuiz.css";
/** Shows only the authored input. Never predicts, grades, hints or reveals a result. */
export default function AnimatedCheckSetup({scene}:{scene:CheckScene}){
 const ref=useRef<HTMLDivElement>(null);
 useEffect(()=>{if(!ref.current||window.matchMedia?.("(prefers-reduced-motion: reduce)").matches)return;const scope=gsap.context(()=>{gsap.fromTo("[data-input]",{y:-12,opacity:0},{y:0,opacity:1,duration:.42,stagger:.065,ease:"power3.out"})},ref.current);return()=>scope.revert()},[scene]);
 return <div className="bc-aq-stage my-4" ref={ref} aria-label={scene.label}><p className="mb-2 text-xs font-semibold text-emerald-800">STARTING STATE · {scene.label}</p><pre className="mb-3 overflow-x-auto rounded-lg border border-emerald-100 bg-white p-3 text-sm whitespace-pre-wrap">{scene.code}</pre><div className="bc-aq-cells">{scene.cells.map(([label,value])=><div data-input key={label} className="bc-aq-cell"><small>{label}</small><strong>{value}</strong></div>)}</div><p className="mt-3 text-xs text-slate-600">The input is shown. Work out the result before submitting.</p></div>
}
