import {useRef,type MutableRefObject,type CSSProperties} from "react";
import {Link} from "react-router-dom";
import {ArrowRight,ArrowDown,ArrowUpRight} from "lucide-react";
import KineticWorld,{type CinematicDriver} from "./KineticWorld";
import "./CinematicHero.css";

const chapters=[
 {n:"01",label:"THE STARTING POINT",first:"Don't wait",second:"for the future.",third:"Build it.",accent:"#55d5c3",copy:"The placement preparation platform for engineering students. Build programming skills, practise with purpose and prepare for the opportunities ahead.",note:"FROM FIRST YEAR TO FINAL YEAR"},
 {n:"02",label:"THE WORK THAT MATTERS",first:"Go beyond",second:"knowing.",third:"Become capable.",accent:"#ff85b8",copy:"Connect visual learning, problem solving and independent assessment. Make your preparation about what you can actually do.",note:"PROGRAMMING / DSA / CORE CS / APTITUDE"},
 {n:"03",label:"YOUR NEXT OPPORTUNITY",first:"Make",second:"your own",third:"next move.",accent:"#f7c176",copy:"Choose your target companies. Follow a preparation plan that respects your time, your goals and the evidence of your progress.",note:"COMPANY PREPARATION / PERSONALIZED PLANNING"}
] as const;

/** A lightweight, deliberately composed version of the same spatial object.
 * The SVG remains in the layout while WebGL loads, and is the mobile artwork. */
function SculptureFallback(){
 return <svg viewBox="0 0 660 660" className="bcx-fallback" aria-hidden="true">
  <defs>
   <linearGradient id="bcx-teal" x1=".1" y1="0" x2=".9" y2="1"><stop stopColor="#d4fff4"/><stop offset=".25" stopColor="#38d1b7"/><stop offset=".55" stopColor="#0c766f"/><stop offset=".8" stopColor="#12564f"/><stop offset="1" stopColor="#72ebd4"/></linearGradient>
   <linearGradient id="bcx-pink" x1="0" y1=".1" x2="1" y2=".9"><stop stopColor="#ffe1ec"/><stop offset=".23" stopColor="#f776ad"/><stop offset=".55" stopColor="#a73170"/><stop offset=".8" stopColor="#672353"/><stop offset="1" stopColor="#f19fc7"/></linearGradient>
   <linearGradient id="bcx-gold" x1="0" y1="0" x2="1" y2="1"><stop stopColor="#fff2cc"/><stop offset=".26" stopColor="#efb861"/><stop offset=".6" stopColor="#b6692b"/><stop offset="1" stopColor="#f7cb8b"/></linearGradient>
   <radialGradient id="bcx-halo"><stop stopColor="#426b7e" stopOpacity=".5"/><stop offset="1" stopColor="#10151d" stopOpacity="0"/></radialGradient>
  </defs>
  <circle cx="330" cy="330" r="295" fill="url(#bcx-halo)"/>
  <g className="bcx-svg-dial" fill="none" stroke="#b6c6cf" strokeOpacity=".45">
   <circle cx="330" cy="330" r="266" strokeWidth="1"/><circle cx="330" cy="330" r="278" strokeDasharray="1 12"/>
   <ellipse cx="330" cy="330" rx="269" ry="173" transform="rotate(-25 330 330)" strokeOpacity=".23"/>
   {Array.from({length:48},(_,i)=>{const a=i*Math.PI/24;return <line key={i} x1={330+Math.cos(a)*258} y1={330+Math.sin(a)*258} x2={330+Math.cos(a)*(i%4===0?247:253)} y2={330+Math.sin(a)*(i%4===0?247:253)}/>})}
  </g>
  <g className="bcx-svg-sculpture" fill="none" strokeWidth="44" strokeLinecap="round" strokeLinejoin="round">
   <g className="bcx-svg-ribbon" data-ribbon="0"><path d="M330 106C489 106 569 266 446 365S159 565 120 417 236 191 330 106Z" stroke="#062d31" strokeWidth="52" transform="translate(0 8)"/><path d="M330 106C489 106 569 266 446 365S159 565 120 417 236 191 330 106Z" stroke="url(#bcx-teal)"/></g>
   <g className="bcx-svg-ribbon" data-ribbon="1" transform="rotate(120 330 330)"><path d="M330 106C489 106 569 266 446 365S159 565 120 417 236 191 330 106Z" stroke="#37172b" strokeWidth="52" transform="translate(0 8)"/><path d="M330 106C489 106 569 266 446 365S159 565 120 417 236 191 330 106Z" stroke="url(#bcx-pink)"/></g>
   <g className="bcx-svg-ribbon" data-ribbon="2" transform="rotate(240 330 330)"><path d="M330 106C489 106 569 266 446 365S159 565 120 417 236 191 330 106Z" stroke="#4c3021" strokeWidth="52" transform="translate(0 8)"/><path d="M330 106C489 106 569 266 446 365S159 565 120 417 236 191 330 106Z" stroke="url(#bcx-gold)"/></g>
  </g>
  <g fill="#cdd9df" fontSize="11" fontFamily="monospace" letterSpacing="2"><text x="330" y="36" textAnchor="middle">000° / SIGNAL</text><text x="330" y="636" textAnchor="middle">FORM / 003</text></g>
 </svg>
}
export default function CinematicHero({driver,enabled,start,cta}:{driver:MutableRefObject<CinematicDriver>;enabled:boolean;start:string;cta:string}){
 return <section className="bcx-film" id="career-film" aria-label="From campus to career">
  <div className="bcx-stage">
   <div className="bcx-atmosphere" aria-hidden="true"><div className="bcx-halo bcx-halo-one"/><div className="bcx-halo bcx-halo-two"/><div className="bcx-grain"/></div>
   <div className="bcx-frame">
    <div className="bcx-visual" aria-hidden="true">
     <KineticWorld driver={driver} enabled={enabled}/><SculptureFallback/>
     <div className="bcx-object-label"><span>FIG. 01 / THE BOUNTY FORM</span><span>THREE STRANDS / ONE DIRECTION</span></div>
    </div>
    <div className="bcx-copy">
     {chapters.map((c,i)=><article className={"bcx-scene bcx-scene-"+i} key={c.n} style={{"--scene-accent":c.accent} as CSSProperties}>
      <p className="bcx-overline"><span>{c.n} / 03</span>{c.label}</p>
      {i===0?<h1>{[c.first,c.second,c.third].map((s,j)=><span className={"bcx-line-mask"+(j===2?" bcx-accent":"")} key={s}><span className="bcx-line">{s}</span></span>)}</h1>:<h2>{[c.first,c.second,c.third].map((s,j)=><span className={"bcx-line-mask"+(j===2?" bcx-accent":"")} key={s}><span className="bcx-line">{s}</span></span>)}</h2>}
      <p className="bcx-description">{c.copy}</p><p className="bcx-note">{c.note}</p>
     </article>)}
     <div className="bcx-actions">
      <Link to={start} className="bcx-cta" data-magnetic><span data-magnetic-inner>{cta}<ArrowUpRight size={21}/></span></Link>
      <a href="#journey" className="bcx-skip-film">Explore BountyCode <ArrowDown size={16}/></a>
     </div>
    </div>
   </div>
   <div className="bcx-bottom" aria-hidden="true"><div className="bcx-chapters">{["UNDERSTAND","PRACTISE","PREPARE"].map((s,i)=><span key={s} className="bcx-indicator"><b>0{i+1}</b>{s}</span>)}</div><div className="bcx-track"><div className="bcx-meter"/></div><div className="bcx-scroll">SCROLL TO EXPLORE <ArrowDown size={15}/></div></div>
  </div>
 </section>
}
