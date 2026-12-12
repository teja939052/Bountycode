import { useEffect,useLayoutEffect,useRef,useState } from "react";
import { Link } from "react-router-dom";
import { ArrowDown,ArrowRight,ArrowUpRight,Menu,X,Check } from "lucide-react";
import { gsap } from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import { BrandIdentity } from "../components/brand/BrandIdentity";
import { MemoryTheatre } from "../components/landing/MemoryTheatre";
import GoogleOneTap from "../components/landing/GoogleOneTap";
import useAuthStore from "../store/authStore";
import { sampleSession } from "../components/landing/studioModel";
import "./LaunchLanding.css";
import "./BountyEditorial.css";

const companies=["TCS","Infosys","Wipro","Accenture","Cognizant","Capgemini","HCLTech","Tech Mahindra"];
function useFeedback<T extends HTMLElement>(value:unknown){
 const ref=useRef<T>(null);
 useLayoutEffect(()=>{
  if(!ref.current||!window.matchMedia||window.matchMedia("(prefers-reduced-motion: reduce)").matches)return;
  const ctx=gsap.context(()=>gsap.fromTo(ref.current,{opacity:.65,y:5},{opacity:1,y:0,duration:.25,clearProps:"opacity,transform"}),ref);
  return()=>ctx.revert();
 },[value]);
 return ref;
}
function CompanyStudio({start}:{start:string}) {
  const [company,setCompany]=useState(companies[0]);
  const ref=useFeedback<HTMLDivElement>(company);
  return <div className="bs-company-studio">
    <div className="bs-company-select" aria-label="Example company goal">{companies.map((c,i)=><button key={c} aria-pressed={company===c} onClick={()=>setCompany(c)}><small>{String(i+1).padStart(2,"0")}</small>{c}<ArrowUpRight size={16}/></button>)}</div>
    <div className="bs-blueprint" ref={ref}>
      <span className="bs-tag">EXAMPLE / TARGET SELECTED</span><h3>{company}</h3><p>Build a common foundation, then explore role-specific preparation inside your workspace.</p>
      <div className="bs-blueprint-path">{["Common foundations","Pattern practice","Company & role preparation","Review and retest"].map((label,i)=><div key={label}><span>{String(i+1).padStart(2,"0")}</span>{label}</div>)}</div>
      <Link className="bs-primary" to={start==="/dashboard"?"/prepare?area=companies":start}>Explore preparation <ArrowRight size={18}/></Link>
      <small className="bs-note">Illustrative path, not a verified company exam blueprint or employer endorsement.</small>
    </div>
  </div>;
}
function PlanStudio() {
  const [minutes,setMinutes]=useState(45);
  const items=sampleSession(minutes);
  return <div className="bs-planner">
    <div className="bs-plan-top"><div><span className="bs-tag">YOUR TIME / YOUR PACE</span><h3>Today's study session</h3></div><strong>{minutes}<small> min</small></strong></div>
    <label className="bs-range">Available study time<input type="range" min={15} max={90} step={15} value={minutes} onChange={e=>setMinutes(Number(e.target.value))}/><span><small>15 min</small><small>90 min</small></span></label>
    <div className="bs-plan-bar" aria-hidden="true">{items.map((item,i)=><span key={item.label} style={{flex:item.minutes,background:["#216c54","#d6b264","#a9c7ef"][i]}}/>)}</div>
    <div className="bs-plan-list">{items.map((item,i)=><div key={item.label}><span>{String(i+1).padStart(2,"0")}</span><b>{item.label}</b><strong>{item.minutes} min</strong></div>)}</div>
    <small className="bs-note">Sample allocation only. Your signed-in planner uses your actual learning evidence and availability.</small>
  </div>;
}

const disciplines=[
 ["01","Computational thinking","Learn to break problems into steps, before learning a language.","CT"],
 ["02","Programming","C, C++, Python and Java. Follow the code as it changes memory.","{ }"],
 ["03","Problem solving","Arrays, trees, graphs and the patterns connecting them.","DS"],
 ["04","Core CS","Understand databases, operating systems and computer networks.","CS"],
 ["05","Placement preparation","Aptitude, reasoning, verbal skills and company-focused practice.","OA"]
];
export default function LaunchLanding(){
 const root=useRef<HTMLDivElement>(null),user=useAuthStore(s=>s.user),[menu,setMenu]=useState(false);
 const start=user?"/dashboard":"/register";
 useLayoutEffect(()=>{
  if(!window.matchMedia)return;
  gsap.registerPlugin(ScrollTrigger);
  const mm=gsap.matchMedia();
  mm.add("(prefers-reduced-motion: no-preference)",()=>{
   const ctx=gsap.context(()=>{
    gsap.timeline({defaults:{ease:"power3.out"}})
     .fromTo(".be-headline span",{yPercent:90,opacity:.35},{yPercent:0,opacity:1,duration:.75,stagger:.09,clearProps:"transform,opacity"})
     .fromTo(".be-intro-copy",{y:9,opacity:.6},{y:0,opacity:1,duration:.45,clearProps:"transform,opacity"},"-.4")
     .fromTo(".be-theatre-wrap",{y:20,opacity:.65},{y:0,opacity:1,duration:.62,clearProps:"transform,opacity"},"-.5");
    gsap.utils.toArray<HTMLElement>("[data-editorial-reveal]").forEach(el=>gsap.fromTo(el,{y:18,opacity:.6},{y:0,opacity:1,duration:.55,clearProps:"transform,opacity",scrollTrigger:{trigger:el,start:"top 93%",once:true}}));
    gsap.fromTo(".be-road-line",{scaleY:0},{scaleY:1,ease:"none",scrollTrigger:{trigger:".be-road",start:"top 80%",end:"bottom 45%",scrub:true}});
   },root);
   return()=>ctx.revert();
  });
  return()=>mm.revert();
 },[]);
 useEffect(()=>{if(!menu)return;const close=(e:KeyboardEvent)=>{if(e.key==="Escape")setMenu(false)};window.addEventListener("keydown",close);return()=>window.removeEventListener("keydown",close)},[menu]);
 return <div ref={root} className="be-site">
  <a className="be-skip" href="#be-main">Skip to content</a><GoogleOneTap/>
  <header className="be-header"><nav aria-label="Main navigation" className="be-bound be-nav">
   <BrandIdentity/><div className={"be-nav-links"+(menu?" be-open":"")}><a href="#learn" onClick={()=>setMenu(false)}>Curriculum</a><a href="#companies" onClick={()=>setMenu(false)}>Placements</a><a href="#planner" onClick={()=>setMenu(false)}>Study plan</a><Link to="/pricing" onClick={()=>setMenu(false)}>Pricing</Link>{!user&&<Link className="be-mobile-login" to="/login">Sign in</Link>}</div>
   <div className="be-nav-actions">{!user&&<Link className="be-login" to="/login">Sign in</Link>}<Link className="be-button be-button-small" to={start}>{user?"Dashboard":"Join BountyCode"}<ArrowUpRight size={16}/></Link><button className="be-menu" aria-label={menu?"Close navigation":"Open navigation"} aria-expanded={menu} onClick={()=>setMenu(v=>!v)}>{menu?<X/>:<Menu/>}</button></div>
  </nav></header>
  <main id="be-main">
   <section className="be-hero be-bound">
    <div className="be-masthead"><span><i/> ENGINEERING, MADE UNDERSTANDABLE.</span><span>01 / THE EXPERIENCE</span></div>
    <div className="be-intro"><h1 className="be-headline"><span>See how</span><span>code <em>thinks.</em></span></h1><div className="be-intro-copy"><p>Don't just read an algorithm. Change the input, watch what happens in memory, and discover why the answer works.</p><div><Link className="be-button" to={start}>{user?"Open your workspace":"Start learning"}<ArrowRight size={19}/></Link><a className="be-plain" href="#learn">What you'll learn <ArrowDown size={16}/></a></div></div></div>
    <div className="be-theatre-wrap"><MemoryTheatre/><aside className="be-annotation"><span>01 — TRY IT YOURSELF</span><p>Pick a number.<br/>Make a decision.<br/>Watch the search change.</p><small>No signup needed for this example.</small></aside></div>
   </section>
   <section className="be-method" data-editorial-reveal><div className="be-bound"><span>THE DIFFERENCE</span><h2>Knowing the answer<br/>is not <em>understanding it.</em></h2><p>Learn the idea, predict what happens, run through it, then test yourself without help. Revisit the gaps that your practice reveals.</p><div className="be-method-flow">{["Understand","Predict","Apply","Assess","Repair"].map((n,i)=><div key={n}><small>0{i+1}</small><strong>{n}</strong>{i<4&&<ArrowRight size={18}/>}</div>)}</div></div></section>
   <section className="be-curriculum be-bound" id="learn"><div className="be-section-intro" data-editorial-reveal><span>02 / CURRICULUM</span><h2>From first principles<br/>to your first offer.</h2><p>A connected curriculum for engineering students, not a scattered collection of questions.</p></div><div className="be-road"><div className="be-road-line" aria-hidden="true"/>{disciplines.map(([n,title,description,symbol])=><article data-editorial-reveal key={n}><span className="be-road-number">{n}</span><div><h3>{title}</h3><p>{description}</p></div><span className="be-road-symbol" aria-hidden="true">{symbol}</span></article>)}</div><Link to={start} className="be-button">Explore your learning path <ArrowUpRight size={18}/></Link></section>
   <section id="companies" className="be-bound be-section"><div className="be-section-intro" data-editorial-reveal><span>03 / CAREER DIRECTION</span><h2>Prepare for the<br/>company you want.</h2><p>Build transferable skills first, then practise toward a target role.</p></div><div className="bs-shell be-embedded" data-editorial-reveal><CompanyStudio start={start}/></div></section>
   <section id="planner" className="be-bound be-section be-plan"><div className="be-section-intro" data-editorial-reveal><span>04 / THE DAILY WORK</span><h2>Make every study<br/>session count.</h2><p>Plan around your available time. Use recorded evidence to revisit what needs attention.</p><div className="be-plan-proof"><Check size={18}/> Independent assessments and targeted revision</div></div><div className="bs-shell be-embedded" data-editorial-reveal><PlanStudio/></div></section>
   <section className="be-end"><div className="be-bound"><p>THE FIRST STEP IS YOURS.</p><h2>Make it click.</h2><Link className="be-button" to={start}>{user?"Continue learning":"Start your journey"} <ArrowRight size={20}/></Link></div></section>
  </main>
  <footer className="be-bound be-footer"><BrandIdentity/><span>Built for engineering students.</span><div><Link to="/pricing">Pricing</Link><Link to="/terms">Terms</Link><Link to="/privacy">Privacy</Link></div></footer>
 </div>
}
