import {useEffect,useId,useRef,useState,type RefObject} from "react";
import {ArrowRight,RotateCcw} from "lucide-react";

const count=10;
export function paperGeometry(fold:number){
 const f=Math.max(0,Math.min(1,fold));
 const vertices=Array.from({length:count+1},(_,i)=>{
  const x=62+i*61, z=(i%2?1:0)*72*f, drift=Math.sin(i*.7)*24*f;
  const top=66+Math.sin(i*.43)*29*f, bottom=397+Math.cos(i*.56)*22*f;
  return {a:[x-z*.62,top-z*.45+drift],b:[x-z*.62,bottom-z*.45+drift]};
 });
 const panels=Array.from({length:count},(_,i)=>{
  const a=vertices[i],b=vertices[i+1];
  return [a.a,b.a,b.b,a.b].map(p=>p.join(",")).join(" ");
 });
 const mid=vertices.map((v,i)=>[v.a[0],v.a[1]+(v.b[1]-v.a[1])*(.48+Math.sin(i*.66)*.12*f)]);
 const thread=[[0,mid[0][1]],...mid,[760,mid[mid.length-1][1]]].map(p=>p.join(",")).join(" ");
 return {panels,thread};
}
const tones=["#d1d8ce","#fffdf4","#bccac1","#eeeae0","#cbd5c9","#fdfbf2","#aebfb5","#f1eee5","#d4dbcf","#fffdf4"];
export function PaperArchitecture({gateway=false}:{gateway?:boolean}){
 const geometry=paperGeometry(1);
 const uid=useId().replace(/:/g,"");
 return <svg className={"fl-paper-art"+(gateway?" fl-gateway-art":"")} viewBox="0 0 760 470" role="img" aria-label={gateway?"An origami gateway joined by a continuous red line":"Folded paper architecture joined by a continuous red line"}>
  <defs><pattern id={uid+"ruling"} width="14" height="14" patternUnits="userSpaceOnUse"><path d="M0 14H14" stroke="#51675b" strokeOpacity=".14" strokeWidth=".7"/></pattern>
   <clipPath id={uid+"paper"}>{geometry.panels.map((p,i)=><polygon data-fl-clip={i} key={i} points={p}/>)}</clipPath></defs>
  <g className="fl-paper-shadow" fill="#20382a" opacity=".10" transform="translate(9 15)">{geometry.panels.map((p,i)=><polygon data-fl-shadow={i} key={i} points={p}/>)}</g>
  {geometry.panels.map((p,i)=><polygon className="fl-fold-panel" data-fl-panel={i} key={i} points={p} fill={tones[i]} stroke="#7f9183" strokeWidth=".7"/>)}
  <g clipPath={"url(#"+uid+"paper)"}><rect width="760" height="470" fill={"url(#"+uid+"ruling)"}/>
   <g className="fl-paper-type" fontFamily="Arial,sans-serif" fontWeight="800" fontSize="156" fill="#284cdd" opacity=".86">
    <text x="84" y="237">{"{"}</text><text x="285" y="327" fill="#172922">if</text><text x="482" y="211" fill="#284cdd">{"}"}</text>
   </g>
   <text x="128" y="357" fontFamily="monospace" fontSize="13" letterSpacing="3" fill="#40594b">INPUT / REASON / OUTPUT</text>
  </g>
  <polyline className="fl-paper-thread" points={geometry.thread} pathLength="1" fill="none" stroke="#e14430" strokeWidth="3.2" strokeLinejoin="round"/>
  <g fill="#56685d" fontFamily="monospace" fontSize="11"><text x="65" y="445">FIG. 01 — THE FIRST LINE</text><text x="693" y="445" textAnchor="end">FOLD / FORM / LOGIC</text></g>
 </svg>;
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
  const el=root.current;
  if(!el||!ready||!window.matchMedia)return;
  const mq=window.matchMedia("(prefers-reduced-motion: reduce)");
  let disposed=false,loading=false,clean:(()=>void)|undefined;
  const q=(s:string)=>Array.from(el.querySelectorAll<HTMLElement|SVGElement>(s));
  function reset(){clean?.();clean=undefined;}
  async function start(){
   if(disposed||mq.matches||clean||loading)return;loading=true;
   try{
    const {gsap}=await import("gsap");
    if(disposed||mq.matches)return;
    const plugin=gateway?null:await import("gsap/ScrollTrigger");
    if(disposed||mq.matches)return;
    if(plugin)gsap.registerPlugin(plugin.ScrollTrigger);
    const ctx=gsap.context(()=>{
     const paper=q(".fl-paper-art")[0];
     if(paper){
      const panels=Array.from(paper.querySelectorAll<SVGPolygonElement>("[data-fl-panel]"));
      const clips=Array.from(paper.querySelectorAll<SVGPolygonElement>("[data-fl-clip]"));
      const shadows=Array.from(paper.querySelectorAll<SVGPolygonElement>("[data-fl-shadow]"));
      const thread=paper.querySelector<SVGPolylineElement>(".fl-paper-thread");
      const state={fold:gateway?0:0.25};
      function pose(fold:number){const frame=paperGeometry(fold);for(let i=0;i<panels.length;i++){panels[i].setAttribute("points",frame.panels[i]);clips[i]?.setAttribute("points",frame.panels[i]);shadows[i]?.setAttribute("points",frame.panels[i]);}thread?.setAttribute("points",frame.thread);}
      pose(state.fold);
      const intro=gsap.timeline({defaults:{ease:"power3.inOut"}});
      intro.to(state,{fold:1,duration:1.15,onUpdate:()=>pose(state.fold)},0);
      if(thread)intro.fromTo(thread,{strokeDashoffset:1},{strokeDashoffset:0,duration:1.4},.1);
      if(!gateway&&plugin&&window.matchMedia("(min-width: 851px)").matches){
       const hero=el.querySelector<HTMLElement>(".fl-hero");
       if(hero){
        // The same sheet flattens as the reader moves into the decision chapter.
        const scroll={fold:1};
        gsap.to(scroll,{fold:.07,ease:"none",onUpdate:()=>{if(intro.isActive()){intro.kill();if(thread)thread.style.strokeDashoffset="0";}pose(scroll.fold);},scrollTrigger:{trigger:hero,start:"top top",end:"bottom 35%",scrub:.35},immediateRender:false});
       }
      }
      // Restore procedural geometry on media change or route teardown.
      return ()=>{pose(1);thread?.style.removeProperty("stroke-dashoffset");};
     }
    },el);
    clean=()=>ctx.revert();
    if(!gateway){
      const more=gsap.context(()=>{
       q(".fl-thread-segment").forEach(line=>gsap.fromTo(line,{scaleY:.08},{scaleY:1,transformOrigin:"top",ease:"none",scrollTrigger:{trigger:line.parentElement!,start:"top 90%",end:"bottom 55%",scrub:.35}}));
       q(".fl-architecture-line").forEach(path=>gsap.fromTo(path,{strokeDashoffset:1},{strokeDashoffset:0,ease:"none",scrollTrigger:{trigger:path.closest("section")!,start:"top 85%",end:"center center",scrub:.35}}));
      },el);const prior=clean;clean=()=>{more.revert();prior?.();};
    }
    plugin?.ScrollTrigger.refresh();
   }catch{reset();}
   finally{loading=false;}
  }
  function change(){if(mq.matches)reset();else void start();}
  mq.addEventListener?.("change",change);void start();
  return ()=>{disposed=true;mq.removeEventListener?.("change",change);reset();};
 },[root,ready,gateway]);
}
