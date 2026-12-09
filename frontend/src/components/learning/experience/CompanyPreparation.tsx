import React,{useEffect,useState,useRef} from 'react';
import {gsap} from 'gsap';
import {BookOpen, Library, Layers3, ArrowRight} from 'lucide-react';
import CuratedRevision from './CuratedRevision';
import {useNavigate} from 'react-router-dom';
import {requestWithRetry as request} from '../../../services/api/request';
type Company={id:string;name:string;roles:string[];status:string;tagged_questions:number};
type Activity={id:string;title:string;domain:string;kind:string;minutes:number;launchable:boolean;destination:string|null;reason:string;relevance:string};
type Section={domain:string;skills:number;released_lessons:number;released_practice:number;available_checks:number;eligible_activities:number};
type Lens={company:string;role:string;sections:Section[];activities:Activity[];total:number;page:number;pages:number;blueprint_status:string;measured_relevant_skills:number;note:string};
const label=(value:string)=>value.replaceAll('_',' ').replaceAll('.',' · ');
export default function CompanyPreparation({initialCompany,initialRole}:{initialCompany?:string;initialRole?:string}){
 const navigate=useNavigate();
 const [mode,setMode]=useState<'revision'|'guided'|'hybrid'>('guided');
 const [companies,setCompanies]=useState<Company[]>([]);
 const [company,setCompany]=useState(initialCompany||'unified');
 const [role,setRole]=useState(initialRole||'');
 const [domain,setDomain]=useState('');
 const [skill,setSkill]=useState('');
 const [page,setPage]=useState(1);
 const [lens,setLens]=useState<Lens|null>(null);
 const [error,setError]=useState('');
 const [loading,setLoading]=useState(true);
 const [directoryReady,setDirectoryReady]=useState(false);
 const [retry,setRetry]=useState(0);
 useEffect(()=>{let live=true;request<{companies:Company[]}>('/api/v1/company-prep/directory',{cache:'no-store'}).then(r=>{if(live){setCompanies(r.companies);setDirectoryReady(true);const selected=r.companies.find(c=>c.id===company);if(selected?.roles.length&&!selected.roles.includes(role))setRole(selected.roles[0]);}}).catch(e=>{if(live){setError(e instanceof Error?e.message:'Unable to load company directory');setLoading(false)}});return()=>{live=false}},[retry]);
 useEffect(()=>{if(!directoryReady||mode!=='guided')return;const selected=companies.find(c=>c.id===company);if(selected?.roles.length&&!selected.roles.includes(role))return;let live=true;setLoading(true);setLens(null);setError('');
 const query=new URLSearchParams({role,domain,skill,page:String(page),limit:'24'});
 request<Lens>('/api/v1/company-prep/lens/'+encodeURIComponent(company)+'?'+query,{cache:'no-store'}).then(r=>{if(live)setLens(r)}).catch(e=>{if(live)setError(e instanceof Error?e.message:'Unable to load preparation')}).finally(()=>{if(live)setLoading(false)});
 return()=>{live=false}},[directoryReady,companies,company,role,domain,skill,page,retry,mode]);
 const selected=companies.find(c=>c.id===company);
 const grid=useRef<HTMLDivElement>(null);
 useEffect(()=>{if(!grid.current||!companies.length||window.matchMedia?.('(prefers-reduced-motion: reduce)').matches)return;const ctx=gsap.context(()=>{gsap.fromTo('[data-company-card]',{y:7},{y:0,stagger:0.018,duration:0.25,ease:'power2.out',clearProps:'transform'})},grid.current);return()=>ctx.revert()},[companies]);
 return <section className="bc-company space-y-5">
 <div className="bc-hero rounded-2xl border border-slate-200 bg-white p-5 sm:p-7"><p className="text-xs font-semibold uppercase tracking-widest text-slate-500">Placement preparation</p><h2 className="mt-2 text-2xl font-semibold">Prepare once. Target the right company.</h2><p className="mt-2 text-sm text-slate-600">Study transferable patterns or focus on a company and role. Your learning evidence is shared across both.</p>
 <div className="mt-5 grid gap-4 sm:grid-cols-2"><label className="text-sm font-medium">Preparation lens<select className="mt-2 block w-full rounded-xl border p-3" value={company} onChange={e=>{const id=e.target.value;setCompany(id);setRole(companies.find(c=>c.id===id)?.roles[0]||'');setDomain('');setSkill('');setPage(1)}}><option value="unified">Unified placement preparation</option>{companies.map(c=><option value={c.id} key={c.id}>{c.name}{c.status==='blueprint_pending'?' · blueprint pending':''}</option>)}</select></label>
 {selected?.roles.length?<label className="text-sm font-medium">Target role<select className="mt-2 block w-full rounded-xl border p-3" value={role} onChange={e=>{setRole(e.target.value);setDomain('');setSkill('');setPage(1)}}>{selected.roles.map(r=><option key={r} value={r}>{label(r)}</option>)}</select></label>:null}</div>
 <div ref={grid} className="mt-5 grid grid-cols-2 gap-2 sm:grid-cols-3 xl:grid-cols-5">{companies.map(c=><button data-company-card key={c.id} aria-pressed={company===c.id} onClick={()=>{setCompany(c.id);setRole(c.roles[0]||'');setDomain('');setSkill('');setPage(1);setMode('guided')}} className={"bc-choice rounded-xl border p-3 text-left text-sm "+(company===c.id?"border-emerald-700 bg-emerald-50 font-semibold":"bg-white")}><span className="block break-words font-semibold">{c.name}</span><span className="block text-xs text-slate-500">{c.tagged_questions.toLocaleString()} tagged</span></button>)}</div>
 <p className="mt-3 text-xs text-slate-500">Company tags indicate source relevance, not proof that a question appeared in an actual employer exam.</p></div>
 {error&&<div role="alert" className="rounded-xl border border-red-200 p-4 text-sm">{error} <button className="underline" onClick={()=>setRetry(n=>n+1)}>Retry</button></div>}
 <div aria-label="Preparation mode" className="grid gap-2 sm:grid-cols-3">{([{id:"revision",title:"Question bank",desc:"Browse and revise",Icon:Library},{id:"guided",title:"Company roadmap",desc:"Modules and released missions",Icon:BookOpen},{id:"hybrid",title:"Hybrid prep",desc:"Patterns across companies",Icon:Layers3}] as const).map(({id,title,desc,Icon})=><button key={id} aria-pressed={mode===id} onClick={()=>{setSkill("");setPage(1);setMode(id)}} className={"bc-choice flex items-center gap-3 rounded-xl border p-4 text-left "+(mode===id?"border-emerald-700 bg-emerald-50":"bg-white")}><Icon size={22} className="shrink-0 text-emerald-800" aria-hidden/><span className="min-w-0 flex-1"><span className="block font-semibold">{title}</span><span className="block text-xs text-slate-600">{desc}</span></span><ArrowRight size={16} className="shrink-0" aria-hidden/></button>)}</div>
 {mode!=='guided'&&<CuratedRevision key={mode+':'+company} company={mode==='hybrid'?'unified':company} hybridMode={mode==='hybrid'} onLearnSkill={id=>{setCompany('unified');setRole('');setDomain('');setSkill(id);setPage(1);setMode('guided')}}/>}
 {mode==='guided'&&loading&&!error&&<p role="status" className="p-4 text-sm text-slate-600">Loading released preparation activities…</p>}
 {mode==='guided'&&lens&&<>{skill&&<div className="flex items-center justify-between rounded-xl border p-3 text-sm"><span>Focused skill: {label(skill)}</span><button className="underline" onClick={()=>{setSkill('');setPage(1)}}>All skills</button></div>}<div className="rounded-xl border p-4"><h3 className="font-semibold">Your preparation roadmap</h3><p className="mt-1 text-sm text-slate-600">{lens.blueprint_status==='blueprint_pending'?'Company-specific blueprint is pending; showing shared preparation, not an employer-specific curriculum.':lens.note}</p><p className="mt-2 text-sm">Relevant skills with recorded evidence: {lens.measured_relevant_skills}. Employer readiness is not yet certified.</p>
 <div className="mt-4 grid gap-2"><button className={'rounded-xl border p-3 text-left '+(!domain?'border-emerald-700 bg-emerald-50':'')} onClick={()=>{setDomain('');setSkill('');setPage(1)}}>All domains</button>{lens.sections.map((s,i)=><button key={s.domain} className={'rounded-xl border p-3 text-left '+(domain===s.domain?'border-emerald-700 bg-emerald-50':'')} onClick={()=>{setDomain(s.domain);setSkill('');setPage(1)}}><span className="mr-3 inline-grid h-8 w-8 place-items-center rounded-full bg-emerald-50 font-semibold text-emerald-800">{i+1}</span><span className="font-medium capitalize">{label(s.domain)}</span><span className="block text-xs text-slate-500">{s.released_lessons} lessons · {s.released_practice} practice · {s.available_checks} check skills</span><span className="block text-xs text-slate-500">{s.eligible_activities} available to start</span></button>)}</div></div>
 <div className="flex items-center justify-between"><h3 className="font-semibold">Learning activities ({lens.total})</h3><button className="text-sm underline" onClick={()=>navigate('/prepare?area=today')}>Go to personalized Today plan</button></div>
 {lens.activities.length?<div className="grid gap-3 xl:grid-cols-2">{lens.activities.map(a=><article key={a.id} className="rounded-xl border bg-white p-4"><p className="text-xs uppercase text-slate-500">{label(a.domain)} · {a.kind} · {a.minutes} min</p><h4 className="mt-2 font-semibold">{a.title}</h4><p className="mt-2 text-sm text-slate-600">{a.reason}</p><button className="mt-3 rounded-lg bg-emerald-800 px-3 py-2 text-sm font-semibold text-white disabled:bg-slate-200 disabled:text-slate-500" disabled={!a.launchable||!a.destination} onClick={()=>{if(a.destination&&a.launchable)navigate(a.destination)}}>{a.launchable?'Start activity':'Unavailable'}</button></article>)}</div>:<p className="rounded-xl border p-4 text-sm text-slate-600">No released activities in this selection. Source banks require verified release metadata before learners can access them.</p>}
 <div className="flex items-center justify-between"><button disabled={page===1} className="rounded-lg border px-3 py-2 disabled:opacity-40" onClick={()=>setPage(p=>p-1)}>Previous</button><span className="text-sm">Page {lens.page} of {lens.pages}</span><button disabled={page>=lens.pages} className="rounded-lg border px-3 py-2 disabled:opacity-40" onClick={()=>setPage(p=>p+1)}>Next</button></div></>}
 </section>
}
