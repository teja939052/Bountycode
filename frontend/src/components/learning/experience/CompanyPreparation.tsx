import {chapterGroups} from './journeyChapters';
import ChapterLandscape from './ChapterLandscape';
import './expeditionMotion.css';
import {useEffect,useState} from 'react';
import {BookOpen, ArrowRight, ChevronDown} from 'lucide-react';
import CuratedRevision from './CuratedRevision';
import {useNavigate} from 'react-router-dom';
import {requestWithRetry as request} from '../../../services/api/request';
type Company={id:string;name:string;roles:string[];status:string;tagged_questions:number};
type Activity={id:string;title:string;domain:string;kind:string;minutes:number;launchable:boolean;destination:string|null;reason:string;relevance:string};
type Section={domain:string;skills:number;released_lessons:number;released_practice:number;available_checks:number;eligible_activities:number;completed_lessons:number;completed_practice:number;required_skills:number;mastered_skills:number;measured_skills:number};
type Lens={company:string;role:string;sections:Section[];activities:Activity[];total:number;page:number;pages:number;blueprint_status:string;measured_relevant_skills:number;readiness:{required_skills:number;measured_skills:number;mastered_skills:number;measurement_coverage:number;score:null};note:string};
const label=(value:string)=>value.replaceAll('_',' ').replaceAll('.',' · ');
export default function CompanyPreparation({initialCompany,initialRole}:{initialCompany?:string;initialRole?:string}){
 const navigate=useNavigate();
 const [mode,setMode]=useState<'revision'|'guided'|'hybrid'>('guided');
 const [companies,setCompanies]=useState<Company[]>([]);
 const [companyQuery,setCompanyQuery]=useState('');
 const [directoryOpen,setDirectoryOpen]=useState(false);
 const [openChapter,setOpenChapter]=useState<string|null>(null);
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
 const recommended=lens?.activities.find(a=>a.launchable&&a.destination);

 const groups=chapterGroups(lens?.sections??[],s=>s.domain);
 const current=groups.find(g=>g.chapter.id===openChapter)??groups.find(g=>g.items.some(s=>s.domain===recommended?.domain))??groups[0];
 const changeCompany=(id:string)=>{setCompany(id);setRole(companies.find(c=>c.id===id)?.roles[0]||'');setDomain('');setSkill('');setPage(1);setMode('guided');setOpenChapter(null);setDirectoryOpen(false)};
 const chooseDomain=(id:string)=>{setDomain(id);setSkill('');setPage(1)};
 return <section className="bc-company space-y-6" aria-label="Placement expedition">
 <header><p className="text-xs font-semibold uppercase tracking-widest text-emerald-800">Your destination</p><h1 className="mt-2 text-3xl font-semibold tracking-tight">{company==='unified'?'One journey. Many opportunities.':selected?.name??label(company)}</h1><p className="mt-2 max-w-xl text-sm text-slate-600">Build transferable skills once. Explore a role-specific route when you need it. Your recorded progress follows you.</p></header>
 <section className="bc-destination-strip"><div><p className="text-xs font-semibold uppercase text-emerald-800">Preparation route</p><h2 className="mt-1 text-xl font-semibold">{company==='unified'?'Unified preparation':selected?.name??label(company)}</h2>{selected?.roles.length?<label className="mt-2 block text-sm">Role <select value={role} className="ml-1 rounded-lg border bg-white p-2" onChange={e=>{setRole(e.target.value);chooseDomain('')}}>{selected.roles.map(r=><option key={r} value={r}>{label(r)}</option>)}</select></label>:<p className="mt-1 text-sm text-slate-600">Shared placement curriculum</p>}</div><button className="rounded-lg border border-emerald-700 bg-white px-3 py-2 text-sm font-semibold text-emerald-800" aria-expanded={directoryOpen} onClick={()=>setDirectoryOpen(v=>!v)}>Change route <ChevronDown className="inline" size={16}/></button></section>
 {directoryOpen&&<section className="rounded-xl border p-4"><label className="block text-sm font-medium">Find your target<input value={companyQuery} onChange={e=>setCompanyQuery(e.target.value)} placeholder="Search companies" className="mt-2 w-full rounded-lg border p-3"/></label><button className="mt-3 block w-full rounded-lg border p-3 text-left font-semibold" onClick={()=>changeCompany('unified')}>Unified preparation</button><div className="mt-2 grid max-h-64 gap-2 overflow-y-auto sm:grid-cols-2">{companies.filter(c=>c.name.toLowerCase().includes(companyQuery.trim().toLowerCase())).map(c=><button key={c.id} onClick={()=>changeCompany(c.id)} className="rounded-lg border p-3 text-left hover:bg-emerald-50"><strong className="block">{c.name}</strong><small className="text-slate-600">{c.status==='blueprint_pending'?'Blueprint pending':c.tagged_questions.toLocaleString()+' source-tagged questions'}</small></button>)}</div></section>}
 <nav aria-label="Preparation view" className="flex flex-wrap gap-2 border-b border-emerald-100 pb-3">{([{id:'guided',title:'Your route'},{id:'hybrid',title:'Shared patterns'},{id:'revision',title:'Question library'}] as const).map(m=><button key={m.id} aria-pressed={mode===m.id} className={'rounded-lg px-4 py-2 text-sm '+(mode===m.id?'bg-emerald-800 font-semibold text-white':'text-slate-600 hover:bg-emerald-50')} onClick={()=>{setMode(m.id);setPage(1)}}>{m.title}</button>)}</nav>
 {error&&<p role="alert" className="rounded-xl border border-red-200 p-4 text-sm">{error} <button onClick={()=>setRetry(n=>n+1)} className="underline">Retry</button></p>}
 {mode!=='guided'?<CuratedRevision key={mode+':'+company} company={mode==='hybrid'?'unified':company} hybridMode={mode==='hybrid'} onLearnSkill={id=>{changeCompany('unified');setSkill(id)}}/>:loading&&!error?<p role="status">Charting your route…</p>:lens&&<>
 <section className="bc-destination-strip"><div><p className="text-xs font-semibold uppercase text-emerald-800">Suggested next activity</p><h2 className="mt-1 text-xl font-semibold">{recommended?.title??'Explore an available module'}</h2><p className="mt-2 text-sm text-slate-600">{recommended?recommended.minutes+' min · '+label(recommended.kind):'No eligible activity in this selection.'}</p></div>{recommended?.destination&&<button className="rounded-lg bg-emerald-800 px-4 py-3 text-sm font-semibold text-white" onClick={()=>navigate(recommended.destination!)}>Start <ArrowRight className="inline" size={16}/></button>}</section>
 <section className="rounded-xl border p-4"><div className="flex flex-wrap items-center justify-between gap-3"><div><h2 className="font-semibold">Evidence coverage</h2><p className="text-sm text-slate-600">{lens.readiness.measured_skills} of {lens.readiness.required_skills} relevant skills measured · {lens.readiness.mastered_skills} mastered</p></div><button className="rounded-lg border px-4 py-3 text-sm font-semibold" onClick={()=>navigate("/mock-oa?"+new URLSearchParams({company,role}).toString())}>Timed practice</button></div><p className="mt-2 text-xs text-slate-600">Not a hiring prediction. Timed practice uses released shared questions, not an official employer exam.</p></section>
 <div><h2 className="text-xl font-semibold">Your preparation chapters</h2><p className="mt-1 text-sm text-slate-600">Choose one chapter. Each contains the same canonical skills used by your daily plan.</p></div>
 <div className="bc-chapter-grid">{groups.map(g=>{const total=g.items.reduce((n,s)=>n+s.required_skills,0),mastered=g.items.reduce((n,s)=>n+s.mastered_skills,0);return <button key={g.chapter.id} aria-pressed={current?.chapter.id===g.chapter.id} className="bc-chapter-card" onClick={()=>{setOpenChapter(g.chapter.id);chooseDomain(g.items[0].domain)}}><ChapterLandscape chapter={g.chapter.id} active={current?.chapter.id===g.chapter.id}/><span><strong>{g.chapter.name}</strong><small>{g.chapter.subtitle}</small><small>{mastered}/{total} mapped skills mastered</small></span></button>})}</div>
 {current&&<section className="rounded-2xl border border-emerald-100 p-4"><h3 className="text-lg font-semibold">{current.chapter.subtitle}</h3><div className="mt-3 flex flex-wrap gap-2">{current.items.map(s=><button key={s.domain} aria-pressed={domain===s.domain} onClick={()=>chooseDomain(s.domain)} className={'rounded-lg border px-3 py-2 text-sm capitalize '+(domain===s.domain?'bg-emerald-50 border-emerald-800':'')}>{label(s.domain)} · {s.mastered_skills}/{s.required_skills}</button>)}</div>{!domain&&<p className="mt-3 text-sm text-slate-600">Choose a module to narrow the list below.</p>}</section>}
 {skill&&<button className="text-sm text-emerald-800 underline" onClick={()=>{setSkill('');setPage(1)}}>Clear skill filter: {label(skill)}</button>}
 <details className="rounded-xl border p-4" open={Boolean(domain||skill)}><summary className="cursor-pointer font-semibold">Explore activities · {lens.total}</summary><div className="mt-3 divide-y">{lens.activities.map(a=><div key={a.id} className="flex items-center gap-3 py-3"><BookOpen size={19} className="shrink-0 text-emerald-800"/><div className="min-w-0 flex-1"><strong className="block text-sm">{a.title}</strong><small className="text-slate-600">{label(a.kind)} · {a.minutes} min · {a.reason}</small></div><button disabled={!a.launchable||!a.destination} className="rounded-lg border px-3 py-2 text-sm disabled:opacity-40" onClick={()=>{if(a.destination)navigate(a.destination)}}>{a.launchable?'Start':'Unavailable'}</button></div>)}</div>{!lens.activities.length&&<p className="mt-3 text-sm">No released activities in this selection.</p>}<div className="mt-3 flex justify-between text-sm"><button disabled={page===1} onClick={()=>setPage(p=>p-1)} className="rounded border px-3 py-2 disabled:opacity-40">Previous</button><span>{lens.page} / {lens.pages}</span><button disabled={page>=lens.pages} onClick={()=>setPage(p=>p+1)} className="rounded border px-3 py-2 disabled:opacity-40">Next</button></div></details>
 <details className="rounded-lg border p-3 text-xs text-slate-600"><summary className="cursor-pointer font-medium">About this route</summary><p className="mt-2">{lens.blueprint_status==='blueprint_pending'?'Company blueprint pending: shared preparation only.':lens.note} Source tags are not proof of actual employer exam questions. Readiness is not certified.</p></details>
 <button className="text-sm font-semibold text-emerald-800 underline" onClick={()=>navigate('/dashboard')}>Return to your personal plan</button></>}
 </section>
}
