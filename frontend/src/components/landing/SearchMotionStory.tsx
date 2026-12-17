import {useCallback,useEffect,useRef,useState} from "react";
import {ArrowLeft,ArrowRight} from "lucide-react";
import {shelf} from "./launchModel";
import {storyStates,storyLast,storyCopy,storyFrame,STORY_TARGET} from "./searchChoreography";

export default function SearchMotionStory({ready}:{ready:boolean}){
 const root=useRef<HTMLElement>(null),steps=useRef<HTMLDivElement>(null);
 const tiles=useRef<Array<SVGGElement|null>>([]);
 const value=useRef(0),phaseRef=useRef(0);
 const [phase,setPhase]=useState(0);
 const drive=useRef<(step:number)=>void>(()=>{});
 const draw=useCallback((p:number)=>{
  value.current=p;
  tiles.current.forEach((tile,i)=>{
   if(!tile)return;const a=storyFrame(p,i);
   tile.setAttribute("transform","translate("+a.x+" "+a.y+") scale("+a.scale+")");
   tile.dataset.tone=a.tone;
  });
  const next=Math.max(0,Math.min(storyLast,Math.round(p)));
  if(next!==phaseRef.current){phaseRef.current=next;setPhase(next);}
 },[]);
 useEffect(()=>{
  const el=root.current,rows=steps.current;
  if(!el||!rows)return;
  let cancelled=false,cleanup=()=>{},manual=(n:number)=>draw(n);
  drive.current=manual;
  const mq=typeof window.matchMedia==="function"?window.matchMedia("(prefers-reduced-motion: reduce)"):null;
  let stop=()=>{},loading=false;
  function reset(){stop();stop=()=>{};manual=n=>draw(n);drive.current=manual;delete el!.dataset.storyMotion;}
  async function setup(){
   if(!ready||cancelled||mq?.matches||loading)return;
   loading=true;
   try{
    const [{gsap},{ScrollTrigger}]=await Promise.all([import("gsap"),import("gsap/ScrollTrigger")]);
    if(cancelled||mq?.matches)return;
    gsap.registerPlugin(ScrollTrigger);
    const mm=gsap.matchMedia();
    stop=()=>mm.revert();
    mm.add({wide:"(min-width: 1000px) and (min-height: 700px)",small:"(max-width: 999px), (max-height: 699px)"},context=>{
     const desktop=Boolean(context.conditions?.wide);
     let tween:ReturnType<typeof gsap.to>|undefined;
     const state={p:value.current};
     const stations=Array.from(rows.querySelectorAll<HTMLElement>("[data-story-step]"));
     el.dataset.storyMotion=desktop?"scroll":"manual";
     if(desktop&&stations.length>1){
      state.p=0;
      tween=gsap.to(state,{p:storyLast,ease:"none",onUpdate:()=>draw(state.p),
       scrollTrigger:{trigger:stations[0],endTrigger:stations[stations.length-1],start:"center center",end:"center center",scrub:.4, invalidateOnRefresh:true}});
      manual=n=>{stations[n]?.scrollIntoView({behavior:"smooth",block:"center"});};
     }else{
      manual=n=>{tween?.kill();state.p=value.current;tween=gsap.to(state,{p:n,duration:.5,ease:"power2.inOut",onUpdate:()=>draw(state.p)});};
     }
     drive.current=manual;
     return ()=>{tween?.scrollTrigger?.kill();tween?.kill();delete el.dataset.storyMotion;drive.current=n=>draw(n);};
    },el);
   }catch{reset();}
   finally{loading=false;}
  }
  function preference(){reset();if(!mq?.matches)void setup();}
  mq?.addEventListener?.("change",preference);
  void setup();
  cleanup=()=>{mq?.removeEventListener?.("change",preference);reset();};
  return ()=>{cancelled=true;cleanup();};
 },[ready,draw]);
 const copy=storyCopy(phase);
 return <section ref={root} className="fb-motion-story bs-bound" aria-labelledby="fb-story-title">
  <div className="fb-chapter-index"><span>INTERLUDE / A PATTERN IN MOTION</span><span>SCROLL OR EXPLORE</span><i className="fb-chapter-rule" aria-hidden="true"/></div>
  <h2 id="fb-story-title">Same numbers.<br/><em>Less uncertainty.</em></h2>
  <p className="fb-story-lead">Follow one search from twelve possibilities to one answer. The objects stay the same; the algorithm changes what matters.</p>
  <div className="fb-story-layout">
   <div className="fb-story-stage">
    <div className="fb-story-hud"><span>THE SEARCH MACHINE</span><b>TARGET {STORY_TARGET}</b></div>
    <svg className="fb-story-svg" viewBox="0 0 620 280" aria-hidden="true">
     <path d="M22 192H598" stroke="#b7c9eb" strokeDasharray="4 5"/>
     <text x="24" y="22" className="fb-story-caption">CANDIDATES</text><text x="24" y="207" className="fb-story-caption">ELIMINATED / MEMORY</text>
     {shelf.map((n,i)=>{const p=storyFrame(0,i);return <g key={n} ref={node=>{tiles.current[i]=node}} className="fb-story-tile" data-tone={p.tone} transform={"translate("+p.x+" "+p.y+") scale("+p.scale+")"}>
       <rect width="78" height="44" rx="5"/><text x="39" y="22" className="fb-story-number" dominantBaseline="central" textAnchor="middle">{n}</text>
       <text x="39" y="57" className="fb-story-index" textAnchor="middle">{String(i).padStart(2,"0")}</text>
      </g>})}
    </svg>
    <div className="fb-story-readout"><span>STEP {phase+1} / {storyStates.length}</span><strong>{copy.detail}</strong></div>
    <div className="fb-story-controls" aria-label="Search story controls">
     <button type="button" aria-label="Previous story step" disabled={phase===0} onClick={()=>drive.current(phase-1)}><ArrowLeft size={17}/></button>
     {storyStates.map((_,i)=><button type="button" key={i} aria-label={"Show story step "+(i+1)} aria-pressed={phase===i} onClick={()=>drive.current(i)}>{i+1}</button>)}
     <button type="button" aria-label="Next story step" disabled={phase===storyLast} onClick={()=>drive.current(phase+1)}><ArrowRight size={17}/></button>
    </div>
    <p className="fb-story-current">{copy.title} {copy.copy}</p>
   </div>
   <div ref={steps} className="fb-story-steps">
    {storyStates.map((_,i)=>{const c=storyCopy(i);return <article className="fb-story-step" data-story-step={i} key={i} data-current={i===phase?"yes":"no"}>
     <span>0{i+1} / {c.detail}</span><h3>{c.title}</h3><p>{c.copy}</p>
    </article>})}
   </div>
  </div>
 </section>;
}
