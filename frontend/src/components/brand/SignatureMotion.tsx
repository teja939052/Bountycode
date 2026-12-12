import {useLayoutEffect,useRef} from "react";
import {gsap} from "gsap";
import "./SignatureMotion.css";

/** Decorative finite animation, separate from all form controls and lesson state. */
export function SignatureMotion({variant="auth"}:{variant?:"auth"|"landing"}){
 const root=useRef<SVGSVGElement>(null);
 useLayoutEffect(()=>{
  if(!root.current||!window.matchMedia)return;
  const mm=gsap.matchMedia();
  mm.add("(prefers-reduced-motion: no-preference)",()=>{
   const context=gsap.context(()=>{
    const tl=gsap.timeline({defaults:{ease:"power3.out"}});
    tl.fromTo("[data-signature-line]",{strokeDashoffset:1},{strokeDashoffset:0,duration:1.35,stagger:.14})
      .fromTo("[data-signature-node]",{scale:.25,opacity:.4},{scale:1,opacity:1,transformOrigin:"50% 50%",duration:.65,stagger:.12},"-.7")
      .fromTo("[data-signature-caption]",{y:7,opacity:.3},{y:0,opacity:1,duration:.5,stagger:.08},"-.4");
    },root);
    return()=>context.revert();
  });
  return()=>mm.revert();
 },[]);
 return <svg ref={root} className={"bci-signature bci-signature-"+variant} viewBox="0 0 520 410" aria-hidden="true" focusable="false">
  <g fill="none" stroke="currentColor" opacity=".16"><circle cx="260" cy="205" r="171"/><circle cx="260" cy="205" r="130"/><circle cx="260" cy="205" r="88"/><path d="M25 205H495M260 15V395" strokeDasharray="3 9"/></g>
  <g fill="none" strokeLinecap="round" strokeWidth="19">
   <path data-signature-line pathLength="1" strokeDasharray="1" stroke="#91aa92" d="M260 68 C391 68 421 270 260 310 C145 340 91 205 171 153 C244 104 326 154 347 205"/>
   <path data-signature-line pathLength="1" strokeDasharray="1" stroke="#d89264" d="M404 275 C339 389 149 311 185 154 C211 40 351 66 362 156 C372 243 280 289 220 278"/>
   <path data-signature-line pathLength="1" strokeDasharray="1" stroke="#7193a9" d="M116 275 C50 161 210 36 328 148 C413 230 327 343 246 306 C167 270 174 169 215 128"/>
  </g>
  <g fill="#f9f6ed" stroke="#334b44" strokeWidth="2"><circle data-signature-node cx="260" cy="68" r="11"/><circle data-signature-node cx="404" cy="275" r="11"/><circle data-signature-node cx="116" cy="275" r="11"/></g>
  <g data-signature-caption fill="currentColor" fontSize="11" fontWeight="700" letterSpacing="2"><text x="260" y="39" textAnchor="middle">01 / UNDERSTAND</text><text x="494" y="307" textAnchor="end">02 / APPLY</text><text x="25" y="307">03 / REFINE</text></g>
 </svg>;
}
