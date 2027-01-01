import {useRef,useState} from 'react';
import {requestWithRetry as request} from '../../services/api/request';
import GuideCreature from './GuideCreature';
import GuidedTraceLab,{type TraceLab} from './GuidedTraceLab';
type Question={id:string;version:string;encounter_id:string;prompt:string;options:{id:string;text:string}[]};
type View={mission_id:string;skill_id:string;stage:string;verified:boolean;history_count:number;feedback?:string|null;message?:string;instruction?:string;lab?:TraceLab;question?:Question};
const titles:Record<string,string>={diagnostic:'Find the gap',intervention:'Rebuild the idea',retest:'Try it independently',complete:'Repair evidence verified',uncertain:'We need more information',unavailable:'More reviewed material needed'};
export default function CognitiveRepair({missionId}:{missionId:string}){
 const [view,setView]=useState<View|null>(null),[choice,setChoice]=useState(''),[busy,setBusy]=useState(false),[error,setError]=useState('');
 const lock=useRef(false),pending=useRef<{operation_id:string;encounter_id:string;option_id:string;version:string}|null>(null);
 const base='/api/v1/repair/missions/'+encodeURIComponent(missionId)+'/cognitive/';
 async function run(answer=false){
  if(lock.current)return;lock.current=true;setBusy(true);setError('');
  try{
   if(answer&&!pending.current){if(!view?.question||!choice)throw Error('Choose an answer');pending.current={operation_id:crypto.randomUUID(),encounter_id:view.question.encounter_id,option_id:choice,version:view.question.version}}
   const v=await request<View>(base+(answer?'answer':'advance'),{method:'POST',...(answer?{body:JSON.stringify(pending.current)}:{})},0);
   if(v.mission_id!==missionId)throw Error('Unexpected repair response');
   pending.current=null;setView(v);setChoice('');
  }catch(e){setError(e instanceof Error?e.message:'Repair request unavailable.')}
  finally{lock.current=false;setBusy(false)}
 }
 const stage=view?.stage??'diagnostic';
 const terminal=view&&['complete','uncertain','unavailable'].includes(stage);
 return <section className="mt-4 space-y-4 rounded-2xl border border-emerald-200 bg-white p-4">
  <div className="flex items-center gap-3"><div className="w-14 shrink-0"><GuideCreature state={view?.verified?'success':'thinking'}/></div><div><p className="text-xs font-semibold tracking-wide text-emerald-800">KESTREL · GUIDED REPAIR</p><h3 className="text-lg font-semibold">{titles[stage]??'Review'}</h3></div></div>
  <ol aria-label="Guided repair stages" className="grid grid-cols-3 gap-1 text-center text-xs">{['diagnostic','intervention','retest'].map((s,i)=><li key={s} aria-current={stage===s?'step':undefined} className={'rounded-lg p-2 '+(stage===s?'bg-emerald-800 text-white':'bg-slate-100 text-slate-700')}>{i+1}. {['Discover','Rebuild','Retest'][i]}</li>)}</ol>
  {stage==='diagnostic'&&view&&<p className="text-sm text-slate-600">We compare different examples to find the actual gap, without guessing from a single wrong answer.</p>}{view?.feedback&&<p role="status" className="rounded-lg bg-emerald-50 p-3 text-sm">{view.feedback}</p>}
  {view?.verified?<p className="font-semibold text-emerald-800">Your repair was closed using independently graded, distinct-family retest evidence. This does not certify overall mastery.</p>:stage==='uncertain'?<p className="text-sm">The diagnostic responses did not establish a specific gap. Your mission remains open. Review the available lessons or try a general follow-up.</p>:stage==='unavailable'?<p className="text-sm">{view?.message}</p>:view?.question?<>{view.instruction&&<div className="rounded-xl border border-emerald-100 bg-emerald-50/60 p-4"><p className="mb-2 text-xs font-semibold uppercase tracking-widest text-emerald-800">Kestrel explains</p><p className="whitespace-pre-line text-sm leading-relaxed">{view.instruction}</p></div>}{stage==='intervention'&&view.lab&&<GuidedTraceLab key={view.question.encounter_id} lab={view.lab}/>}<h4 className="font-semibold">{view.question.prompt}</h4><fieldset disabled={busy||!!pending.current} className="space-y-2"><legend className="sr-only">Select one answer</legend>{view.question.options.map(o=><label key={o.id} className={'flex cursor-pointer gap-2 rounded-lg border p-3 text-sm '+(choice===o.id?'border-emerald-800 bg-emerald-50':'')}><input type="radio" name={'repair-'+missionId} checked={choice===o.id} value={o.id} onChange={()=>setChoice(o.id)}/>{o.text}</label>)}</fieldset><button disabled={busy||(!choice&&!pending.current)} onClick={()=>void run(true)} className="rounded-lg bg-emerald-800 px-4 py-3 text-sm font-semibold text-white disabled:opacity-50">{pending.current?'Retry submission':stage==='diagnostic'?'Record prediction':'Check answer'}</button></>:!terminal&&<button disabled={busy||!!pending.current} onClick={()=>void run()} className="rounded-lg bg-emerald-800 px-4 py-3 text-sm font-semibold text-white disabled:opacity-50">{busy?'Opening…':view?'Continue':'Start guided repair'}</button>}
  {error&&<p role="alert" className="text-sm text-red-800">{error}</p>}
  <p className="text-xs text-slate-600">Diagnosis and guided practice do not award mastery. Only independent, server-graded retests contribute evidence.</p>
 </section>
}
