import React, {useRef, useState} from 'react';

export type Mission = {mission_id?:string|null;skill_id?:string;to?:string|null;id:string; title:string; domain:string; kind:string; content_id:string; version:string; estimated_minutes:number; status:'planned'|'in_progress'|'completed'|'cancelled'; reason:string[]};
export type DailyPlan = {status?:'rest_day'|'ready'|'no_released_content'|'no_eligible_activity'|'completed_available'|'awaiting_progress';forecast_only?:boolean;accounting_mode?:'completed_formative_estimates'|'reserved_estimates';catalog_count?:number;excluded_counts?:Record<string,number>;revision:number; date:string; budget_minutes:number; accounted_minutes:number; scheduled_minutes:number; unallocated_minutes:number; over_budget_minutes:number; next_action_id:string|null; missions:Mission[]; targets:{company:string; role:string; deadline:string|null}[]};
export function planEmptyMessage(plan:DailyPlan):string {
  if(plan.budget_minutes===0)return "Rest day — no study time assigned. You can adjust today's budget.";
  if(plan.status==="completed_available")return "You have finished the available activities for today. Your completed formative work is saved.";
  if(plan.status==="awaiting_progress")return "Future activities depend on your actual progress. The engine will replan after you finish today’s work.";
  if(plan.status==="no_released_content")return "No reviewed learning activities have been published yet. Your study preferences are saved.";
  if(plan.excluded_counts?.prerequisites_not_met)return "Available activities require prerequisite knowledge. Foundational content or independent checks are still needed.";
  if(plan.excluded_counts?.language_mismatch)return "No eligible activity matches your selected programming language.";
  if(plan.excluded_counts?.exceeds_remaining_budget)return "No eligible activity fits the available minutes. Try a larger study budget.";
  return "No eligible next activity. Your plan has not been lost.";
}
export function missionDestination(mission:Mission):string|null {
  if(!mission.content_id||!mission.version)return null;
  if(mission.kind==="lesson")return "/lessons/"+encodeURIComponent(mission.content_id);
  if(mission.kind==="practice")return "/prepare/practice/"+encodeURIComponent(mission.content_id);
  if(mission.kind==="assessment"&&mission.skill_id)return "/prepare/assessment/"+encodeURIComponent(mission.skill_id);
  if(mission.kind==="repair"&&mission.skill_id)return "/repair/"+encodeURIComponent(mission.skill_id);
  return null;
}
export function PreparationWorkspace({plan,onBudget,onLaunch,onCancel}:{plan:DailyPlan;onBudget:(minutes:number,revision:number)=>Promise<void>;onLaunch:(mission:Mission,revision:number)=>Promise<void>;onCancel?:(mission:Mission)=>Promise<void>}) {
  const [budget,setBudget]=useState(String(plan.budget_minutes));
  const [error,setError]=useState(''); const [busy,setBusy]=useState(false); const lock=useRef(false);
  async function run(fn:()=>Promise<void>){if(lock.current)return;lock.current=true;setBusy(true);setError('');try{await fn()}catch(e){setError(e instanceof Error?e.message:'Unable to update your plan. Refresh and retry.')}finally{lock.current=false;setBusy(false)}}
  const next=plan.missions.find(m=>m.id===plan.next_action_id && (m.status==='planned'||m.status==='in_progress'));
  const valid=/^\d+$/.test(budget)&&Number(budget)<=720;
  const spent=Math.max(0,plan.accounted_minutes); const assigned=Math.max(0,plan.scheduled_minutes);
  return <main className="mx-auto max-w-5xl space-y-6 p-4 sm:p-6" aria-busy={busy}>
    <header className="flex flex-wrap items-end justify-between gap-4"><div><p className="text-sm opacity-70">{plan.date}</p><h1 className="text-3xl font-semibold tracking-tight">Your preparation today</h1><p className="mt-2 text-sm opacity-80">{plan.targets.length?plan.targets.map(t=>`${t.company} · ${t.role}${t.deadline?' · '+t.deadline:''}`).join(' / '):'No target company selected'}</p></div><form className="flex items-end gap-2" onSubmit={e=>{e.preventDefault();if(valid)void run(()=>onBudget(Number(budget),plan.revision))}}><label className="text-sm">Study minutes<input className="block w-28 rounded-lg border bg-transparent p-2" inputMode="numeric" value={budget} onChange={e=>setBudget(e.target.value)}/></label><button disabled={!valid||busy} className="rounded border border-[#155b43] bg-[#155b43] px-4 py-2 text-white disabled:opacity-40">Replan</button></form></header>
    {error&&<p role="alert" className="rounded-lg border border-red-500 p-3">{error}</p>}
    <section className="rounded-2xl border p-5"><div className="grid grid-cols-2 gap-4 sm:grid-cols-4">{[['Available',plan.budget_minutes],[plan.accounting_mode==='completed_formative_estimates'?'Completed estimates':'Reserved + completed estimates',spent],['Planned',assigned],['Unallocated',plan.unallocated_minutes]].map(([label,value])=><div key={label}><p className="text-sm opacity-70">{label}</p><p className="text-2xl font-semibold tabular-nums">{value}m</p></div>)}</div><div className="mt-4 flex h-2 overflow-hidden rounded-full bg-slate-500/20" aria-label="Study budget allocation"><div className="bg-teal-500" style={{width:`${Math.min(100,spent/Math.max(1,plan.budget_minutes)*100)}%`}}/><div className="bg-sky-500" style={{width:`${Math.min(100,assigned/Math.max(1,plan.budget_minutes)*100)}%`}}/></div>{plan.over_budget_minutes>0&&<p className="mt-3 text-sm">{plan.over_budget_minutes} minutes over budget; completed and active work retained.</p>}</section>
    {next?<section className="rounded-lg border border-[#b9d3c4] bg-white p-5 text-[#172a24]"><p className="text-xs uppercase tracking-widest text-[#2846c7]">Next recommended mission</p><h2 className="mt-2 text-xl font-semibold">{next.title}</h2><p className="mt-2 text-sm text-[#53618b]">{next.reason.join(' · ')}</p><button disabled={busy} className="mt-4 rounded border border-[#155b43] bg-[#155b43] px-4 py-3 font-semibold text-white disabled:opacity-40" onClick={()=>void run(()=>onLaunch(next,plan.revision))}>{next.status==='in_progress'?'Resume':'Start'} · {next.estimated_minutes} min</button>{next.mission_id&&onCancel&&<button disabled={busy} className="ml-3 rounded-lg border border-slate-300 px-3 py-3 text-sm text-slate-700" onClick={()=>void run(()=>onCancel(next))}>Cancel reservation</button>}</section>:<p className="rounded-xl border p-4">{planEmptyMessage(plan)}</p>}
    <section><h2 className="mb-3 text-lg font-semibold">Daily missions</h2><ol className="divide-y rounded-xl border">{plan.missions.map(m=><li key={m.id} className="flex flex-wrap items-center justify-between gap-3 p-4"><div><p className="text-xs uppercase tracking-wide opacity-70">{m.domain} · {m.kind}</p><h3 className="font-medium">{m.title}</h3><p className="text-sm opacity-70">{m.reason.join(' · ')}</p></div><div className="text-right"><p className="font-medium tabular-nums">{m.estimated_minutes} min</p><p className="text-sm opacity-70">{m.status.replace('_',' ')}</p></div></li>)}</ol></section>
  </main>
}
