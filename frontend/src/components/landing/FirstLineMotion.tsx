import {useEffect,useRef,useState,type RefObject} from "react";
import {ArrowRight,RotateCcw} from "lucide-react";

const clamp=(x:number)=>Math.max(0,Math.min(1,Number.isFinite(x)?x:0));
const ease=(x:number)=>{const t=clamp(x);return t*t*(3-2*t);};
export function machineFrame(progress:number){
 const p=clamp(progress),rise=ease(p/.25),travel=ease((p-.25)/.39),output=ease((p-.67)/.33);
 return {left:128+144*travel,right:512-144*travel,y:111+55*rise,wire:ease(p),inputOpacity:1-ease((p-.59)/.11),resultY:204+44*output,resultOpacity:output};
}
export function PaperArchitecture({gateway=false}:{gateway?:boolean}){
 return <div className="fl-machine-art" role="img" aria-label="An illustrated program transforming input values into a result">
  <div className="fl-art-top"><span>THE EXECUTION MODEL</span><span>01 / PROGRAM FLOW</span></div>
  <svg viewBox="0 0 640 330" aria-hidden="true">
   <g fill="none" stroke="#c4ccc4" strokeWidth="1"><path d="M32 30H608M32 300H608"/><path d="M32 30V300M608 30V300" strokeDasharray="2 6"/></g>
   <g stroke="#aab7af" fill="none" strokeWidth="1.2"><path d="M128 111V166H272M512 111V166H368M320 204V248"/><path d="M264 160L272 166L264 172M376 160L368 166L376 172"/></g>
   <g className="fl-art-input fl-art-left" transform="translate(128 72)">
    <rect x="-45" y="-27" width="90" height="66" rx="4" fill="#ffffff" stroke="#92a296"/><text x="0" y="-5" textAnchor="middle" fontSize="11" fill="#4b6054">INPUT A</text><text x="0" y="23" textAnchor="middle" fontSize="27" fontWeight="700" fill="#172922">3</text>
   </g>
   <g className="fl-art-input fl-art-right" transform="translate(512 72)">
    <rect x="-45" y="-27" width="90" height="66" rx="4" fill="#ffffff" stroke="#92a296"/><text x="0" y="-5" textAnchor="middle" fontSize="11" fill="#4b6054">INPUT B</text><text x="0" y="23" textAnchor="middle" fontSize="27" fontWeight="700" fill="#172922">4</text>
   </g>
   <path className="fl-art-wire" pathLength="1" d="M128 111V166H272M512 111V166H368M320 204V248" stroke="#275744" strokeWidth="2.8" fill="none" strokeDasharray="1"/>
   <g><rect x="272" y="128" width="96" height="76" rx="4" fill="#234e3c"/><text x="320" y="148" textAnchor="middle" fontSize="10" fill="#dcece0">EXECUTE</text><text x="320" y="179" textAnchor="middle" fontSize="25" fontFamily="monospace" fill="#fff">a+b</text></g>
   <g><rect x="259" y="248" width="122" height="52" rx="4" fill="#d8e8d9" stroke="#72967d"/><text x="282" y="269" fontSize="10" fill="#405a48">OUTPUT</text><text x="345" y="282" textAnchor="middle" fontSize="31" fontWeight="700" fill="#172922">7</text></g>
   <circle className="fl-art-packet" cx="128" cy="111" r="5.5" fill="#b94830"/>
   <circle className="fl-art-packet-b" cx="512" cy="111" r="5.5" fill="#b94830"/>
   <circle className="fl-art-result-packet" cx="320" cy="248" r="5.5" fill="#b94830"/>
  </svg>
  <div className="fl-art-bottom"><code>result = 3 + 4</code><span>{gateway?"UNDERSTAND → BUILD":"INPUT → PROCESS → OUTPUT"}</span></div>
 </div>;
}
export function DecisionMachine(){
 const [n,setN]=useState(4),[phase,setPhase]=useState(0);
 const root=useRef<HTMLDivElement>(null),sequence=useRef(0);
 const cleanup=useRef<()=>void>(()=>{});
 const even=n%2===0;
 useEffect(()=>()=>{sequence.current++;cleanup.current();},[]);
 function reset(v:number){sequence.current++;cleanup.current();setN(v);setPhase(0);const r=root.current;if(r){r.querySelector(".fl-packet")?.setAttribute("transform","translate(45 115)");r.querySelector(".fl-run-line")?.setAttribute("stroke-dashoffset","1");}}
 async function run(){
  const r=root.current;if(!r)return;cleanup.current();const token=++sequence.current;
  const packet=r.querySelector<SVGGElement>(".fl-packet"),path=r.querySelector<SVGPathElement>(".fl-run-line");
  if(!packet||!path)return;
  packet.setAttribute("transform","translate(45 115)");path.setAttribute("stroke-dashoffset","1");
  setPhase(1);
  const finish=()=>{if(token!==sequence.current)return;packet.setAttribute("transform","translate(550 "+(even?42:188)+")");path.setAttribute("stroke-dashoffset","0");setPhase(3);};
  if(!window.matchMedia||window.matchMedia("(prefers-reduced-motion: reduce)").matches){finish();return;}
  try{
   const {gsap}=await import("gsap");
   if(token!==sequence.current)return;
   if(typeof path.getTotalLength!=="function"){finish();return;}
   const length=path.getTotalLength(),cursor={p:0};
   const tl=gsap.timeline({onComplete:finish});
   cleanup.current=()=>tl.kill();
   let last=1;
   tl.to(cursor,{p:1,duration:1.65,ease:"power1.inOut",onUpdate:()=>{
    if(token!==sequence.current)return;
    const pt=path.getPointAtLength(cursor.p*length);
    packet.setAttribute("transform","translate("+pt.x+" "+pt.y+")");
    path.setAttribute("stroke-dashoffset",String(1-cursor.p));
    const next=cursor.p>.42?2:1;if(last!==next){last=next;setPhase(next);}
   }});
  }catch{finish();}
 }
 const route="M45 115H330H430V"+(even?42:188)+"H550";
 return <div ref={root} className="fl-decision">
  <div className="fl-machine-head"><span>EXPERIMENT 01 / IF ELSE</span><span>CHOOSE INPUT</span></div>
  <div className="fl-inputs">{[3,4,7,8].map(v=><button type="button" key={v} aria-pressed={n===v} onClick={()=>reset(v)}>{v}</button>)}<button type="button" className="fl-run" disabled={phase===1||phase===2} onClick={()=>void run()}>Execute <ArrowRight size={16}/></button><button type="button" aria-label="Reset decision" onClick={()=>reset(n)}><RotateCcw size={16}/></button></div>
  <svg viewBox="0 0 620 236" className="fl-decision-svg" aria-label="A number follows the even or odd branch of a conditional">
   <g stroke="#c7d2c7" strokeWidth="1" fill="none"><path d="M45 115H330H430V42H550M430 115V188H550"/><path d="M20 28H600M20 224H600" strokeDasharray="2 6"/></g>
   <path className="fl-run-line" d={route} pathLength="1" stroke="#e14430" strokeWidth="3" fill="none" strokeDasharray="1" strokeDashoffset={phase===3?0:1}/>
   <rect x="117" y="87" width="110" height="56" fill="#fffdf4" stroke="#a6b3a6"/>
   <text x="172" y="105" textAnchor="middle" fontSize="10" fill="#526458" fontFamily="monospace">INPUT</text><text x="172" y="128" textAnchor="middle" fontSize="19" fill="#172922" fontFamily="monospace">n = {n}</text>
   <path d="M330 52L391 115L330 178L269 115Z" fill={phase>=2?"#dce6ff":"#fffdf4"} stroke="#899e90"/>
   <text x="330" y="111" textAnchor="middle" fontSize="16" fontFamily="monospace" fill="#172922">n % 2</text><text x="330" y="129" textAnchor="middle" fontSize="13" fill="#40594b" fontFamily="monospace">== 0?</text>
   <text x="443" y="30" fontSize="11" fill="#526458" fontFamily="monospace">TRUE</text><text x="443" y="208" fontSize="11" fill="#526458" fontFamily="monospace">FALSE</text>
   {[true,false].map(b=><g key={String(b)}><rect x="501" y={(b?42:188)-24} width="99" height="48" fill={phase===3&&even===b?"#d2ead6":"#fffdf4"} stroke="#a6b3a6"/><text x="550" y={b?42:188} dominantBaseline="central" textAnchor="middle" fontSize="15" fontWeight="700" fill="#172922">{b?"EVEN":"ODD"}</text></g>)}
   <g className="fl-packet" transform="translate(45 115)"><circle r="17" fill="#284cdd"/><text fill="#fff" textAnchor="middle" dominantBaseline="central" fontSize="14" fontWeight="700">{n}</text></g>
  </svg>
  <div className="fl-machine-result" aria-live="polite"><span>{phase===0?"Choose a number and execute.":phase===1?"Store the input in n.":phase===2?n+" % 2 = "+n%2+". Follow the "+(even?"true":"false")+" branch.":n+" is "+(even?"even":"odd")+". You just executed a conditional."}</span><code>{phase>=2?n+" % 2 = "+n%2:"n = "+n}</code></div>
 </div>;
}


export function useFirstLineMotion(root:RefObject<HTMLDivElement>,ready:boolean,gateway=false){
 useEffect(()=>{
  const el=root.current;if(!el||!ready||typeof window.matchMedia!=="function")return;
  const reduce=window.matchMedia("(prefers-reduced-motion: reduce)");
  let disposed=false,loading=false,stop:(()=>void)|undefined;
  function reset(){stop?.();stop=undefined;}
  async function setup(){
   if(disposed||reduce.matches||loading||stop)return;loading=true;
   try{
    const {gsap}=await import("gsap");if(disposed||reduce.matches)return;
    const plugin=gateway?null:await import("gsap/ScrollTrigger");
    if(disposed||reduce.matches)return;if(plugin)gsap.registerPlugin(plugin.ScrollTrigger);
    const context=gsap.context(()=>{
     const wire=el.querySelector(".fl-art-wire"),a=el.querySelector(".fl-art-packet"),b=el.querySelector(".fl-art-packet-b"),c=el.querySelector(".fl-art-result-packet");
     if(wire&&a&&b&&c){
      // A single execution sequence; no artwork moves over the copy.
      const cursor={p:0};
      function pose(){
       const f=machineFrame(cursor.p);
       gsap.set(a,{attr:{cx:f.left,cy:f.y},opacity:f.inputOpacity});
       gsap.set(b,{attr:{cx:f.right,cy:f.y},opacity:f.inputOpacity});
       gsap.set(c,{attr:{cy:f.resultY},opacity:f.resultOpacity});
       gsap.set(wire,{strokeDashoffset:1-f.wire});
      }
      pose();
      gsap.to(cursor,{p:1,duration:1.55,ease:"none",onUpdate:pose});
     }
     if(plugin&&!gateway){
      el.querySelectorAll<SVGPathElement>(".fl-architecture-line").forEach(path=>{
       const section=path.closest("section");if(!section)return;
       gsap.fromTo(path,{strokeDashoffset:1},{strokeDashoffset:0,ease:"none",scrollTrigger:{trigger:section,start:"top 90%",end:"center center",scrub:.35}});
      });
     }
    },el);
    stop=()=>context.revert();
   }catch{reset();}finally{loading=false;}
  }
  const change=()=>{if(reduce.matches)reset();else void setup();};
  reduce.addEventListener?.("change",change);void setup();
  return()=>{disposed=true;reduce.removeEventListener?.("change",change);reset();};
 },[root,ready,gateway]);
}
