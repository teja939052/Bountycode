import { lazy, Suspense, useEffect, useLayoutEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowDown, ArrowRight, ArrowUpRight, Check, ChevronRight, Menu, Pause, Play, RotateCcw, X } from "lucide-react";
import { gsap } from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import { BountyTriquetra } from "../components/brand/BountyTriquetra";
import useAuthStore from "../store/authStore";
import { compare, initialSearch, shelf } from "../components/landing/launchModel";
import { sampleSession, languages, examples } from "../components/landing/studioModel";
import CaptainConcept from "../components/learning/CaptainConcept";
import "./LaunchLanding.css";

const Orbit = lazy(() => import("../components/landing/LearningOrbit"));
const stages = [
  { label: "01 / Understand", title: "Make it click.", copy: "See why a concept works before writing the code.", color: "#597a6c" },
  { label: "02 / Practice", title: "Make it yours.", copy: "Recognize a pattern, try it, and learn from the result.", color: "#ca9850" },
  { label: "03 / Prepare", title: "Make it count.", copy: "Connect what you learn to your placement goals.", color: "#4c6c91" },
];
const companies = ["TCS", "Infosys", "Wipro", "Accenture", "Cognizant", "Capgemini", "HCLTech", "Tech Mahindra"];
const areas = [
  ["01", "Programming", "Variables, control flow, functions and OOP."],
  ["02", "Data structures", "Arrays, strings, trees and reusable problem-solving patterns."],
  ["03", "Aptitude & reasoning", "Quantitative, logical and verbal preparation."],
  ["04", "Core computer science", "SQL, DBMS, operating systems and networks."],
];
function Brand() {
  return <Link to="/" className="bs-brand" aria-label="BountyCode home"><BountyTriquetra size={38} color="#163e35"/><span>bounty<strong>code</strong><i>.</i></span></Link>;
}
function useFeedback<T extends HTMLElement>(value: unknown) {
  const ref = useRef<T>(null);
  useEffect(() => {
    const el = ref.current;
    if (!el || window.matchMedia?.("(prefers-reduced-motion: reduce)")?.matches) return;
    let active = true;
    let animation: { cancel: () => void } | undefined;
    void import("animejs").then(({ animate }) => {
      if (active) animation = animate(el, { opacity: [0.7, 1], translateY: [5, 0], duration: 300, ease: "outQuad" });
    }).catch(() => {});
    return () => { active = false; animation?.cancel(); el.style.removeProperty("opacity"); el.style.removeProperty("transform"); };
  }, [value]);
  return ref;
}
function SearchLab() {
  const [target, setTarget] = useState(77);
  const [state, setState] = useState(initialSearch);
  const feedback = useFeedback<HTMLDivElement>(state);
  return <div className="bs-lab">
    <div className="bs-window"><span><i/><i/><i/></span><span>LAB / 01</span><span>Binary search</span></div>
    <div className="bs-lab-body">
      <div className="bs-lab-heading"><div><span className="bs-tag">PATTERN / DIVIDE & CONQUER</span><h3>Find the number.</h3></div><label>Target <select value={target} onChange={e => { setTarget(Number(e.target.value)); setState(initialSearch()); }}>{[...shelf,17].map(n => <option key={n} value={n}>{n}</option>)}</select></label></div>
      <p>Every comparison removes half of the remaining search space (approximately).</p>
      <div className="bs-array" aria-label="Sorted array">{shelf.map((n,i) => <div key={n} className={["bs-cell", i<state.lo||i>state.hi?"is-discarded":"", state.mid===i?"is-middle":"", state.found&&state.mid===i?"is-found":""].join(" ")}><small>{String(i).padStart(2,"0")}</small><b>{n}</b></div>)}</div>
      <div ref={feedback} className="bs-feedback" aria-live="polite"><span>{state.found ? "Found at index "+state.mid+"." : state.finished ? "Target not present." : state.mid === null ? "Start with the full sorted array." : "Compared "+shelf[state.mid]+". Keep indices "+state.lo+"–"+state.hi+"."}</span><strong>{state.count} comparisons</strong></div>
      <div className="bs-lab-actions"><button className="bs-primary" disabled={state.finished} onClick={()=>setState(s=>compare(target,s))}>Compare middle <ChevronRight size={18}/></button><button className="bs-secondary" onClick={()=>setState(initialSearch())}><RotateCcw size={16}/> Reset</button></div>
      <small className="bs-note">Interactive sample · no account or progress credit required.</small>
    </div>
  </div>;
}
function LanguageStudio() {
  const [language,setLanguage]=useState<(typeof languages)[number]>("Python");
  const [answer,setAnswer]=useState<number|null>(null);
  const ref=useFeedback<HTMLDivElement>(language);
  return <div className="bs-code">
    <div className="bs-code-tabs" aria-label="Sample programming language">{languages.map(l=><button key={l} aria-pressed={language===l} onClick={()=>{setLanguage(l);setAnswer(null)}}>{l}</button>)}</div>
    <div ref={ref}><pre aria-label={language+" sample code"}><code>{examples[language]}</code></pre></div>
    <div className="bs-predict"><strong>What will this print?</strong><div>{[3,6,10].map(n=><button key={n} aria-pressed={answer===n} onClick={()=>setAnswer(n)}>{n}</button>)}</div><p aria-live="polite">{answer===null?"Predict the output before checking.":answer===6?"Exactly. 0 + 1 + 2 + 3 = 6.":"Try again: the loop visits 0, 1, 2 and 3."}</p></div>
  </div>;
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
export default function LaunchLanding() {
  const root=useRef<HTMLDivElement>(null);
  const user=useAuthStore(s=>s.user);
  const start=user?"/dashboard":"/register";
  const [mode,setMode]=useState(0),[paused,setPaused]=useState(false),[menu,setMenu]=useState(false);
  const stageRef=useFeedback<HTMLDivElement>(mode);
  useLayoutEffect(()=>{
    if (!window.matchMedia) return;
    gsap.registerPlugin(ScrollTrigger);
    const mm=gsap.matchMedia();
    mm.add("(prefers-reduced-motion: no-preference)",()=>{
      const ctx=gsap.context(()=>{
        gsap.timeline({defaults:{ease:"power3.out",duration:.7}}).fromTo("[data-bs-intro]",{y:32,opacity:0},{y:0,opacity:1,stagger:.12,clearProps:"all"}).fromTo(".bs-hero-art",{scale:.95,opacity:0},{scale:1,opacity:1,clearProps:"all"},"<.18");
        gsap.utils.toArray<HTMLElement>("[data-bs-reveal]").forEach(el=>{
          gsap.fromTo(el,{y:28,opacity:.55},{y:0,opacity:1,duration:.65,ease:"power2.out",clearProps:"all",scrollTrigger:{trigger:el,start:"top 92%",once:true}});
        });
        gsap.utils.toArray<HTMLElement>(".bs-section-index").forEach(el=>{
          gsap.fromTo(el,{x:-12},{x:0,ease:"none",scrollTrigger:{trigger:el,start:"top bottom",end:"top 35%",scrub:true}});
        });
      },root);
      return ()=>ctx.revert();
    });
    return ()=>mm.revert();
  },[]);
  const nav=[["Learning","#learning"],["Company prep","#companies"],["Daily plan","#planner"],["Online compiler","/compiler"]];
  return <div className="bs-shell" ref={root}>
    <a className="bs-skip" href="#bs-main">Skip to content</a>
    <header className="bs-header"><nav aria-label="Main navigation" className="bs-bound bs-nav"><Brand/><div className={"bs-nav-links "+(menu?"is-open":"")}>{nav.map(([label,url])=><a key={url} href={url} onClick={()=>setMenu(false)}>{label}</a>)}</div><div className="bs-nav-actions">{!user&&<Link className="bs-signin" to="/login">Sign in</Link>}<Link className="bs-primary" to={start}>{user?"Dashboard":"Get started"} <ArrowUpRight size={16}/></Link><button className="bs-menu" aria-label={menu?"Close navigation":"Open navigation"} aria-expanded={menu} onClick={()=>setMenu(v=>!v)}>{menu?<X/>:<Menu/>}</button></div></nav></header>
    <main id="bs-main">
      <section className="bs-hero bs-bound">
        <div className="bs-hero-copy"><span className="bs-tag" data-bs-intro><i/> THE PLACEMENT LEARNING STUDIO</span><h1 data-bs-intro>Learn to think.<br/><em>Not just code.</em></h1><p data-bs-intro>From your first line of code to company-focused preparation. Understand the ideas, practise the patterns, and know what to work on next.</p><div className="bs-hero-actions" data-bs-intro><Link to={start} className="bs-primary">{user?"Continue learning":"Start learning"} <ArrowRight size={20}/></Link><Link to="/demo/journey" className="bs-secondary"><Play size={17}/> Try the interactive demo</Link></div><div className="bs-hero-meta" data-bs-intro><span>01 — LEARN</span><span>02 — PRACTICE</span><span>03 — PREPARE</span></div></div>
        <div className="bs-hero-art"><div className="bs-art-top"><span>FIG. 01 / THE LEARNING ORBIT</span><button className="bs-motion" aria-pressed={paused} aria-label={paused?"Resume orbit motion":"Pause orbit motion"} onClick={()=>setPaused(p=>!p)}>{paused?<Play size={17}/>:<Pause size={17}/>}</button></div><div className="bs-orbit-stage"><div className="bs-orbit-grid"/><Suspense fallback={<div className="bs-orbit-loading"><BountyTriquetra size={150} color="#326951"/></div>}><Orbit mode={mode} paused={paused}/></Suspense><span className="bs-coordinate bs-coordinate-a">A / CONCEPT</span><span className="bs-coordinate bs-coordinate-b">B / PATTERN</span><span className="bs-coordinate bs-coordinate-c">C / GOAL</span></div><div className="bs-stage-tabs" aria-label="Learning stages">{stages.map((s,i)=><button key={s.label} aria-pressed={mode===i} onClick={()=>setMode(i)}><i style={{background:s.color}}/>{s.label}</button>)}</div><div className="bs-stage-caption" ref={stageRef}><strong>{stages[mode].title}</strong><p>{stages[mode].copy}</p></div></div>
      </section>
      <div className="bs-index-strip"><div className="bs-bound"><span>THE BOUNTYCODE METHOD</span><div>Understand <ArrowRight size={15}/> Apply <ArrowRight size={15}/> Refine</div><a href="#learning">Explore the studio <ArrowDown size={16}/></a></div></div>
      <section id="learning" className="bs-section bs-bound"><div className="bs-section-index"><span>01</span> THE LEARNING STUDIO</div><div className="bs-section-head" data-bs-reveal><h2>Make the invisible<br/><em>visible.</em></h2><p>Algorithms aren't just lines on a screen. Move through an actual example, see why it works, and build intuition before independent practice.</p></div><div className="bs-learning-grid"><div data-bs-reveal><div className="bs-editorial-note"><span>01 / EXPERIMENT</span><h3>Less memorising.<br/>More discovering.</h3><p>Choose a target and work through the search. The result comes from the algorithm, not a prerecorded animation.</p><Link to="/demo/journey" className="bs-text-link">Explore more concepts <ArrowUpRight size={18}/></Link></div><CaptainConcept title="Binary search" content={"Imagine finding a word in a dictionary. You open somewhere in the middle, not at page one.\n\nCompare the middle value with your target. Because the array is sorted, one side can be eliminated.\n\nRepeat on the remaining range until the target is found or the range becomes empty."}/></div><div data-bs-reveal><SearchLab/></div></div></section>
      <section className="bs-language-band"><div className="bs-bound bs-language-grid"><div data-bs-reveal><span className="bs-tag">02 / FROM IDEA TO CODE</span><h2>Four languages.<br/><em>One way to think.</em></h2><p>Choose C, C++, Python or Java. Learn the idea, then understand how your language expresses it.</p><Link to="/demo/journey" className="bs-text-link">Discover the learning experience <ArrowUpRight size={18}/></Link></div><div data-bs-reveal><LanguageStudio/></div></div></section>
      <section className="bs-compiler-band"><div className="bs-bound bs-compiler-grid"><div data-bs-reveal><span className="bs-tag"><i/> POWERED BY BOUNTYFORGE</span><h2>Write it.<br/><em>Run it.</em></h2><p>A free online compiler for classroom labs, quick experiments and the first step toward placement-ready practice. No installation. No signup.</p><div className="bs-compiler-langs"><span>C</span><span>C++</span><span>Python</span><span>Java</span></div><Link to="/compiler" className="bs-primary">Open the online compiler <ArrowUpRight size={18}/></Link></div><div className="bs-compiler-card" data-bs-reveal><div className="bs-window"><span><i/><i/><i/></span><span>BOUNTYFORGE / LOCAL PRACTICE</span></div><div className="bs-compiler-lines" aria-hidden="true"><b><em>01</em> <strong>int</strong> main() &#123;</b><b><em>02</em> &nbsp; printf(<mark>"hello, world"</mark>);</b><b><em>03</em> &nbsp; <strong>return</strong> 0;</b><b><em>04</em> &#125;</b></div><div className="bs-compiler-output"><span>OUTPUT</span><strong>hello, world</strong><small>Runs in an isolated browser runtime</small></div></div></div></section>
      <section id="companies" className="bs-section bs-bound"><div className="bs-section-index"><span>02</span> COMPANY PREPARATION</div><div className="bs-section-head" data-bs-reveal><h2>Don't prepare<br/><em>without a direction.</em></h2><p>Choose the companies you want to prepare for. Build transferable skills first, then focus on role-specific preparation rather than starting over for every employer.</p></div><div data-bs-reveal><CompanyStudio start={start}/></div><div className="bs-area-list" data-bs-reveal>{areas.map(([num,title,copy])=><article key={num}><span>{num}</span><h3>{title}</h3><p>{copy}</p></article>)}</div></section>
      <section id="planner" className="bs-planning-band"><div className="bs-bound bs-planning-grid"><div data-bs-reveal><div className="bs-section-index"><span>03</span> THE DAILY PLAN</div><h2>Small steps.<br/><em>Real progress.</em></h2><p>Set aside the time you have, learn something new, apply it and revisit what needs attention. Your progress should reflect what you actually understand.</p><div className="bs-proof"><Check size={20}/> Learn before independent assessment</div><div className="bs-proof"><Check size={20}/> Review and retest based on evidence</div><Link to={start} className="bs-text-link">Open your learning workspace <ArrowUpRight size={18}/></Link></div><div data-bs-reveal><PlanStudio/></div></div></section>
      <section className="bs-end bs-bound" data-bs-reveal><div className="bs-end-mark" aria-hidden="true"><BountyTriquetra size="100%" color="#b8d3c0"/></div><div><span className="bs-tag">THE NEXT MOVE IS YOURS</span><h2>Start with<br/>understanding.</h2><p>Build the skills behind the answers.</p></div><div className="bs-end-actions"><Link to={start} className="bs-primary">{user?"Open dashboard":"Start my journey"} <ArrowRight size={20}/></Link><Link to="/demo/journey" className="bs-secondary">Try the demo first <ArrowUpRight size={17}/></Link></div></section>
    </main>
    <footer className="bs-footer bs-bound"><Brand/><span>Made for engineering students. Built around understanding.</span><div><Link to="/pricing">Pricing</Link><Link to="/terms">Terms</Link><Link to="/privacy">Privacy</Link></div></footer>
  </div>;
}
