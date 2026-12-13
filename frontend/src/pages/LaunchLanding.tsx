import {useEffect,useLayoutEffect,useRef,useState} from "react";
import {Link} from "react-router-dom";
import {ArrowRight,ArrowDown,ArrowUpRight,Menu,X} from "lucide-react";
import {gsap} from "gsap";
import {ScrollTrigger} from "gsap/ScrollTrigger";
import {BrandIdentity} from "../components/brand/BrandIdentity";
import GoogleOneTap from "../components/landing/GoogleOneTap";
import useAuthStore from "../store/authStore";
import "./BountyThreads.css";

const routes=[
 {n:"01",name:"Understand",headline:"Make the idea yours.",body:"From your first line of code to the principles underneath it. Computational thinking, programming, DSA and core computer science in one connected learning journey.",topics:["C / C++ / Python / Java","Data structures & algorithms","DBMS / OS / Networks"],className:"learn",icon:"{ }"},
 {n:"02",name:"Practise",headline:"Turn knowing into doing.",body:"Put your understanding to work. Solve problems, test yourself independently and revisit the gaps your practice reveals.",topics:["Coding practice","Aptitude & reasoning","Independent assessments"],className:"practice",icon:"✓"},
 {n:"03",name:"Prepare",headline:"Give your effort a direction.",body:"Choose your target companies and build a preparation plan around your available time, learning evidence and career goals.",topics:["Company-focused preparation","Daily study planning","Interview preparation"],className:"prepare",icon:"↗"}
] as const;
const companies=["TCS","Infosys","Wipro","Accenture","Cognizant","Capgemini","HCLTech","Tech Mahindra"];
const faqs=[
 ["Can I start as a beginner?","Yes. Start with programming foundations or choose a starting point based on your experience."],
 ["Which languages can I learn?","BountyCode supports C, C++, Python and Java."],
 ["Is it only for final-year students?","No. BountyCode is designed for engineering students across all four years of their degree."],
 ["Can I start for free?","Yes. Free access is available. See the pricing page for current access and plan details."],
 ["Does it guarantee a job?","No. BountyCode helps you prepare. Hiring decisions depend on employers and your performance."]
] as const;

function ThreadArtwork(){
 return <svg className="bt-art" viewBox="0 0 600 630" aria-hidden="true">
   <defs><pattern id="bt-paper-grid" width="30" height="30" patternUnits="userSpaceOnUse"><path d="M30 0H0V30" fill="none" stroke="#20362e" strokeOpacity=".12"/></pattern></defs>
   <rect x="22" y="22" width="556" height="586" rx="4" fill="url(#bt-paper-grid)"/>
   <g fill="none" strokeWidth="54" strokeLinecap="round" strokeLinejoin="round">
    <path className="bt-ribbon" d="M55 145 H176 C256 145 235 290 322 290 H397 C486 290 479 470 546 470" stroke="#0f766e"/>
    <path className="bt-ribbon" d="M55 290 H129 C210 290 201 145 305 145 H389 C488 145 480 470 546 470" stroke="#c24172"/>
    <path className="bt-ribbon" d="M55 435 H169 C257 435 251 360 330 360 H392 C463 360 480 470 546 470" stroke="#e7a842"/>
   </g>
   <g className="bt-ribbon-over" fill="none" strokeLinecap="round" strokeLinejoin="round">
    <path d="M190 150C222 166 226 220 249 255" stroke="#f6f1e6" strokeWidth="65"/>
    <path d="M190 150C222 166 226 220 249 255" stroke="#0f766e" strokeWidth="54"/>
   </g>
   <g className="bt-art-caption" fontFamily="monospace" fontSize="12" fontWeight="700" letterSpacing="1.2" fill="#20362e"><text x="55" y="104">01 / UNDERSTAND</text><text x="55" y="249">02 / PRACTISE</text><text x="55" y="394">03 / PREPARE</text><text x="546" y="537" textAnchor="end">ONE DIRECTION.</text></g>
   <g className="bt-destination"><circle cx="546" cy="470" r="33" fill="#193a31" stroke="#f6f1e6" strokeWidth="4"/><path d="M533 481L558 456M540 456H558V474" stroke="#fff" strokeWidth="4" fill="none" strokeLinecap="round" strokeLinejoin="round"/></g>
   <text x="55" y="568" fontFamily="monospace" fontSize="10" letterSpacing="1.5" fill="#20362e">THE BOUNTYCODE METHOD / FIG. 01</text>
 </svg>
}
export default function LaunchLanding(){
 const root=useRef<HTMLDivElement>(null),user=useAuthStore(s=>s.user),[menu,setMenu]=useState(false);
 const start=user?"/dashboard":"/register",cta=user?"Open workspace":"Start for free";
 useLayoutEffect(()=>{
  if(!root.current||!window.matchMedia)return;
  gsap.registerPlugin(ScrollTrigger);
  const mm=gsap.matchMedia();
  mm.add("(prefers-reduced-motion: no-preference)",()=>{
   const ctx=gsap.context(()=>{
    const tl=gsap.timeline({defaults:{ease:"power3.out"}});
    tl.fromTo(".bt-title-line",{yPercent:80,opacity:.45},{yPercent:0,opacity:1,duration:.7,stagger:.09,clearProps:"transform,opacity"})
      .fromTo(".bt-ribbon",{strokeDasharray:1700,strokeDashoffset:1700},{strokeDashoffset:0,duration:1.15,stagger:.11,clearProps:"strokeDasharray,strokeDashoffset"},"-.55")
      .fromTo(".bt-ribbon-over,.bt-destination,.bt-art-caption",{opacity:0},{opacity:1,duration:.35,clearProps:"opacity"},"-=.15");
    gsap.utils.toArray<HTMLElement>(".bt-chapter").forEach(el=>{
     gsap.fromTo(el.querySelectorAll(".bt-chapter-word"),{xPercent:-8,opacity:.4},{xPercent:0,opacity:1,duration:.75,clearProps:"transform,opacity",scrollTrigger:{trigger:el,start:"top 85%",once:true}});
     gsap.fromTo(el.querySelectorAll(".bt-chapter-copy"),{y:18,opacity:.65},{y:0,opacity:1,duration:.55,clearProps:"transform,opacity",scrollTrigger:{trigger:el,start:"top 75%",once:true}});
    });
    gsap.fromTo(".bt-path-fill",{scaleY:0},{scaleY:1,ease:"none",scrollTrigger:{trigger:".bt-journey",start:"top 70%",end:"bottom 60%",scrub:true}});
   },root);
   return()=>ctx.revert();
  });
  return()=>mm.revert();
 },[]);
 useEffect(()=>{if(!menu)return;const close=(e:KeyboardEvent)=>{if(e.key==="Escape")setMenu(false)};window.addEventListener("keydown",close);return()=>window.removeEventListener("keydown",close)},[menu]);
 return <div className="bt-site" ref={root}>
  <a className="bt-skip" href="#bt-main">Skip to content</a><GoogleOneTap/>
  <header className="bt-header"><nav className="bt-bound bt-nav" aria-label="Main navigation"><BrandIdentity/>
   <div id="bt-links" className={"bt-links"+(menu?" open":"")}><a href="#journey" onClick={()=>setMenu(false)}>The experience</a><a href="#companies" onClick={()=>setMenu(false)}>Placements</a><Link to="/pricing" onClick={()=>setMenu(false)}>Pricing</Link>{!user&&<Link className="bt-mobile-login" to="/login">Sign in</Link>}</div>
   <div className="bt-nav-actions">{!user&&<Link className="bt-login" to="/login">Sign in</Link>}<Link className="bt-button bt-small" to={start}>{cta}<ArrowUpRight size={16}/></Link><button className="bt-menu" type="button" aria-controls="bt-links" aria-expanded={menu} aria-label={menu?"Close navigation":"Open navigation"} onClick={()=>setMenu(v=>!v)}>{menu?<X/>:<Menu/>}</button></div>
  </nav></header>
  <main id="bt-main">
   <section className="bt-hero bt-bound">
    <div className="bt-hero-copy"><div className="bt-kicker"><span>FOR ENGINEERING STUDENTS</span><span>01 — 04 / ALL YEARS</span></div>
     <h1><span className="bt-title-mask"><span className="bt-title-line">Your degree</span></span><span className="bt-title-mask"><span className="bt-title-line">is only the</span></span><span className="bt-title-mask"><span className="bt-title-line bt-hero-accent">beginning<span>.</span></span></span></h1>
     <p>Build real programming skills, practise with purpose and prepare for placements. One connected platform from your first year to your next opportunity.</p>
     <div className="bt-actions"><Link className="bt-button" to={start}>{cta}<ArrowRight size={21}/></Link><a href="#journey" className="bt-inline">Explore BountyCode <ArrowDown size={17}/></a></div>
    </div><div className="bt-hero-art"><ThreadArtwork/></div>
   </section>
   <div className="bt-manifesto"><div className="bt-bound"><p>THREE STRANDS. ONE JOURNEY.</p><h2>Don't collect courses.<br/>Build <em>capability.</em></h2><span>Learn what matters. Put it into practice. Prepare for what comes next.</span></div></div>
   <section className="bt-journey" id="journey" aria-label="The BountyCode experience"><div className="bt-path" aria-hidden="true"><div className="bt-path-fill"/></div>
    {routes.map(item=><article className={"bt-chapter bt-"+item.className} key={item.n}><div className="bt-bound bt-chapter-inner"><div className="bt-chapter-poster"><div className="bt-chapter-number">{item.n} / 03</div><span className="bt-chapter-word" aria-hidden="true">{item.name}<span>.</span></span><span className="bt-chapter-glyph" aria-hidden="true">{item.icon}</span></div><div className="bt-chapter-copy"><p className="bt-chapter-label">{item.n} / {item.name}</p><h2>{item.headline}</h2><p>{item.body}</p><ul>{item.topics.map(t=><li key={t}>{t}</li>)}</ul><Link to={start} className="bt-inline">Explore {item.name.toLowerCase()} <ArrowUpRight size={18}/></Link></div></div></article>)}
   </section>
   <section id="companies" className="bt-companies bt-bound"><div><p className="bt-label">YOUR AMBITION / YOUR DIRECTION</p><h2>Prepare for<br/>what's next.</h2><p>Build skills for company-focused goals and the rounds that matter to you.</p></div><div className="bt-company-list">{companies.map((name,i)=><div key={name}><span>{String(i+1).padStart(2,"0")}</span><strong>{name}</strong><ArrowUpRight size={20}/></div>)}<small>Preparation targets, not hiring partners or placement guarantees.</small></div></section>
   <section className="bt-faq bt-bound"><div><p className="bt-label">BEFORE YOU BEGIN</p><h2>Good to know.</h2></div><div>{faqs.map(([q,a])=><details key={q}><summary>{q}<span aria-hidden="true">+</span></summary><p>{a}</p></details>)}</div></section>
   <section className="bt-end"><div className="bt-bound"><div><p>THE NEXT CHAPTER IS YOURS.</p><h2>Become<br/>more<span>.</span></h2></div><div><p>Start where you are. Build what comes next.</p><Link className="bt-button" to={start}>{cta}<ArrowRight size={21}/></Link><Link className="bt-inline" to="/pricing">View pricing <ArrowUpRight size={17}/></Link></div></div></section>
  </main>
  <footer className="bt-footer bt-bound"><BrandIdentity/><span>Built for engineering students.</span><div><Link to="/pricing">Pricing</Link><Link to="/terms">Terms</Link><Link to="/privacy">Privacy</Link></div></footer>
 </div>;
}
