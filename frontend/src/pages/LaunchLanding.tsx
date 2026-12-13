import {useEffect,useLayoutEffect,useRef,useState} from "react";
import {Link} from "react-router-dom";
import {ArrowRight,ArrowUpRight,Menu,X} from "lucide-react";
import {gsap} from "gsap";
import {ScrollTrigger} from "gsap/ScrollTrigger";
import {BrandIdentity} from "../components/brand/BrandIdentity";
import CareerFilm from "../components/landing/CareerFilm";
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

export default function LaunchLanding(){
 const root=useRef<HTMLDivElement>(null),user=useAuthStore(s=>s.user),[menu,setMenu]=useState(false);
 const start=user?"/dashboard":"/register",cta=user?"Open workspace":"Start for free";
 useLayoutEffect(()=>{
  if(!root.current||!window.matchMedia)return;
  gsap.registerPlugin(ScrollTrigger);
  const mm=gsap.matchMedia();
  mm.add("(prefers-reduced-motion: no-preference)",()=>{
   const ctx=gsap.context(()=>{
    gsap.utils.toArray<HTMLElement>(".bt-chapter").forEach(el=>{
     gsap.fromTo(el.querySelectorAll(".bt-chapter-word"),{xPercent:-8,opacity:.4},{xPercent:0,opacity:1,duration:.75,clearProps:"transform,opacity",scrollTrigger:{trigger:el,start:"top 85%",once:true}});
     gsap.fromTo(el.querySelectorAll(".bt-chapter-copy"),{y:18,opacity:.65},{y:0,opacity:1,duration:.55,clearProps:"transform,opacity",scrollTrigger:{trigger:el,start:"top 75%",once:true}});
    });
    gsap.fromTo(".bt-company-list>div",{x:28,opacity:.55},{x:0,opacity:1,duration:.45,stagger:.055,clearProps:"transform,opacity",scrollTrigger:{trigger:".bt-company-list",start:"top 82%",once:true}});
    gsap.fromTo(".bt-end h2",{scale:.92,opacity:.6},{scale:1,opacity:1,transformOrigin:"left center",ease:"none",scrollTrigger:{trigger:".bt-end",start:"top bottom",end:"top 42%",scrub:true}});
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
   <CareerFilm start={start} cta={cta}/>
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
