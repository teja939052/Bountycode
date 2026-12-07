import {useEffect,useRef,useState} from "react";
import {Link} from "react-router-dom";
import {ArrowRight,BookOpen,CheckCircle2,ChevronLeft,Code2,Lightbulb,Play,RotateCcw} from "lucide-react";
import {gsap} from "gsap";
import {CaptainByte,ConceptVisual} from "./JourneyDemoVisuals";
import "./journeyDemo.css";
import {requestWithRetry as request} from "../../../services/api/request";
import {Heading,panel,primary} from "./WorkspaceShell";
import {lessons,languages,initialState,restoreState,type DemoState,type Language} from "./journeyDemoModel";

type ReleasedLesson={id:string;title:string;domain?:string;language?:string|null;duration_min?:number;est_minutes?:number;released?:boolean};
const storage="bountycode:journey-demo:v1";
const labels:Record<Language,string>={c:"C",cpp:"C++",python:"Python",java:"Java"};
const stages=["Understand","Trace","Check","Recap"];
function readState(){try{return restoreState(JSON.parse(sessionStorage.getItem(storage)||"null"))}catch{return {...initialState,done:[]}}}
export default function JourneyTeaching(){
 const [state,setState]=useState<DemoState>(readState);
 const [choice,setChoice]=useState<number|null>(null),[checked,setChecked]=useState(false),[hint,setHint]=useState(false);
 const [catalog,setCatalog]=useState<ReleasedLesson[]|null>(null),[catalogError,setCatalogError]=useState(false),[retry,setRetry]=useState(0);
 const root=useRef<HTMLDivElement>(null);
 const lesson=lessons[state.lesson],frame=lesson.frames[state.frame];
 useEffect(()=>{try{sessionStorage.setItem(storage,JSON.stringify(state))}catch{}},[state]);
 useEffect(()=>{let active=true;const controller=new AbortController();setCatalogError(false);
  request<{lessons:ReleasedLesson[]}>("/api/v1/lessons",{cache:"no-store",signal:controller.signal},0).then(data=>{if(!Array.isArray(data.lessons))throw Error("Invalid lesson catalog");if(active)setCatalog(data.lessons.filter(x=>x.released===true))}).catch(()=>{if(active)setCatalogError(true)});
  return()=>{active=false;controller.abort()};
 },[retry]);
 useEffect(()=>{if(!root.current||window.matchMedia?.("(prefers-reduced-motion: reduce)").matches)return;const ctx=gsap.context(()=>gsap.fromTo("[data-journey-enter]",{y:7},{y:0,duration:.25,ease:"power2.out",clearProps:"transform"}),root.current);return()=>ctx.revert()},[state.lesson,state.stage,state.frame]);
 function selectLesson(index:number){setState(s=>({...s,lesson:index,stage:0,frame:0}));setChoice(null);setChecked(false);setHint(false)}
 function selectLanguage(language:Language){setState(s=>({...s,language,stage:0,frame:0}));setChoice(null);setChecked(false);setHint(false)}
 function check(){if(choice===null)return;setChecked(true);if(choice===lesson.correct)setState(s=>({...s,stage:3,done:[...new Set([...s.done,s.lesson])]}))}
 const visible=(catalog??[]).filter(x=>!x.language||x.language===state.language);
 return <div ref={root} className="jd-demo space-y-6">
  <Heading eyebrow="Learn by doing" title="Your learning journey" description="Understand why a concept matters, trace how it works, practise it, then check your understanding."/>
  <section className="jd-hero rounded-3xl p-6 text-slate-900">
   <div className="flex flex-wrap items-start justify-between gap-3"><div><p className="text-xs font-semibold uppercase tracking-wider text-emerald-800">Interactive teaching demo</p><h2 className="mt-1 text-xl font-semibold">Programming foundations</h2><p className="mt-2 text-sm text-slate-700">Five original sample lessons · no diagnostic required. This preview does not award mastery, XP or verified progress.</p></div><div className="jd-ring" aria-label={state.done.length+" of "+lessons.length+" demo checks"} style={{background:"conic-gradient(#246448 "+(state.done.length/lessons.length*360)+"deg,#d6e5d8 0deg)"}}><span>{state.done.length}/{lessons.length}</span></div></div>
   <div className="mt-4 flex flex-wrap gap-2" aria-label="Programming language">{languages.map(l=><button key={l} aria-pressed={state.language===l} onClick={()=>selectLanguage(l)} className={"rounded-lg border px-4 py-2 text-sm font-medium "+(state.language===l?"border-emerald-800 bg-emerald-800 text-white":"border-slate-300 bg-white text-slate-800")}>{labels[l]}</button>)}</div>
  </section>
  <div className="jd-grid">
   <nav aria-label="Sample lessons" className={panel+" space-y-2 self-start"}>{lessons.map((l,i)=><button key={l.id} aria-current={i===state.lesson?"step":undefined} onClick={()=>selectLesson(i)} className={"flex w-full items-center gap-3 rounded-xl p-3 text-left text-sm "+(i===state.lesson?"bg-[#155b43] text-white":"bg-slate-50 text-slate-800 hover:bg-slate-100")}><span className="w-5 shrink-0">{state.done.includes(i)?<CheckCircle2 size={18}/>:String(i+1).padStart(2,"0")}</span><span>{l.title}</span></button>)}</nav>
   <article className={panel+" min-w-0 space-y-5"} aria-label="Interactive lesson">
    <div className="flex flex-wrap gap-2">{stages.map((s,i)=><span key={s} aria-current={state.stage===i?"step":undefined} className={"rounded-full px-3 py-1 text-xs font-semibold "+(state.stage===i?"bg-emerald-800 text-white":"bg-slate-100 text-slate-600")}>{i+1}. {s}</span>)}</div>
    <h2 className="text-2xl font-bold tracking-tight">{lesson.title}</h2>
    <div data-journey-enter key={lesson.id+":"+state.stage+":"+state.frame}>
     {state.stage===0&&<div className="space-y-4"><div className="rounded-xl border border-emerald-200 bg-emerald-50 p-4"><h3 className="font-semibold text-emerald-900">Why it matters</h3><p className="mt-2 text-slate-800">{lesson.purpose}</p></div><h3 className="font-semibold">Build the mental model</h3><p className="leading-relaxed text-slate-700">{lesson.intuition}</p><ConceptVisual state={state}/><button className={primary} onClick={()=>setState(s=>({...s,stage:1,frame:0}))}>Start interactive trace <ArrowRight size={16} className="ml-1 inline"/></button></div>}
     {state.stage===1&&<div className="space-y-4"><p className="text-sm text-slate-600">Step through the worked example. The trace illustrates program state; it is not a live compiler run. C/C++/Java snippets omit surrounding boilerplate.</p><div className="overflow-x-auto rounded-xl bg-[#162b25] p-4 font-mono text-sm text-[#e8f5eb]">{lesson.code[state.language].split("\n").map((line,i)=><div key={i} className={"whitespace-pre rounded px-2 py-1 "+(i===frame.line?"bg-[#376b50] text-white":"")}><span className="mr-3 select-none text-[#abc5b7]">{i+1}</span>{line}</div>)}</div><ConceptVisual state={state}/><div className="flex flex-wrap gap-2">{Object.entries(frame.values).map(([key,value])=><div key={key} className="min-w-20 rounded-xl border border-emerald-200 bg-emerald-50 p-3"><p className="text-xs text-emerald-900">{key}</p><p className="font-mono text-lg font-bold text-slate-900">{value}</p></div>)}</div><p aria-live="polite" className="rounded-xl bg-slate-50 p-4 text-sm text-slate-800">{frame.note}{frame.output!==undefined&&<span className="mt-2 block font-mono font-semibold">Output: {frame.output}</span>}</p><div className="flex flex-wrap items-center gap-3"><button disabled={state.frame===0} className="rounded-lg border border-slate-300 px-3 py-2 text-sm disabled:opacity-40" onClick={()=>setState(s=>({...s,frame:s.frame-1}))}><ChevronLeft className="inline" size={15}/> Previous</button><span className="text-sm text-slate-600">Step {state.frame+1}/{lesson.frames.length}</span><button className={primary} onClick={()=>setState(s=>s.frame+1<lesson.frames.length?{...s,frame:s.frame+1}:{...s,stage:2})}>{state.frame+1<lesson.frames.length?"Next trace step":"Try a question"} <Play size={14} className="inline"/></button></div></div>}
     {state.stage===2&&<div className="space-y-4"><h3 className="text-lg font-semibold">{lesson.question}</h3><div className="grid gap-2">{lesson.options.map((o,i)=><button key={o} aria-pressed={choice===i} onClick={()=>{setChoice(i);setChecked(false)}} className={"rounded-xl border p-3 text-left "+(choice===i?"border-emerald-800 bg-emerald-50":"border-slate-300 bg-white")}>{o}</button>)}</div>{hint&&<p className="rounded-lg bg-amber-50 p-3 text-sm text-amber-900">{lesson.hint}</p>}{checked&&choice!==lesson.correct&&<p role="alert" className="rounded-lg bg-rose-50 p-3 text-sm text-rose-900">Not quite. Use the hint, revisit the trace and try another answer.</p>}<div className="flex flex-wrap gap-3"><button disabled={choice===null} className={primary} onClick={check}>Check understanding</button><button className="rounded-lg border border-slate-300 px-3 py-2 text-sm" onClick={()=>setHint(h=>!h)}><Lightbulb size={16} className="inline"/> {hint?"Hide hint":"Get a hint"}</button><button className="text-sm underline" onClick={()=>setState(s=>({...s,stage:1}))}>Review trace</button></div></div>}
     {state.stage===3&&<div className="space-y-4"><div className="rounded-xl border border-emerald-200 bg-emerald-50 p-5"><CheckCircle2 className="text-emerald-800"/><h3 className="mt-2 text-xl font-semibold text-emerald-900">Demo check passed</h3><p className="mt-2 text-slate-800">{lesson.explanation}</p><p className="mt-2 text-xs text-slate-600">Saved in this browser tab only. Not a verified assessment.</p></div><button className={primary} onClick={()=>state.lesson+1<lessons.length?selectLesson(state.lesson+1):selectLesson(0)}>{state.lesson+1<lessons.length?"Continue to next concept":"Return to the first concept"} <ArrowRight size={16} className="inline"/></button><button className="ml-3 text-sm underline" onClick={()=>selectLesson(state.lesson)}>Repeat lesson</button></div>}
    </div>
   </article>
   <CaptainByte state={state} wrong={checked&&choice!==lesson.correct} hint={hint}/>
  </div>
  <section className={panel}><div className="flex flex-wrap items-center justify-between gap-3"><h2 className="text-xl font-semibold"><BookOpen size={20} className="mr-2 inline text-emerald-800"/> Released learning library</h2><Link className="text-sm font-medium text-emerald-800 underline" to="/prepare?area=progress">View recorded evidence</Link></div>
   {catalogError?<div className="mt-3 flex flex-wrap items-center gap-3"><p role="alert" className="text-sm text-slate-700">Could not load the live catalog. The demo above remains available.</p><button className="rounded-lg border px-3 py-2 text-sm" onClick={()=>setRetry(r=>r+1)}><RotateCcw size={15} className="inline"/> Retry</button></div>:catalog===null?<p role="status" className="mt-3 text-sm text-slate-600">Loading reviewed lessons…</p>:visible.length===0?<p className="mt-3 text-sm text-slate-700">No released lessons for this language yet. The demo is separate from the published curriculum.</p>:<div className="mt-4 grid gap-3 sm:grid-cols-2">{visible.map(l=><Link key={l.id} to={"/lessons/"+encodeURIComponent(l.id)} className="rounded-xl border border-slate-200 p-4 hover:border-emerald-700"><p className="text-xs text-slate-600">{l.domain??"Foundations"} · {l.duration_min??l.est_minutes??0} min</p><h3 className="mt-1 font-semibold">{l.title}</h3><span className="mt-2 inline-block text-sm font-medium text-emerald-800">Start lesson →</span></Link>)}</div>}
  </section>
 </div>
}
