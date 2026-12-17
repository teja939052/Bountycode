import { useEffect, useRef, useState } from "react";
import { usePublicMotion } from "../components/landing/usePublicMotion";
import SearchMotionStory from "../components/landing/SearchMotionStory";
import {useSearchCursor} from "../components/landing/useSearchCursor";
import Link from "../components/landing/PublicLink";
import { ArrowRight, ArrowUpRight, Check, ChevronRight, Menu, RotateCcw, X } from "lucide-react";
import useAuthStore from "../store/authStore";
import GoogleOneTap from "../components/landing/GoogleOneTap";
import { compare, initialSearch, shelf } from "../components/landing/launchModel";
import { sampleSession, languages, examples } from "../components/landing/studioModel";
import "./Fieldbook.css";

const companies = ["TCS", "Infosys", "Wipro", "Accenture", "Cognizant", "Capgemini", "HCLTech", "Tech Mahindra"];
const areas = [
  ["01", "Programming", "Variables, control flow, functions and OOP."],
  ["02", "Data structures", "Arrays, strings, trees and reusable problem-solving patterns."],
  ["03", "Aptitude & reasoning", "Quantitative, logical and verbal preparation."],
  ["04", "Core computer science", "SQL, DBMS, operating systems and networks."],
];
function Brand() {
  return (
    <Link to="/" className="bs-brand" aria-label="BountyCode home">
      <img className="bs-brand-mark" src="/bountycode-knot.png" width={112} height={103} alt="" />
      <span className="bs-wordmark" aria-hidden="true"><span className="bs-element">Bo</span>unty<span className="bs-element">Co</span>de</span>
    </Link>
  );
}
function ProofPress() {
  // This is the actual trace of the example loop, not a decorative progress meter.
  const trace=Array.from({length:4},(_,i)=>({i,before:i*(i-1)/2,after:i*(i+1)/2}));
  return <figure className="fb-proof-press" aria-label="Execution trace of a loop adding zero through three">
    <figcaption><span>FIG. 02 / THE PROOF PRESS</span><span>total += i</span></figcaption>
    <div className="fb-press-intro"><h3>Watch an idea<br/><em>accumulate.</em></h3><p>Four passes through the same instruction. Follow the ink as each value becomes part of the result.</p></div>
    <div className="fb-impressions">
      {trace.map(({i,before,after})=><div className="fb-impression" key={i}>
        <div className="fb-impression-head"><span>PASS 0{i+1}</span><span>i = {i}</span></div>
        <div className="fb-imprint" aria-label={before+" plus "+i+" equals "+after}>
          <div className="fb-imprint-before"><small>BEFORE</small><b>{before}</b></div>
          <span className="fb-imprint-add">+{i}</span>
          <div className="fb-imprint-after"><small>AFTER</small><b>{after}</b></div>
        </div>
        <div className="fb-press-ruler" aria-hidden="true">{Array.from({length:6},(_,k)=><i key={k} className={k<before?"retained":k<after?"added":""}/>)}</div>
        <div className="fb-press-thread" aria-hidden="true"><i/></div>
      </div>)}
    </div>
    <div className="fb-press-result"><span>0 + 1 + 2 + 3</span><span className="fb-proof-stamp">= 6 <Check size={18} aria-hidden="true"/></span></div>
  </figure>;
}
function SearchLab() {
  const [target, setTarget] = useState(77);
  const [state, setState] = useState(initialSearch);
  const arrayRef=useRef<HTMLDivElement>(null);
  useSearchCursor(arrayRef,state);
  const trail=Array.from({length:state.count}).reduce<ReturnType<typeof compare>[]>((steps)=>[...steps,compare(target,steps[steps.length-1]??initialSearch())],[]);
  return <div className="bs-lab">
    <div className="bs-window"><span><i/><i/><i/></span><span>EXPERIMENT 01</span><span>Binary search</span></div>
    <div className="bs-lab-body">
      <div className="bs-lab-heading"><div><span className="bs-tag">PATTERN / DIVIDE & CONQUER</span><h3>Find the number.</h3></div><label>Target <select value={target} onChange={e => { setTarget(Number(e.target.value)); setState(initialSearch()); }}>{[...shelf,17].map(n => <option key={n} value={n}>{n}</option>)}</select></label></div>
      <p>Choose a target. Each comparison cuts down the remaining search space.</p>
      <div ref={arrayRef} className="bs-array" aria-label="Sorted array"><div className="fb-search-cursor" hidden aria-hidden="true"><i/><i/><i/><i/></div>{shelf.map((n,i) => <div key={n} className={["bs-cell", i<state.lo||i>state.hi?"is-discarded":"", state.mid===i?"is-middle":"", state.found&&state.mid===i?"is-found":""].join(" ")}><small>{String(i).padStart(2,"0")}</small><b>{n}</b></div>)}</div>
      <div className="fb-range-diagram" aria-label={"Remaining search space: "+(state.finished&&!state.found?0:Math.max(0,state.hi-state.lo+1))+" of "+shelf.length+" values"}>
        <span>SEARCH SPACE</span><div className="fb-range-track" aria-hidden="true">{shelf.map((n,i)=><i key={n} className={state.finished&&!state.found||i<state.lo||i>state.hi?"excluded":state.mid===i?"current":"remaining"}/>)}</div>
        <strong>{state.finished&&!state.found?0:Math.max(0,state.hi-state.lo+1)}/{shelf.length}</strong>
      </div>
      <div className="bs-feedback" aria-live="polite"><span>{state.found ? "Found at index "+state.mid+"." : state.finished ? "Target not present." : state.mid === null ? "Start with the full sorted array." : "Compared "+shelf[state.mid]+". Keep indices "+state.lo+"–"+state.hi+"."}</span><strong>{state.count} comparisons</strong></div>
      <div className="fb-search-trail" aria-label="Comparison history"><span>TRACE</span>{trail.length===0?<small>Ready for first comparison</small>:trail.map((step,i)=><span className="fb-trace-value" key={i}>{step.mid===null?"—":shelf[step.mid]}{i<trail.length-1&&<ArrowRight size={12} aria-hidden="true"/>}</span>)}</div>
      <div className="bs-lab-actions"><button className="bs-primary" disabled={state.finished} onClick={()=>setState(s=>compare(target,s))}>Compare middle <ChevronRight size={18}/></button><button className="bs-secondary" onClick={()=>setState(initialSearch())}><RotateCcw size={16}/> Reset</button></div>
      <small className="bs-note">Interactive sample · no account or progress credit required.</small>
    </div>
  </div>;
}
function LanguageStudio() {
  const [language,setLanguage]=useState<(typeof languages)[number]>("Python");
  const [answer,setAnswer]=useState<number|null>(null);
  return <div className="bs-code">
    <div className="bs-code-tabs" aria-label="Sample programming language">{languages.map(l=><button key={l} aria-pressed={language===l} onClick={()=>{setLanguage(l);setAnswer(null)}}>{l}</button>)}</div>
    <div key={language} className="fb-code-imprint"><pre aria-label={language+" sample code"}><code>{examples[language]}</code></pre></div>
    <div className="bs-predict"><strong>What will this print?</strong><div>{[3,6,10].map(n=><button key={n} aria-pressed={answer===n} onClick={()=>setAnswer(n)}>{n}</button>)}</div><p aria-live="polite">{answer===null?"Predict the output before checking.":answer===6?"Exactly. 0 + 1 + 2 + 3 = 6.":"Try again: the loop visits 0, 1, 2 and 3."}</p></div>
  </div>;
}
function CompanyStudio({start}:{start:string}) {
  const [company,setCompany]=useState(companies[0]);
  return <div className="bs-company-studio">
    <div className="bs-company-select" aria-label="Example company goal">{companies.map((c,i)=><button key={c} aria-pressed={company===c} onClick={()=>setCompany(c)}><small>{String(i+1).padStart(2,"0")}</small>{c}<ArrowUpRight size={16}/></button>)}</div>
    <div className="bs-blueprint">
      <span className="bs-tag">EXAMPLE / TARGET SELECTED</span><h3 key={company} className="fb-company-imprint">{company}</h3><p>Build a common foundation, then explore role-specific preparation inside your workspace.</p>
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
    <div className="bs-plan-bar" aria-hidden="true">{items.map((item,i)=><span key={item.label} style={{flex:item.minutes,background:["#2447ce","#6cbfa4","#b7a0e9"][i]}}/>)}</div>
    <div className="bs-plan-list">{items.map((item,i)=><div key={item.label}><span>{String(i+1).padStart(2,"0")}</span><b>{item.label}</b><strong>{item.minutes} min</strong></div>)}</div>
    <small className="bs-note">Sample allocation only. Your signed-in planner uses your actual learning evidence and availability.</small>
  </div>;
}

export default function LaunchLanding() {
  const user=useAuthStore(s=>s.user);
  const start=user?"/dashboard":"/register";
  const [menu,setMenu]=useState(false);
  const motionRoot=useRef<HTMLDivElement>(null);
  const [ready,setReady]=useState(()=>!document.getElementById("bc-convergence"));
  useEffect(()=>{
    const end=()=>setReady(true);
    document.addEventListener("bountycode:convergence-end",end);
    if(!document.getElementById("bc-convergence"))end();
    return ()=>document.removeEventListener("bountycode:convergence-end",end);
  },[]);
  usePublicMotion(motionRoot,ready,"landing");
  const nav=[["The method","#learning"],["Your targets","#companies"],["Daily plan","#planner"]];
  return <div ref={motionRoot} className="fieldbook bs-shell fb-spectrum" data-public-route="home" data-fb-ready={ready?"yes":"no"}>
    <a className="bs-skip" href="#bs-main">Skip to content</a>
    {ready&&<GoogleOneTap/>}
    <header className="bs-header"><div className="fb-reading-progress" aria-hidden="true"><i/></div><nav className="bs-bound bs-nav" aria-label="Main navigation">
      <Brand/><div className={"bs-nav-links "+(menu?"is-open":"")} id="field-nav">{nav.map(([label,url])=><a key={url} href={url} onClick={()=>setMenu(false)}>{label}</a>)}{!user&&<Link className="bs-mobile-signin" to="/login">Sign in</Link>}</div>
      <div className="bs-nav-actions">{!user&&<Link className="bs-signin" to="/login">Sign in</Link>}<Link className="bs-primary" to={start}>{user?"Dashboard":"Get started"}<ArrowUpRight size={17}/></Link><button className="bs-menu" aria-controls="field-nav" aria-label={menu?"Close navigation":"Open navigation"} aria-expanded={menu} onClick={()=>setMenu(v=>!v)}>{menu?<X/>:<Menu/>}</button></div>
    </nav></header>
    <main id="bs-main">
      <section className="bs-bound fb-hero">
        <div className="fb-edition"><span>THE ENGINEER'S FIELDBOOK</span><span>01 — LEARN BY DOING</span></div><div className="fb-spectrum-rule" aria-hidden="true">{["#2447ce","#83d6bc","#c7b8f5","#ffb49e"].map(c=><i key={c} style={{background:c}}/>)}</div>
        <h1><span className="fb-hero-mask"><span className="fb-hero-word">Learn to think.</span></span><br/><em className="fb-title-ink">Then build.<svg viewBox="0 0 600 30" preserveAspectRatio="none" aria-hidden="true"><path d="M3 24C154 8 367 1 597 10" pathLength="1" fill="none" stroke="currentColor" strokeWidth="2.2" vectorEffect="non-scaling-stroke"/></svg></em></h1>
        <div className="fb-hero-grid">
          <div className="fb-intro"><p>Understand programming from the inside out. Practise the patterns. Prepare for the companies you want to join.</p><Link className="bs-primary" to={start}>{user?"Continue learning":"Start learning"} <ArrowRight size={21}/></Link><a className="fb-text-link" href="#learning">See how it works ↓</a>
            <div className="fb-margin"><span className="fb-pencil" aria-hidden="true">↳</span><div><b>Not another video course.</b><p>Try the experiment. Every click performs a real comparison.</p></div></div>
          </div>
          <SearchLab/>
        </div>
      </section>
      <div className="fb-method" aria-label="How BountyCode works"><div className="bs-bound">{["Understand","Practise","Prove","Improve"].map((s,i)=><div key={s}><small>0{i+1}</small><b>{s}</b>{i<3&&<ArrowRight size={19} aria-hidden="true"/>}</div>)}</div></div>
      <SearchMotionStory ready={ready}/>
      <section id="learning" className="bs-bound fb-chapter fb-ink-chapter">
        <div className="fb-chapter-index"><span>01 / THE METHOD</span><span>FROM IDEA TO CODE</span><i className="fb-chapter-rule" aria-hidden="true"/></div>
        <div className="fb-chapter-grid"><div><h2>One idea.<br/><em>Four languages.</em></h2><p>Learn what the program does before you worry about syntax. Switch languages, predict the output, then check your understanding.</p><Link className="fb-text-link" to={start}>Explore learning <ArrowUpRight size={16}/></Link></div><LanguageStudio/></div>
        <ProofPress/><div className="fb-subjects">{areas.map(([num,title,copy])=><article key={num}><small>{num}</small><h3>{title}</h3><p>{copy}</p></article>)}</div>
      </section>
      <section id="companies" className="fb-target fb-ink-chapter"><div className="bs-bound fb-chapter"><div className="fb-chapter-index"><span>02 / THE DESTINATION</span><span>PLACEMENT PREPARATION</span><i className="fb-chapter-rule" aria-hidden="true"/></div><div className="fb-section-head"><h2>Give your ambition<br/><em>a direction.</em></h2><p>Choose a company to explore a sample pathway. Start with transferable skills, then prepare for the role.</p></div><CompanyStudio start={start}/></div></section>
      <section id="planner" className="bs-bound fb-chapter fb-ink-chapter"><div className="fb-chapter-index"><span>03 / THE PRACTICE</span><span>MAKE TIME COUNT</span><i className="fb-chapter-rule" aria-hidden="true"/></div><div className="fb-chapter-grid"><div><h2>Small steps.<br/><em>Real progress.</em></h2><p>Adjust the time you have. See how a balanced study session might fit your day.</p><div className="fb-check"><Check size={19}/> Learn before independent assessment</div><div className="fb-check"><Check size={19}/> Review weaknesses and retest</div><Link to={start} className="fb-text-link">Open your workspace <ArrowUpRight size={16}/></Link></div><PlanStudio/></div></section>
      <section className="fb-end fb-ink-chapter"><div className="bs-bound"><span className="fb-end-index">THE NEXT PAGE IS YOURS.</span><div className="fb-final-engraving" aria-hidden="true"><svg viewBox="0 0 360 250" fill="none"><path pathLength="1" d="M12 236V65L126 12H348V184L234 236Z M12 65H234V236 M234 65L348 12 M126 12V184L234 236 M126 184H348" stroke="currentColor" strokeWidth="1.3"/><path pathLength="1" d="M40 90H204V210H40Z M65 115H180V185H65Z M91 137H154V164H91Z M154 150H305V52" stroke="currentColor" strokeWidth="1.5"/><path pathLength="1" d="M296 61L305 52L314 61" stroke="currentColor" strokeWidth="1.5"/></svg></div><h2>Make it<br/><em>make sense.</em></h2><Link className="bs-primary" to={start}>{user?"Open dashboard":"Begin your journey"} <ArrowRight size={20}/></Link></div></section>
    </main>
    <footer className="bs-bound bs-footer"><Brand/><span>Built for engineering students.</span><div><Link to="/pricing">Pricing</Link><Link to="/terms">Terms</Link><Link to="/privacy">Privacy</Link></div></footer>
  </div>;
}
