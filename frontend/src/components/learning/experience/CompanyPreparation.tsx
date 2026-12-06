import React,{useEffect,useState} from 'react';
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
 const [mode,setMode]=useState<'revision'|'guided'|'hybrid'>('revision');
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
 return <section className="space-y-5">
 <div className="rounded-2xl border border-slate-200 bg-white p-5"><p className="text-xs font-semibold uppercase tracking-widest text-slate-500">Placement preparation</p><h2 className="mt-2 text-2xl font-semibold">One skill system. Your target company.</h2><p className="mt-2 text-sm text-slate-600">Study transferable patterns or focus on a company and role. Your learning evidence is shared across both.</p>
 <div className="mt-5 grid gap-4 sm:grid-cols-2"><label className="text-sm font-medium">Preparation lens<select className="mt-2 block w-full rounded-xl border p-3" value={company} onChange={e=>{const id=e.target.value;setCompany(id);setRole(companies.find(c=>c.id===id)?.roles[0]||'');setDomain('');setSkill('');setPage(1)}}><option value="unified">Unified placement preparation</option>{companies.map(c=><option value={c.id} key={c.id}>{c.name}{c.status==='blueprint_pending'?' · blueprint pending':''}</option>)}</select></label>
 {selected?.roles.length?<label className="text-sm font-medium">Target role<select className="mt-2 block w-full rounded-xl border p-3" value={role} onChange={e=>{setRole(e.target.value);setDomain('');setSkill('');setPage(1)}}>{selected.roles.map(r=><option key={r} value={r}>{label(r)}</option>)}</select></label>:null}</div>
 <div className="mt-4 grid grid-cols-2 gap-2 sm:grid-cols-3 lg:grid-cols-5">{companies.map(c=><button key={c.id} aria-pressed={company===c.id} onClick={()=>{setCompany(c.id);setRole(c.roles[0]||'');setDomain('');setSkill('');setPage(1);setMode('revision')}} className={"rounded-lg border px-3 py-2 text-left text-sm "+(company===c.id?"border-blue-600 bg-blue-50 font-semibold":"bg-white")}><span className="block">{c.name}</span><span className="block text-xs text-slate-500">{c.tagged_questions.toLocaleString()} tagged</span></button>)}</div>
 <p className="mt-3 text-xs text-slate-500">Company tags indicate source relevance, not proof that a question appeared in an actual employer exam.</p></div>
 {error&&<div role="alert" className="rounded-xl border border-red-200 p-4 text-sm">{error} <button className="underline" onClick={()=>setRetry(n=>n+1)}>Retry</button></div>}
 <div className="flex flex-wrap gap-2">{(['revision','guided','hybrid'] as const).map(m=><button key={m} onClick={()=>{setSkill('');setPage(1);setMode(m)}} className={'rounded-lg border px-4 py-2 text-sm font-semibold '+(mode===m?'bg-blue-700 text-white':'bg-white')}>{m==='revision'?'Question bank':m==='guided'?'Guided learning':'Hybrid prep'}</button>)}</div>
 {mode!=='guided'&&<CuratedRevision key={mode+':'+company} company={mode==='hybrid'?'unified':company} hybridMode={mode==='hybrid'} onLearnSkill={id=>{setCompany('unified');setRole('');setDomain('');setSkill(id);setPage(1);setMode('guided')}}/>}
 {mode==='guided'&&loading&&!error&&<p role="status" className="p-4 text-sm text-slate-600">Loading released preparation activities…</p>}
 {mode==='guided'&&lens&&<>{skill&&<div className="flex items-center justify-between rounded-xl border p-3 text-sm"><span>Focused skill: {label(skill)}</span><button className="underline" onClick={()=>{setSkill('');setPage(1)}}>All skills</button></div>}<div className="rounded-xl border p-4"><h3 className="font-semibold">Preparation coverage</h3><p className="mt-1 text-sm text-slate-600">{lens.blueprint_status==='blueprint_pending'?'Company-specific blueprint is pending; showing shared preparation, not an employer-specific curriculum.':lens.note}</p><p className="mt-2 text-sm">Relevant skills with recorded evidence: {lens.measured_relevant_skills}. Employer readiness is not yet certified.</p>
 <div className="mt-4 grid gap-2 sm:grid-cols-2 lg:grid-cols-3"><button className={'rounded-xl border p-3 text-left '+(!domain?'border-blue-600 bg-blue-50':'')} onClick={()=>{setDomain('');setSkill('');setPage(1)}}>All domains</button>{lens.sections.map(s=><button key={s.domain} className={'rounded-xl border p-3 text-left '+(domain===s.domain?'border-blue-600 bg-blue-50':'')} onClick={()=>{setDomain(s.domain);setSkill('');setPage(1)}}><span className="font-medium capitalize">{label(s.domain)}</span><span className="block text-xs text-slate-500">{s.released_lessons} lessons · {s.released_practice} practice · {s.available_checks} check skills</span><span className="block text-xs text-slate-500">{s.eligible_activities} available to start</span></button>)}</div></div>
 <div className="flex items-center justify-between"><h3 className="font-semibold">Learning activities ({lens.total})</h3><button className="text-sm underline" onClick={()=>navigate('/prepare?area=today')}>Go to personalized Today plan</button></div>
 {lens.activities.length?<div className="grid gap-3 xl:grid-cols-2">{lens.activities.map(a=><article key={a.id} className="rounded-xl border bg-white p-4"><p className="text-xs uppercase text-slate-500">{label(a.domain)} · {a.kind} · {a.minutes} min</p><h4 className="mt-2 font-semibold">{a.title}</h4><p className="mt-2 text-sm text-slate-600">{a.reason}</p><button className="mt-3 rounded-lg bg-blue-700 px-3 py-2 text-sm font-semibold text-white disabled:bg-slate-200 disabled:text-slate-500" disabled={!a.launchable||!a.destination} onClick={()=>{if(a.destination&&a.launchable)navigate(a.destination)}}>{a.launchable?'Start activity':'Unavailable'}</button></article>)}</div>:<p className="rounded-xl border p-4 text-sm text-slate-600">No released activities in this selection. Source banks require verified release metadata before learners can access them.</p>}
 <div className="flex items-center justify-between"><button disabled={page===1} className="rounded-lg border px-3 py-2 disabled:opacity-40" onClick={()=>setPage(p=>p-1)}>Previous</button><span className="text-sm">Page {lens.page} of {lens.pages}</span><button disabled={page>=lens.pages} className="rounded-lg border px-3 py-2 disabled:opacity-40" onClick={()=>setPage(p=>p+1)}>Next</button></div></>}
 </section>
}
