import { useEffect, useRef, useState } from "react";
import {useSearchCursor} from "../components/landing/useSearchCursor";
import Link from "../components/landing/PublicLink";
import { ArrowRight, ArrowUpRight, Check, ChevronRight, Menu, RotateCcw, X } from "lucide-react";
import useAuthStore from "../store/authStore";
import GoogleOneTap from "../components/landing/GoogleOneTap";
import { compare, initialSearch, shelf } from "../components/landing/launchModel";
import { sampleSession, languages, examples } from "../components/landing/studioModel";
import "./Fieldbook.css";
import "./FirstLine.css";
import {PaperArchitecture,DecisionMachine,useFirstLineMotion} from "../components/landing/FirstLineMotion";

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


export default function LaunchLanding(){
 const user=useAuthStore(s=>s.user),start=user?"/dashboard":"/register";
 const [menu,setMenu]=useState(false),root=useRef<HTMLDivElement>(null);
 const [ready,setReady]=useState(()=>!document.getElementById("bc-convergence"));
 useEffect(()=>{const end=()=>setReady(true);document.addEventListener("bountycode:convergence-end",end);if(!document.getElementById("bc-convergence"))end();return()=>document.removeEventListener("bountycode:convergence-end",end);},[]);
 useFirstLineMotion(root,ready);
 return <div ref={root} className="fieldbook first-line" data-public-route="home">
  <a className="bs-skip" href="#fl-main">Skip to content</a>{ready&&<GoogleOneTap/>}
  <header className="fl-header"><nav className="fl-wrap fl-nav" aria-label="Main navigation"><Brand/>
   <div className={"fl-nav-links "+(menu?"is-open":"")} id="fl-menu"><a href="#learning" onClick={()=>setMenu(false)}>The method</a><a href="#companies" onClick={()=>setMenu(false)}>Your targets</a><a href="#planner" onClick={()=>setMenu(false)}>Daily plan</a><Link to="/compiler" onClick={()=>setMenu(false)}>Compiler</Link>{!user&&<Link to="/login">Sign in</Link>}</div>
   <div className="fl-nav-actions"><Link className="fl-action" to={start}>{user?"Dashboard":"Get started"}<ArrowUpRight size={18}/></Link><button className="fl-menu-toggle" aria-label={menu?"Close navigation":"Open navigation"} aria-expanded={menu} aria-controls="fl-menu" onClick={()=>setMenu(v=>!v)}>{menu?<X/>:<Menu/>}</button></div>
  </nav></header>
  <main id="fl-main">
   <section className="fl-hero fl-wrap">
    <div className="fl-kicker"><span>PROGRAMMING &amp; PLACEMENT PREPARATION</span><span>BOUNTYCODE</span></div>
    <div className="fl-hero-composition">
     <div className="fl-hero-copy"><h1>Learn to code.<br/><em>Learn to think.</em></h1><p>Understand programming, solve unfamiliar problems, and prepare for your next opportunity.</p><div className="fl-hero-actions"><Link className="fl-action" to={start}>{user?"Continue learning":"Start learning"} <ArrowRight size={20}/></Link><Link className="fl-follow" to="/compiler">Open the browser compiler <ArrowUpRight size={18}/></Link><a className="fl-follow" href="#learning">Explore the method <span aria-hidden="true">↓</span></a></div></div>
     <div className="fl-hero-art"><PaperArchitecture/></div>
    </div>
   </section>
   <div className="fl-cutline fl-wrap" aria-hidden="true"><span>THOUGHT</span><i/><span>STRUCTURE</span><i/><span>UNDERSTANDING</span></div>
   <div className="fl-story">
    <section className="fl-chapter fl-wrap" id="learning"><i className="fl-thread-segment" aria-hidden="true"/><div className="fl-kicker"><span>02 / THE FIRST DECISION</span><span>LIVE EXPERIMENT</span></div>
     <div className="fl-editorial"><h2>What if code<br/>could <em>move?</em></h2><p>Programming is a sequence of decisions. Give this machine a number and watch it choose the correct path. No video. You control the logic.</p></div>
     <DecisionMachine/>
     <div className="fl-language"><div><span className="fl-mini">SAME THOUGHT / DIFFERENT SYNTAX</span><h2>One idea.<br/><em>Four languages.</em></h2><p>Predict the output, switch languages and understand the idea behind the syntax.</p></div><LanguageStudio/></div>
     <ProofPress/>
    </section>
    <section className="fl-pattern-section" id="patterns"><div className="fl-chapter fl-wrap"><i className="fl-thread-segment" aria-hidden="true"/><div className="fl-kicker"><span>03 / THE POWER OF A PATTERN</span><span>INTERACTIVE SEARCH</span></div>
     <div className="fl-pattern-grid"><div><h2>Find more.<br/><em>Search less.</em></h2><p>Learn the reusable strategies behind algorithms. Try binary search, one comparison at a time.</p><div className="fl-pattern-drawing" aria-hidden="true"><svg viewBox="0 0 340 170"><path className="fl-architecture-line" pathLength="1" d="M10 27H330L250 66H90L155 106H185L170 145" fill="none" stroke="#e14430" strokeWidth="3"/>{[0,1,2,3].map(i=><g key={i}><circle cx={170} cy={27+i*39} r={5} fill="#fff" stroke="#284cdd" strokeWidth="2"/></g>)}</svg></div></div><SearchLab/></div>
     <div className="fl-subject-index">{areas.map(([num,title,copy])=><article key={num}><span>{num}</span><h3>{title}</h3><p>{copy}</p></article>)}</div>
    </div></section>
    <section className="fl-chapter fl-wrap" id="companies"><i className="fl-thread-segment" aria-hidden="true"/><div className="fl-kicker"><span>04 / THE DESTINATION</span><span>PLACEMENT PREPARATION</span></div><div className="fl-editorial"><h2>Ambition needs<br/><em>a direction.</em></h2><p>Choose a company. Build transferable skills. Then practise toward a specific role.</p></div><CompanyStudio start={start}/></section>
    <section className="fl-chapter fl-wrap" id="planner"><i className="fl-thread-segment" aria-hidden="true"/><div className="fl-kicker"><span>05 / THE DAILY PRACTICE</span><span>YOUR OWN PACE</span></div><div className="fl-language"><div><h2>Small steps.<br/><em>Real progress.</em></h2><p>Adjust the time available. See how a balanced session fits your day.</p><div className="fl-check"><Check size={18}/> Understand, practise, review.</div></div><PlanStudio/></div></section>
   </div>
   <section className="fl-ending"><div className="fl-wrap"><span className="fl-mini">06 / THE LINE CONTINUES</span><div className="fl-end-composition"><div><h2>Build what<br/><em>comes next.</em></h2><Link className="fl-action" to={start}>{user?"Open dashboard":"Get started"} <ArrowUpRight size={20}/></Link></div><svg viewBox="0 0 400 300" aria-hidden="true" className="fl-end-arch">{Array.from({length:7},(_,i)=><path className="fl-architecture-line" pathLength="1" key={i} d={"M"+(8+i*25)+" 300V"+(55+i*22)+"L200 "+(8+i*25)+"L"+(392-i*25)+" "+(55+i*22)+"V300"} fill="none" stroke="#f7f7ee" strokeOpacity=".5"/>) }<path className="fl-architecture-line" pathLength="1" d="M0 280H80L200 184V15" fill="none" stroke="#ff806d" strokeWidth="3"/></svg></div></div></section>
  </main>
  <footer className="fl-wrap fl-footer"><Brand/><span>Built for engineering students.</span><div><Link to="/pricing">Pricing</Link><Link to="/terms">Terms</Link><Link to="/privacy">Privacy</Link></div></footer>
 </div>;
}
