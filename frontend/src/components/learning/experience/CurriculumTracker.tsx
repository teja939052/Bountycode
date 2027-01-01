import {useEffect,useRef,useState} from 'react';
import {Link} from 'react-router-dom';
import {gsap} from 'gsap';
import {ChevronDown,ArrowRight} from 'lucide-react';

import {curriculumStageLabels,type CurriculumSequence} from './curriculumSequence';

type Status='mastered'|'developing'|'learning'|'unmeasured';
type Skill={skill_id:string;status:Status;mastery_level:number|null;independent_count:number;formative_completed:boolean;released_activities:number;remaining_activities:number;inventory_status:'no_release'|'completed_inventory'|'available'|'prerequisite_blocked';prerequisite_mapping_blocked_activities?:number;prerequisite_graph_defined?:boolean;prerequisites:string[];unmet_prerequisites:string[];review_due:boolean;repair_open:boolean;curriculum?:CurriculumSequence};
type Totals=Record<Status,number>&{required:number;review_due:number;repair_open:number;content_gap:number;prerequisite_mapping_blocked_activities?:number;skills_without_graph_definition?:number};
type Domain=Totals&{domain:string;skills:Skill[]};
export type Tracker={version:1;summary:Totals;domains:Domain[]};
const legend:{key:Status;label:string;color:string}[]=[
 {key:'mastered',label:'Mastered',color:'#146b43'},
 {key:'developing',label:'Developing',color:'#83ae91'},
 {key:'learning',label:'Learning',color:'#b9a577'},
 {key:'unmeasured',label:'Not measured',color:'#e6e9e3'}
];
const title=(id:string)=>id.replaceAll('_',' ').replaceAll('.',' · ');
const skillName=(id:string)=>title(id.split('.').slice(1).join('.'));
const availability={no_release:'Content not released',completed_inventory:'Released activities completed',available:'Released activities remain',prerequisite_blocked:'Prerequisite blocked'};
function Meter({totals}:{totals:Totals}){
 return <span className="flex h-2.5 overflow-hidden rounded bg-[#e6e9e3]" role="img" aria-label={legend.map(s=>s.label+': '+totals[s.key]).join(', ')}>
 {legend.map(s=><span key={s.key} style={{width:100*totals[s.key]/Math.max(1,totals.required)+'%',background:s.color}}/>)}</span>
}
export default function CurriculumTracker({tracker,asOf,nextSkillId,compact=false}:{tracker:Tracker;asOf?:string;nextSkillId?:string;compact?:boolean}){
 const root=useRef<HTMLDivElement>(null);
 const [expanded,setExpanded]=useState<string|null>(null),[all,setAll]=useState(false),[filter,setFilter]=useState<'all'|'repair'|'review'|'gap'>('all');
 const totals=tracker.summary;
 const mappingBlocked=totals.prerequisite_mapping_blocked_activities??tracker.domains.reduce((n,d)=>n+(d.prerequisite_mapping_blocked_activities??0),0);
 const skillsWithoutGraph=totals.skills_without_graph_definition??tracker.domains.reduce((n,d)=>n+(d.skills_without_graph_definition??0),0);
 const ordered=[...tracker.domains].sort((a,b)=>Number(b.skills.some(s=>s.skill_id===nextSkillId))-Number(a.skills.some(s=>s.skill_id===nextSkillId))||a.domain.localeCompare(b.domain));
 const skillHasCoverageGap=(s:Skill)=>(s.inventory_status==='no_release'&&s.status!=='mastered')||s.prerequisite_graph_defined===false||(s.prerequisite_mapping_blocked_activities??0)>0;
 const hasCoverageGap=(d:Domain)=>d.content_gap>0||(d.prerequisite_mapping_blocked_activities??0)>0||(d.skills_without_graph_definition??0)>0||d.skills.some(skillHasCoverageGap);
 const domains=ordered.filter(d=>filter==='all'||(filter==='repair'?d.repair_open>0:filter==='review'?d.review_due>0:hasCoverageGap(d)));
 const visible=compact&&!all&&filter==='all'?domains.slice(0,5):domains;
 useEffect(()=>{
   if(!root.current||window.matchMedia('(prefers-reduced-motion: reduce)').matches)return;
   const context=gsap.context(()=>{gsap.fromTo('[data-tracker-meter]',{scaleX:0.08},{scaleX:1,duration:.55,stagger:.045,ease:'power2.out',transformOrigin:'left center'});},root);
   return()=>context.revert();
 },[tracker,all,filter]);
 return <div ref={root} className="mt-5 space-y-4">
 <div className="flex flex-wrap items-end justify-between gap-3">
 <div><p className="text-sm text-slate-600">Independent mastery across your selected curriculum</p><strong className="text-3xl font-semibold tabular-nums">{totals.mastered}<span className="text-base font-normal text-slate-500"> / {totals.required} skills</span></strong></div>
 {compact&&<Link to="/prepare?area=progress" className="inline-flex items-center gap-1 text-sm font-semibold text-emerald-800">Full progress <ArrowRight size={15}/></Link>}
 </div>
 <div data-tracker-meter><Meter totals={totals}/></div>
 <div className="grid grid-cols-2 gap-2 text-xs sm:grid-cols-4">{legend.map(s=><div key={s.key} className="flex items-center gap-1.5"><span aria-hidden="true" className="h-2.5 w-2.5 shrink-0 rounded-sm border border-black/10" style={{background:s.color}}/><span>{s.label} <strong>{totals[s.key]}</strong></span></div>)}</div>
 {(mappingBlocked>0||skillsWithoutGraph>0)&&<aside role="status" aria-label="Curriculum coverage needs review" className="rounded-xl border border-amber-200 bg-amber-50 p-3 text-sm text-amber-950"><p className="font-semibold">Some curriculum links need verification</p><p className="mt-1">This is a platform coverage gap, not a task for you. Your recorded learning progress is unchanged.</p>{mappingBlocked>0&&<p className="mt-1">{mappingBlocked} released activities are paused because their prerequisite mapping is unknown.</p>}{skillsWithoutGraph>0&&<p className="mt-1">{skillsWithoutGraph} skills do not yet have a verified prerequisite map.</p>}</aside>}
 <div className="flex flex-wrap gap-2" aria-label="Filter curriculum">
 {([{id:'all',label:'All skills'},{id:'repair',label:'Repair '+totals.repair_open},{id:'review',label:'Review '+totals.review_due},{id:'gap',label:'Coverage gaps '+totals.content_gap}] as const).map(f=><button type="button" key={f.id} aria-pressed={filter===f.id} onClick={()=>{setFilter(f.id);setExpanded(null)}} className={'rounded-md border px-2.5 py-1.5 text-xs font-medium '+(filter===f.id?'border-emerald-700 bg-emerald-50 text-emerald-900':'border-slate-200 bg-white text-slate-700')}>{f.label}</button>)}
 </div>
 <div className="divide-y rounded-xl border border-[#dce5dc]">{visible.map(d=>{
 const open=expanded===d.domain, next=d.skills.find(s=>s.skill_id===nextSkillId);
 const skills=d.skills.filter(s=>filter==='all'||(filter==='repair'?s.repair_open:filter==='review'?s.review_due:skillHasCoverageGap(s)));
 return <section key={d.domain}><button type="button" aria-expanded={open} onClick={()=>setExpanded(open?null:d.domain)} className="w-full p-3 text-left hover:bg-[#f7faf6] focus-visible:outline-emerald-700"><span className="flex items-center justify-between gap-2"><strong className="capitalize text-sm">{title(d.domain)}</strong><span className="flex items-center gap-2 text-xs tabular-nums text-slate-600">{d.mastered}/{d.required}<ChevronDown size={15} aria-hidden="true" className={'transition-transform motion-reduce:transition-none '+(open?'rotate-180':'')}/></span></span><span className="mt-2 block" data-tracker-meter><Meter totals={d}/></span>{next&&<span className="mt-2 block text-xs font-medium text-emerald-800 capitalize">Next in plan: {skillName(next.skill_id)}</span>}</button>
 {open&&<div className="divide-y border-t bg-[#fbfcfa] px-3">{skills.map(s=><details key={s.skill_id} className="py-2.5"><summary className="cursor-pointer list-item text-sm"><span className="capitalize font-medium">{skillName(s.skill_id)}</span><span className="ml-2 text-xs text-slate-600">{legend.find(l=>l.key===s.status)?.label}{s.skill_id===nextSkillId?' · Next in plan':''}{s.curriculum?' · '+curriculumStageLabels[s.curriculum.stage]:''}</span></summary><div className="space-y-1.5 pb-1 pt-2 text-xs text-slate-700"><p>{s.independent_count} distinct independent questions · {s.mastery_level===null?'Mastery not yet measured':'Level '+s.mastery_level+'/5'}</p><p>{availability[s.inventory_status]} · {s.remaining_activities}/{s.released_activities} remaining</p>{(s.prerequisite_graph_defined===false||(s.prerequisite_mapping_blocked_activities??0)>0)&&<p className="font-medium text-amber-900">Prerequisite coverage needs platform verification. This is not a study task.{(s.prerequisite_mapping_blocked_activities??0)>0?' '+s.prerequisite_mapping_blocked_activities+' released activities are paused.':''}</p>}{s.formative_completed&&<p>Recorded formative learning or practice</p>}{s.review_due&&<p className="font-medium text-amber-900">Review due</p>}{s.repair_open&&<p className="font-medium text-amber-900">Repair open · independent retest required</p>}{s.prerequisites.length>0&&<div><p className="font-medium">Prerequisites</p><ul className="mt-1 space-y-1">{s.prerequisites.map(id=><li key={id} className="capitalize">{s.unmet_prerequisites.includes(id)?'Not yet demonstrated: ':'Demonstrated: '}{title(id)}</li>)}</ul></div>}</div></details>)}</div>}</section>})}{visible.length===0&&<p className="p-3 text-sm text-slate-600">No matching skills in this curriculum.</p>}</div>
 {compact&&filter==='all'&&domains.length>5&&<button type="button" onClick={()=>setAll(v=>!v)} className="text-sm font-medium text-emerald-800 underline">{all?'Show fewer subjects':'Show all '+domains.length+' subjects'}</button>}
 <p className="text-xs text-slate-500">Learning activity does not equal mastery. The planner uses at least six distinct independent questions to recognize a mastery level. Review and repair may remain due after mastery.{asOf?' · As of '+asOf:''}</p>
 </div>
}
