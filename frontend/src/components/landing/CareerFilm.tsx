import {useLayoutEffect,useRef,type CSSProperties} from "react";
import {Link} from "react-router-dom";
import {ArrowDown,ArrowRight} from "lucide-react";
import {gsap} from "gsap";
import {ScrollTrigger} from "gsap/ScrollTrigger";
import CareerWorld,{type FilmDriver} from "./CareerWorld";
import "./CareerFilm.css";

const scenes=[
 {index:"01",eyebrow:"THE STARTING POINT",lines:["Your degree.","Your future."],description:"From your first semester to placement season, build the skills that make you ready for what comes next.",accent:"#60ddc6",tags:["Computational thinking","C / C++ / Python / Java"]},
 {index:"02",eyebrow:"THE WORK THAT MATTERS",lines:["Don't just","know. Do."],description:"Understand the concepts, put them into practice, and find out where you still need to improve.",accent:"#ff8cbd",tags:["DSA & core CS","Practice & assessments"]},
 {index:"03",eyebrow:"THE NEXT OPPORTUNITY",lines:["Make your","next move."],description:"Prepare toward your chosen companies with a study plan that adapts to your time and recorded progress.",accent:"#ffd17b",tags:["Company preparation","Personalized planning"]}
] as const;

function WorldFallback(){
 return <svg className="cf-fallback" viewBox="0 0 660 600" aria-hidden="true">
 <defs><pattern id="cf-grid" width="32" height="32" patternUnits="userSpaceOnUse"><path d="M32 0H0V32" stroke="#aebedc" strokeOpacity=".10" fill="none"/></pattern><linearGradient id="cf-ground" x1="0" x2="1" y1="0" y2="1"><stop stopColor="#354765"/><stop offset="1" stopColor="#19243a"/></linearGradient></defs>
 <rect width="660" height="600" fill="url(#cf-grid)" opacity=".7"/>
 <g className="cf-fallback-scene cf-fallback-0">
  <ellipse cx="360" cy="494" rx="258" ry="49" fill="#0c1325" opacity=".6"/>
  <path d="M97 376L317 492L598 333L378 218Z" fill="url(#cf-ground)" stroke="#659bba" strokeWidth="2"/>
  <path d="M97 376V402L317 518V492Z" fill="#173c41"/><path d="M317 492V518L598 359V333Z" fill="#116a64"/>
  <path d="M196 353L321 420L467 335L343 269Z" fill="#e8be8c" stroke="#18263a" strokeWidth="2"/>
  <path d="M196 353V371L321 438V420Z" fill="#a58263"/><path d="M321 420V438L467 353V335Z" fill="#c59a69"/>
  {[0,1,2,3].map(i=><g key={i} transform={`translate(${222+i*30} ${305+i*16})`}><path d="M0 0L16-9V-112L0-103Z" fill="#ffe8bf"/><path d="M16-9L27-2V-105L16-112Z" fill="#af9476"/></g>)}
  <path d="M179 224L320 298L477 208L335 133Z" fill="#54d8c4" stroke="#102e3c" strokeWidth="2"/>
  <path d="M179 224V248L320 322V298Z" fill="#217c78"/><path d="M320 298V322L477 232V208Z" fill="#2aa99a"/>
  <path d="M261 139L334 177L410 134L337 95Z" fill="#1b273e" stroke="#9ab0c5" strokeWidth="2"/><path d="M297 158V180L334 199L372 178V156" fill="#293952"/><path d="M409 135V183" stroke="#ffc16a" strokeWidth="4"/>
  <g fill="#6ce4c4"><circle cx="154" cy="299" r="20"/><circle cx="510" cy="305" r="26"/></g><g stroke="#ffe8bf" strokeWidth="5"><path d="M154 319V348"/><path d="M510 329V359"/></g>
 </g>
 <g className="cf-fallback-scene cf-fallback-1">
  <path d="M94 388L310 505L599 341L383 225Z" fill="url(#cf-ground)" stroke="#b4a0ea" strokeWidth="2"/><path d="M310 505V531L599 367V341Z" fill="#875477"/>
  <path d="M208 342L380 433L507 360L335 269Z" fill="#ffe8bf"/>
  <path d="M205 114L459 133V312L205 293Z" fill="#111827" stroke="#b9a8ff" strokeWidth="8"/>
  <g fill="none" strokeWidth="10" strokeLinecap="round"><path d="M228 151L309 157" stroke="#60ddc6"/><path d="M251 182L408 194" stroke="#ffd17b"/><path d="M228 214L339 222" stroke="#ff8cbd"/><path d="M251 246L385 256" stroke="#b9a8ff"/></g>
  <path d="M306 306V343L363 370L383 359V320Z" fill="#b9a8ff"/>
  <path d="M183 361L365 457L475 394L294 298Z" fill="#ff8cbd" stroke="#302641" strokeWidth="2"/>
  {Array.from({length:18},(_,i)=><path key={i} d="M0 0L19 10L32 2L13-8Z" transform={`translate(${202+(i%6)*24+Math.floor(i/6)*24} ${366+(i%6)*13-Math.floor(i/6)*15})`} fill={i%5===0?"#ffd17b":"#fff4e7"}/>)}
 </g>
 <g className="cf-fallback-scene cf-fallback-2">
  <path d="M94 400L310 516L599 352L383 236Z" fill="url(#cf-ground)" stroke="#ffd17b" strokeWidth="2"/><path d="M310 516V541L599 377V352Z" fill="#9b7241"/>
  {Array.from({length:7},(_,i)=><g key={i} transform={`translate(${i*20} ${-i*26})`}><path d="M190 408L312 473L377 436L256 371Z" fill={i%2?"#ffc86e":"#ffe9bf"}/><path d="M312 473V489L377 452V436Z" fill="#b08c55"/></g>)}
  <path d="M290 318V151L456 57L456 224" fill="none" stroke="#60ddc6" strokeWidth="29" strokeLinejoin="round"/><path d="M306 309V159L442 82" fill="none" stroke="#b5f0d6" strokeWidth="5"/>
  <circle cx="366" cy="190" r="53" fill="none" stroke="#ff8cbd" strokeWidth="17"/><circle cx="420" cy="161" r="53" fill="none" stroke="#ffd17b" strokeWidth="17"/>
  <path d="M474 119L506 95M491 95H506V111" fill="none" stroke="#ffe8bf" strokeWidth="5" strokeLinecap="round"/>
 </g>
 </svg>
}

export default function CareerFilm({start,cta}:{start:string;cta:string}){
 const root=useRef<HTMLElement>(null),stage=useRef<HTMLDivElement>(null);
 const driver=useRef<FilmDriver>({progress:0});
 useLayoutEffect(()=>{
  const section=root.current,pin=stage.current;
  if(!section||!pin||!window.matchMedia)return;
  gsap.registerPlugin(ScrollTrigger);
  const mm=gsap.matchMedia();
  mm.add("(min-width: 900px) and (min-height: 660px) and (prefers-reduced-motion: no-preference)",()=>{
   section.classList.add("cf-cinematic");
   const ctx=gsap.context(()=>{
    const panels=gsap.utils.toArray<HTMLElement>(".cf-panel");
    const graphics=gsap.utils.toArray<SVGGElement>(".cf-fallback-scene");
    const labels=gsap.utils.toArray<HTMLElement>(".cf-indicator-step");
    gsap.set(panels.slice(1),{opacity:0,y:26});
    gsap.set(graphics.slice(1),{opacity:0});
    gsap.set(labels.slice(1),{opacity:.35});
    gsap.set(".cf-meter-fill",{scaleX:0,transformOrigin:"left center"});
    const tl=gsap.timeline({defaults:{ease:"none"},scrollTrigger:{trigger:section,start:"top top",end:()=>"+="+Math.round(window.innerHeight*2.65),pin,scrub:.45,anticipatePin:1,invalidateOnRefresh:true}});
    tl.to(driver.current,{progress:0,duration:.38,onUpdate:()=>driver.current.draw?.()},0);
    const cuts=[{at:.38,from:0,to:1,color:"#241d3b"},{at:1.58,from:1,to:2,color:"#142f37"}];
    cuts.forEach(({at,from,to,color})=>{
     tl.to(driver.current,{progress:to,duration:1.0,ease:"power2.inOut",onUpdate:()=>driver.current.draw?.()},at)
       .to(panels[from],{y:-46,opacity:0,duration:.35,ease:"power2.in"},at)
       .fromTo(panels[to],{y:46,opacity:0},{y:0,opacity:1,duration:.55,ease:"power3.out",immediateRender:false},at+.45)
       .to(graphics[from],{opacity:0,x:-65,scale:1.12,duration:.5,transformOrigin:"50% 50%"},at)
       .fromTo(graphics[to],{opacity:0,x:65,scale:.88},{opacity:1,x:0,scale:1,duration:.65,immediateRender:false,transformOrigin:"50% 50%"},at+.35)
       .to(pin,{backgroundColor:color,duration:1},at)
       .to(labels[from],{opacity:.35,duration:.3},at+.35)
       .to(labels[to],{opacity:1,duration:.3},at+.35);
    });
    tl.to(driver.current,{progress:2,duration:.36,onUpdate:()=>driver.current.draw?.()},2.58);
    tl.to(".cf-meter-fill",{scaleX:1,duration:2.94,ease:"none"},0);
   },section);
   return()=>{ctx.revert();section.classList.remove("cf-cinematic");driver.current.progress=0;driver.current.draw?.()};
  });
  mm.add("(max-width: 899px) and (min-height: 650px) and (prefers-reduced-motion: no-preference)",()=>{
   section.classList.add("cf-mobile-motion");
   const ctx=gsap.context(()=>{
    const graphics=gsap.utils.toArray<SVGGElement>(".cf-fallback-scene");
    const panels=gsap.utils.toArray<HTMLElement>(".cf-panel");
    for(let i=1;i<3;i++){
     const tl=gsap.timeline({defaults:{ease:"none"},scrollTrigger:{trigger:panels[i],start:"top 80%",end:"top 45%",scrub:.25}});
     tl.fromTo(graphics[i-1],{opacity:1,x:0,scale:1},{opacity:0,x:-42,scale:1.09,transformOrigin:"50% 50%",immediateRender:false},0)
       .fromTo(graphics[i],{opacity:0,x:42,scale:.9},{opacity:1,x:0,scale:1,transformOrigin:"50% 50%",immediateRender:false},.15);
    }
    gsap.fromTo(panels[0].querySelectorAll("h1 span"),{y:18,opacity:.55},{y:0,opacity:1,duration:.6,stagger:.08,clearProps:"transform,opacity"});
   },section);
   return()=>{ctx.revert();section.classList.remove("cf-mobile-motion")};
  });
  return()=>mm.revert();
 },[]);
 return <section ref={root} className="cf-film" id="career-film" aria-label="From campus to career">
  <div ref={stage} className="cf-stage">
   <div className="cf-grid" aria-hidden="true"/>
   <div className="cf-shell">
    <div className="cf-scenes">{scenes.map((scene,i)=><article className={"cf-panel cf-panel-"+i} key={scene.index} style={{"--scene-accent":scene.accent} as CSSProperties}>
     <p className="cf-kicker"><span>{scene.index} / 03</span>{scene.eyebrow}</p>
     {i===0?<h1>{scene.lines.map((line,j)=><span key={line} className={j===1?"cf-accent":""}>{line}</span>)}</h1>:<h2>{scene.lines.map((line,j)=><span key={line} className={j===1?"cf-accent":""}>{line}</span>)}</h2>}
     <p className="cf-description">{scene.description}</p><div className="cf-tags">{scene.tags.map(tag=><span key={tag}>{tag}</span>)}</div>
    </article>)}</div>
    <div className="cf-visual"><CareerWorld driver={driver}/><WorldFallback/><div className="cf-coordinate" aria-hidden="true"><span>BOUNTYCODE / WORLD 01</span><span>THE JOURNEY</span></div></div>
    <div className="cf-actions"><Link className="cf-cta" to={start}>{cta}<ArrowRight size={20}/></Link><a className="cf-skip-film" href="#journey">Explore the platform <ArrowDown size={16}/></a></div>
   </div>
   <div className="cf-indicator" aria-hidden="true"><div className="cf-indicator-labels">{["Campus","Build","Career"].map((label,i)=><span className="cf-indicator-step" key={label}><b>0{i+1}</b> {label}</span>)}</div><div className="cf-meter"><div className="cf-meter-fill"/></div><span className="cf-scroll-hint">SCROLL TO TRAVEL <ArrowDown size={13}/></span></div>
  </div>
 </section>;
}
