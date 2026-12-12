import {useEffect,useLayoutEffect,useRef,useState} from "react";
import {Link} from "react-router-dom";
import {ArrowDown,ArrowRight,ArrowUpRight,Menu,X,Check,Code2,Compass,Target,CalendarDays,BookOpen,ChartNoAxesCombined} from "lucide-react";
import {gsap} from "gsap";
import {ScrollTrigger} from "gsap/ScrollTrigger";
import {BrandIdentity} from "../components/brand/BrandIdentity";
import GoogleOneTap from "../components/landing/GoogleOneTap";
import useAuthStore from "../store/authStore";
import "./BountyCampaign.css";

const companies=["TCS","Infosys","Wipro","Accenture","Cognizant","Capgemini","HCLTech","Tech Mahindra"];
const syllabus=[
 {number:"01",title:"Think like an engineer",details:"Computational thinking, programming logic and problem solving.",tag:"Foundations",color:"mint"},
 {number:"02",title:"Write code with confidence",details:"C, C++, Python, Java and data structures & algorithms.",tag:"Programming",color:"lavender"},
 {number:"03",title:"Know your fundamentals",details:"DBMS, SQL, operating systems, networks and OOP.",tag:"Core CS",color:"peach"},
 {number:"04",title:"Get ready for the rounds",details:"Quantitative aptitude, reasoning, verbal skills and interviews.",tag:"Placements",color:"rose"}
] as const;
const questions=[
 {q:"Is BountyCode for beginners?",a:"Yes. You can begin with computational thinking and programming foundations, or choose a starting point based on your existing experience."},
 {q:"Do I need to know a programming language?",a:"No. The learning path can start with the basics. BountyCode supports C, C++, Python and Java."},
 {q:"Is it only for final-year students?",a:"No. The platform is designed for engineering students from their first year through placement preparation."},
 {q:"Does BountyCode guarantee a job?",a:"No. BountyCode is a preparation platform, not an employer or recruitment agency. Hiring decisions depend on the company and your performance."},
 {q:"Can I start without paying?",a:"Yes. Free access is available. Visit Pricing for the current plan and release details."}
];

function CareerArtwork(){
 return <div className="bcg-art" role="img" aria-label="Illustration of a student's journey from campus through programming, practice and placement preparation">
  <svg viewBox="0 0 570 540" className="bcg-art-svg" aria-hidden="true">
   <defs>
    <pattern id="bcg-dots" width="26" height="26" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="1.2" fill="#19372f" opacity=".17"/></pattern>
   </defs>
   <rect x="0" y="0" width="570" height="540" rx="6" fill="#dceee5"/>
   <rect x="0" y="0" width="570" height="540" fill="url(#bcg-dots)"/>
   <g className="bcg-art-paper">
    <path d="M34 357 L188 445 L393 327 L239 240 Z" fill="#b7d5cc"/>
    <path d="M34 338 L188 426 L393 308 L239 221 Z" fill="#f9f9ec" stroke="#203b37" strokeWidth="2"/>
    <path d="M34 338 L34 357 L188 445 L188 426 Z" fill="#9cbfb1" stroke="#203b37" strokeWidth="2"/>
    <path d="M188 426 L188 445 L393 327 L393 308 Z" fill="#80ad9b" stroke="#203b37" strokeWidth="2"/>
    <path d="M73 337 L224 250 M115 361 L267 274 M156 386 L308 298 M101 301 L256 389 M151 273 L306 361" stroke="#a9bfb3" strokeWidth="1" opacity=".65"/>
   </g>
   <g className="bcg-art-piece">
    <path d="M56 258 L156 201 L247 252 L147 310 Z" fill="#c2b6f0" stroke="#203b37" strokeWidth="2"/>
    <path d="M56 258 V280 L147 332 V310 Z" fill="#8c79ca" stroke="#203b37" strokeWidth="2"/>
    <path d="M147 310 V332 L247 274 V252 Z" fill="#ac98df" stroke="#203b37" strokeWidth="2"/>
    <path d="M118 260 L99 251 L117 239 M184 238 L203 248 L184 259 M161 230 L140 271" fill="none" stroke="#33265e" strokeWidth="5" strokeLinecap="round" strokeLinejoin="round"/>
   </g>
   <g className="bcg-art-piece">
    <path d="M245 191 L345 134 L436 185 L336 243 Z" fill="#f3c88c" stroke="#203b37" strokeWidth="2"/>
    <path d="M245 191 V213 L336 265 V243 Z" fill="#d38a4d" stroke="#203b37" strokeWidth="2"/>
    <path d="M336 243 V265 L436 207 V185 Z" fill="#e8aa68" stroke="#203b37" strokeWidth="2"/>
    <path d="M294 184 L320 170 L338 180 L312 194 Z M325 201 L351 186 L369 196 L343 211 Z M356 218 L382 203" fill="none" stroke="#73442a" strokeWidth="4" strokeLinecap="round" strokeLinejoin="round"/>
   </g>
   <g className="bcg-art-piece">
    <path d="M325 99 L417 46 L506 96 L414 150 Z" fill="#eeb4cf" stroke="#203b37" strokeWidth="2"/>
    <path d="M325 99 V119 L414 170 V150 Z" fill="#b84274" stroke="#203b37" strokeWidth="2"/>
    <path d="M414 150 V170 L506 116 V96 Z" fill="#db78a4" stroke="#203b37" strokeWidth="2"/>
    <ellipse cx="417" cy="98" rx="39" ry="22" fill="none" stroke="#8b2752" strokeWidth="3"/>
    <ellipse cx="417" cy="98" rx="24" ry="13" fill="none" stroke="#8b2752" strokeWidth="3"/>
    <ellipse cx="417" cy="98" rx="8" ry="5" fill="#8b2752"/>
    <path d="M417 98 L449 72" stroke="#8b2752" strokeWidth="4" strokeLinecap="round"/>
   </g>
   <path d="M99 403 C28 359 19 316 67 300 M251 289 C300 286 282 242 257 228 M441 213 C510 191 531 153 490 131" className="bcg-route" fill="none" stroke="#0f766e" strokeWidth="3" strokeLinecap="round" strokeDasharray="5 8"/>
   <g className="bcg-art-label"><rect x="35" y="164" width="128" height="31" rx="15" fill="#fffdf8" stroke="#253b35"/><text x="99" y="184" textAnchor="middle" fill="#263b35">01 / LEARN</text></g>
   <g className="bcg-art-label"><rect x="241" y="104" width="140" height="31" rx="15" fill="#fffdf8" stroke="#253b35"/><text x="311" y="124" textAnchor="middle" fill="#263b35">02 / PRACTISE</text></g>
   <g className="bcg-art-label"><rect x="398" y="15" width="133" height="31" rx="15" fill="#fffdf8" stroke="#253b35"/><text x="464.5" y="35" textAnchor="middle" fill="#263b35">03 / PREPARE</text></g>
   <g className="bcg-art-label"><path d="M363 382l7 19 19 7-19 7-7 19-7-19-19-7 19-7z" fill="#c24172"/><path d="M477 301l4 11 11 4-11 4-4 11-4-11-11-4 11-4z" fill="#0f766e"/></g>
   <text x="36" y="482" fill="#28453b" fontSize="12" letterSpacing="2">YOUR DIRECTION. YOUR PACE.</text>
   <text x="36" y="508" fill="#28453b" fontSize="20" fontWeight="750" letterSpacing="-1">From campus to career.</text>
   <text x="531" y="508" fill="#28453b" textAnchor="end" fontSize="11">BC / 01</text>
  </svg>
 </div>
}
function FeatureGraphic({kind}:{kind:"plan"|"evidence"}){
 if(kind==="plan")return <div className="bcg-feature-graphic bcg-plan-graphic" aria-hidden="true"><div className="bcg-window-head"><CalendarDays size={19}/><strong>Your next move</strong><span>ILLUSTRATION</span></div>{[[BookOpen,"Learn a concept","mint"],[Code2,"Practise a pattern","lavender"],[Target,"Check understanding","peach"]].map(([Icon,label,color])=>{const Glyph=Icon as typeof BookOpen;return <div key={String(label)} className="bcg-plan-row"><span className={"bcg-mini-icon "+color}><Glyph size={19}/></span><b>{String(label)}</b><ArrowRight size={16}/></div>})}<div className="bcg-plan-bottom">One clear plan. Less guessing.</div></div>;
 return <div className="bcg-feature-graphic bcg-evidence-graphic" aria-hidden="true"><div className="bcg-window-head"><ChartNoAxesCombined size={19}/><strong>Learning evidence</strong><span>ILLUSTRATION</span></div><div className="bcg-evidence-flow">{[[Check,"Practise","mint"],[Compass,"Find gaps","rose"],[Target,"Retest","lavender"]].map(([Icon,label,color])=>{const Glyph=Icon as typeof Check;return <div key={String(label)}><span className={"bcg-mini-icon "+color}><Glyph size={22}/></span><b>{String(label)}</b></div>})}</div><p>Build confidence from what you can do independently.</p></div>;
}
export default function LaunchLanding(){
 const root=useRef<HTMLDivElement>(null),user=useAuthStore(s=>s.user),[menu,setMenu]=useState(false);
 const start=user?"/dashboard":"/register";
 const cta=user?"Open workspace":"Start for free";
 useLayoutEffect(()=>{
  if(!root.current||!window.matchMedia)return;
  gsap.registerPlugin(ScrollTrigger);
  const mm=gsap.matchMedia();
  mm.add("(prefers-reduced-motion: no-preference)",()=>{
   const ctx=gsap.context(()=>{
    gsap.timeline({defaults:{ease:"power3.out"}})
     .fromTo(".bcg-headline-line",{y:35,opacity:.65},{y:0,opacity:1,duration:.65,stagger:.10,clearProps:"transform,opacity"})
     .fromTo(".bcg-hero-sub",{y:15,opacity:.65},{y:0,opacity:1,duration:.45,clearProps:"transform,opacity"},"-.3")
     .fromTo(".bcg-art-paper",{y:18,opacity:.5},{y:0,opacity:1,duration:.5,clearProps:"transform,opacity"},"-.5")
     .fromTo(".bcg-art-piece",{y:40,opacity:.5},{y:0,opacity:1,duration:.7,stagger:.16,clearProps:"transform,opacity"},"-.3")
     .fromTo(".bcg-art-label",{y:10,opacity:.5},{y:0,opacity:1,duration:.35,stagger:.08,clearProps:"transform,opacity"},"-.35");
    gsap.utils.toArray<HTMLElement>("[data-bcg-reveal]").forEach(el=>gsap.fromTo(el,{y:24,opacity:.65},{y:0,opacity:1,duration:.55,clearProps:"transform,opacity",scrollTrigger:{trigger:el,start:"top 91%",once:true}}));
    gsap.utils.toArray<HTMLElement>(".bcg-feature-graphic").forEach(el=>gsap.fromTo(el,{y:18,rotation:-1.5},{y:0,rotation:0,ease:"none",scrollTrigger:{trigger:el,start:"top bottom",end:"top 45%",scrub:true}}));
   },root);
   return()=>ctx.revert();
  });
  return()=>mm.revert();
 },[]);
 useEffect(()=>{if(!menu)return;const close=(e:KeyboardEvent)=>{if(e.key==="Escape")setMenu(false)};window.addEventListener("keydown",close);return()=>window.removeEventListener("keydown",close)},[menu]);
 return <div ref={root} className="bcg-site">
  <a className="bcg-skip" href="#bcg-main">Skip to content</a><GoogleOneTap/>
  <header className="bcg-header"><nav className="bcg-bound bcg-nav" aria-label="Main navigation">
   <BrandIdentity/><div id="bcg-nav-links" className={"bcg-nav-links"+(menu?" bcg-menu-open":"")}><a href="#experience" onClick={()=>setMenu(false)}>Why BountyCode</a><a href="#curriculum" onClick={()=>setMenu(false)}>Curriculum</a><a href="#companies" onClick={()=>setMenu(false)}>Placements</a><Link to="/pricing" onClick={()=>setMenu(false)}>Pricing</Link>{!user&&<Link className="bcg-mobile-signin" to="/login">Sign in</Link>}</div>
   <div className="bcg-nav-actions">{!user&&<Link className="bcg-signin" to="/login">Sign in</Link>}<Link className="bcg-button bcg-button-small" to={start}>{cta}<ArrowUpRight size={16}/></Link><button type="button" className="bcg-menu" aria-label={menu?"Close navigation":"Open navigation"} aria-expanded={menu} aria-controls="bcg-nav-links" onClick={()=>setMenu(v=>!v)}>{menu?<X/>:<Menu/>}</button></div>
  </nav></header>
  <main id="bcg-main">
   <section className="bcg-hero bcg-bound">
    <div className="bcg-hero-copy"><p className="bcg-eyebrow"><span/> THE PLACEMENT PLATFORM FOR ENGINEERING STUDENTS</p><h1><span className="bcg-headline-line">Your degree.</span><span className="bcg-headline-line">Your skills.</span><span className="bcg-headline-line bcg-accent">Your next move<span className="bcg-dot">.</span></span></h1>
    <div className="bcg-hero-sub"><p>Go from college to career with interactive programming, purposeful practice and a placement preparation plan that fits you.</p><div className="bcg-hero-actions"><Link to={start} className="bcg-button">{cta}<ArrowRight size={20}/></Link><a className="bcg-text-link" href="#experience">See what makes us different <ArrowDown size={17}/></a></div><div className="bcg-hero-note"><Check size={16}/> Built for beginners and experienced students</div></div></div>
    <CareerArtwork/>
   </section>
   <div className="bcg-company-strip" id="companies"><div className="bcg-bound"><p>PREPARE TOWARD COMPANY-FOCUSED GOALS</p><div className="bcg-company-names">{companies.map(name=><span key={name}>{name}</span>)}</div><small>Preparation targets, not hiring partners or placement guarantees.</small></div></div>
   <section id="experience" className="bcg-bound bcg-experience"><div data-bcg-reveal className="bcg-section-head"><span>01 / A DIFFERENT KIND OF PREPARATION</span><h2>Stop preparing<br/>in <em>pieces.</em></h2><p>One place for the skills you need, the practice that matters and the next step toward your goals.</p></div>
    <div className="bcg-feature bcg-feature-purple" data-bcg-reveal><div><span className="bcg-feature-index">01 — YOUR ROUTE</span><h3>Know what to<br/>work on next.</h3><p>A study plan built around your goals, starting point and available time. Spend less time deciding what to study.</p><Link className="bcg-text-link" to={start}>Build your plan <ArrowUpRight size={17}/></Link></div><FeatureGraphic kind="plan"/></div>
    <div className="bcg-feature bcg-feature-pink" data-bcg-reveal><FeatureGraphic kind="evidence"/><div><span className="bcg-feature-index">02 — YOUR PROGRESS</span><h3>Confidence you<br/>can back up.</h3><p>Visual learning, independent assessments and targeted revision. Understand where you stand, not just how many questions you've opened.</p><Link className="bcg-text-link" to={start}>Explore the experience <ArrowUpRight size={17}/></Link></div></div>
   </section>
   <section id="curriculum" className="bcg-curriculum"><div className="bcg-bound"><div className="bcg-section-head" data-bcg-reveal><span>02 / THE FULL PICTURE</span><h2>From day one<br/>to <em>placement day.</em></h2><p>Four connected areas of preparation, designed to grow with you throughout your degree.</p></div><div className="bcg-syllabus">{syllabus.map(item=><article key={item.number} className={"bcg-subject "+item.color} data-bcg-reveal><div><span>{item.number} / {item.tag}</span><ArrowUpRight size={23}/></div><h3>{item.title}</h3><p>{item.details}</p><Link to={start} aria-label={"Explore "+item.tag}>Explore <ArrowRight size={16}/></Link></article>)}</div></div></section>
   <section className="bcg-bound bcg-years" data-bcg-reveal><div className="bcg-section-head"><span>03 / WHEREVER YOU ARE</span><h2>It's your year.<br/>Make it count.</h2><p>Start at the beginning or pick up where you left off.</p></div><div className="bcg-year-list">{[["01","First year","Build the fundamentals."],["02","Second year","Strengthen problem-solving skills."],["03","Third year","Prepare for internships and placements."],["04","Final year","Focus on assessments and interview preparation."]].map(([n,t,d])=><div key={n}><span>{n}</span><div><h3>{t}</h3><p>{d}</p></div><ArrowRight size={19}/></div>)}</div></section>
   <section className="bcg-faq bcg-bound"><div className="bcg-section-head"><span>04 / GOOD TO KNOW</span><h2>A few questions.</h2></div><div>{questions.map(({q,a})=><details key={q}><summary>{q}<span aria-hidden="true">+</span></summary><p>{a}</p></details>)}</div></section>
   <section className="bcg-end"><div className="bcg-bound" data-bcg-reveal><div><span>YOUR FUTURE IS WORTH THE WORK.</span><h2>Make your<br/>next move<span>.</span></h2></div><div><p>Start building the skills behind your next opportunity.</p><Link to={start} className="bcg-button">{cta}<ArrowRight size={20}/></Link><Link to="/pricing" className="bcg-text-link">View pricing <ArrowUpRight size={17}/></Link></div></div></section>
  </main>
  <footer className="bcg-footer bcg-bound"><BrandIdentity/><p>For the engineers of tomorrow.</p><div><Link to="/pricing">Pricing</Link><Link to="/terms">Terms</Link><Link to="/privacy">Privacy</Link></div></footer>
 </div>
}
