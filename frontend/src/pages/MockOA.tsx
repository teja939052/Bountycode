import {useEffect,useRef,useState} from "react";
import {Link,useSearchParams} from "react-router-dom";
import {timedPracticeApi,type TimedCompany,type TimedSession} from "../services/api/timedPractice";
const label=(s:string)=>s.replaceAll("_"," ");
const sessionKey="bountycode:timed-practice:last";
const readSaved=()=>{try{return sessionStorage.getItem(sessionKey)}catch{return null}};
const remember=(id:string|null)=>{try{if(id)sessionStorage.setItem(sessionKey,id);else sessionStorage.removeItem(sessionKey)}catch{}};
export default function MockOA(){
 const [params]=useSearchParams(),[companies,setCompanies]=useState<TimedCompany[]>([]);
 const [company,setCompany]=useState(params.get("company")||"unified"),[role,setRole]=useState(params.get("role")||"");
 const [language,setLanguage]=useState("python"),[count,setCount]=useState(5),[session,setSession]=useState<TimedSession|null>(null);
 const [loading,setLoading]=useState(true),[busy,setBusy]=useState(false),[error,setError]=useState(""),[choice,setChoice]=useState<number|null>(null);
 const [remaining,setRemaining]=useState(0),[confirm,setConfirm]=useState(false),[retry,setRetry]=useState(0);
 const deadline=useRef(0),lock=useRef(false),epoch=useRef(0);
 const apply=(s:TimedSession)=>{deadline.current=performance.now()+1000*s.time_remaining_seconds;setRemaining(s.time_remaining_seconds);setSession(s);remember(s.session_id);setChoice(null);setConfirm(false)};
 useEffect(()=>{const e=++epoch.current;setLoading(true);setError("");Promise.all([timedPracticeApi.companies(),timedPracticeApi.active()]).then(([list,active])=>{
  if(e!==epoch.current)return;setCompanies(list.companies);
  const chosen=list.companies.find(c=>c.id===company)??list.companies[0];
  if(chosen){setCompany(chosen.id);setRole(chosen.roles.includes(role)?role:chosen.roles[0]||"")}
  if("status" in active)apply(active);
  else {const saved=readSaved();if(saved) return timedPracticeApi.status(saved).then(s=>{if(e===epoch.current)apply(s)}).catch(()=>{if(e===epoch.current)remember(null)})}
 }).catch(e2=>{if(e===epoch.current)setError(e2 instanceof Error?e2.message:"Unable to open timed practice")}).finally(()=>{if(e===epoch.current)setLoading(false)});
 return()=>{epoch.current++};},[retry]);
 async function run(fn:()=>Promise<TimedSession>){
  if(lock.current)return;lock.current=true;setBusy(true);setError("");const e=epoch.current;
  try{const data=await fn();if(e===epoch.current)apply(data)}catch(err){if(e===epoch.current)setError(err instanceof Error?err.message:"Request failed. Reload session status before retrying.")}finally{lock.current=false;if(e===epoch.current)setBusy(false)}
 }
 useEffect(()=>{
  if(!session||session.status!=="in_progress")return;
  let expired=false;
  const tick=()=>{const n=Math.max(0,Math.ceil((deadline.current-performance.now())/1000));setRemaining(n);if(!n&&!expired&&!lock.current){expired=true;void run(()=>timedPracticeApi.status(session.session_id))}};
  const visible=()=>{if(document.visibilityState==="visible"&&!lock.current)void run(()=>timedPracticeApi.status(session.session_id))};
  const timer=setInterval(tick,250);document.addEventListener("visibilitychange",visible);tick();
  return()=>{clearInterval(timer);document.removeEventListener("visibilitychange",visible)};
 },[session]);
 const selected=companies.find(c=>c.id===company);
 const question=session?.questions.find(q=>!session.answered_ids.includes(q.id));
 return <main className="mx-auto max-w-3xl space-y-5 px-4 py-6 text-text-primary">
  <header><p className="text-xs font-semibold uppercase tracking-wider text-text-secondary">Placement Arena</p><h1 className="mt-2 text-3xl font-semibold">Timed practice</h1><p className="mt-2 text-sm text-text-secondary">Server-scored shared multiple-choice practice. Not an official employer exam or independent mastery assessment.</p></header>
  {loading?<p role="status">Checking your active session…</p>:<>
   {error&&<div role="alert" className="rounded-lg border p-3 text-sm">{error} <button className="underline" disabled={busy} onClick={()=>session?void run(()=>timedPracticeApi.status(session.session_id)):setRetry(v=>v+1)}>Retry status</button></div>}
   {!session&&companies.length>0&&<section className="space-y-4 rounded-xl border p-4">
    <label className="block text-sm">Preparation target<select className="mt-1 block w-full rounded-lg border bg-surface-card p-3" value={company} onChange={e=>{setCompany(e.target.value);setRole(companies.find(c=>c.id===e.target.value)?.roles[0]||"")}}>{companies.map(c=><option key={c.id} value={c.id}>{c.name}</option>)}</select></label>
    {!!selected?.roles.length&&<label className="block text-sm">Preparation role<select className="mt-1 block w-full rounded-lg border bg-surface-card p-3" value={role} onChange={e=>setRole(e.target.value)}>{selected.roles.map(r=><option key={r} value={r}>{label(r)}</option>)}</select></label>}
    <label className="block text-sm">Programming language<select className="mt-1 block w-full rounded-lg border bg-surface-card p-3" value={language} onChange={e=>setLanguage(e.target.value)}>{["python","c","cpp","java"].map(l=><option key={l}>{l}</option>)}</select></label>
    <fieldset><legend className="text-sm font-medium">Practice duration</legend><div className="mt-2 flex flex-wrap gap-3">{[5,10].map(n=><label key={n} className="flex items-center gap-2 rounded border p-3"><input type="radio" name="size" checked={count===n} onChange={()=>setCount(n)}/>{n} questions · {n*2} min</label>)}</div></fieldset>
    <button type="button" disabled={busy||!selected} onClick={()=>void run(()=>timedPracticeApi.start(company,role,language,count))} className="min-h-12 w-full rounded-lg bg-emerald-800 px-4 py-3 font-semibold text-white disabled:opacity-50">{busy?"Opening…":"Start timed practice"}</button>
    <p className="text-xs text-text-secondary">The server controls the deadline. Each submitted choice is locked. Only released questions are included; if the inventory is insufficient, the session will not start.</p>
   </section>}
   {session?.status==="in_progress"&&<section className="space-y-4">
    <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border p-4"><div><strong>{companies.find(c=>c.id===session.company)?.name??label(session.company)}</strong><p className="text-sm text-text-secondary">{session.answered_ids.length} / {session.questions.length} answered</p></div><div role="timer" aria-label="Time remaining" className="font-mono text-2xl tabular-nums">{Math.floor(remaining/60)}:{String(remaining%60).padStart(2,"0")}</div></div>
    {question&&<fieldset key={question.id} disabled={busy||remaining===0} className="min-w-0 space-y-3 rounded-xl border p-4"><legend className="px-2 text-sm">Question {session.answered_ids.length+1}</legend><p className="whitespace-pre-wrap font-medium">{question.question}</p>{question.options.map((option,i)=><label key={i} className={"flex min-h-12 items-start gap-3 rounded-lg border p-3 "+(choice===i?"border-emerald-700 bg-emerald-500/10":"")}><input type="radio" name="choice" checked={choice===i} onChange={()=>setChoice(i)}/><span className="min-w-0 break-words">{option}</span></label>)}<button type="button" className="min-h-12 rounded-lg bg-emerald-800 px-4 py-2 text-white disabled:opacity-50" disabled={choice===null||busy||remaining===0} onClick={()=>{if(choice!==null)void run(()=>timedPracticeApi.answer(session.session_id,question,choice))}}>Lock answer and continue</button></fieldset>}
    {remaining===0&&<p role="status">Time ended. Checking server results. <button disabled={busy} className="underline" onClick={()=>void run(()=>timedPracticeApi.status(session.session_id))}>Refresh</button></p>}
    {confirm?<div className="rounded-lg border p-3"><p>Finish now? Unanswered questions count as zero.</p><div className="mt-2 flex flex-wrap gap-3"><button disabled={busy} className="rounded border p-3" onClick={()=>setConfirm(false)}>Keep practicing</button><button disabled={busy} className="rounded bg-emerald-800 p-3 text-white" onClick={()=>void run(()=>timedPracticeApi.complete(session.session_id))}>Confirm finish</button></div></div>:<button type="button" disabled={busy} className="rounded-lg border px-4 py-3 text-sm" onClick={()=>setConfirm(true)}>Finish practice</button>}
   </section>}
   {session?.status==="completed"&&session.result&&<section className="space-y-4 rounded-xl border p-5"><p className="text-sm font-semibold">Practice result</p><p className="text-4xl font-semibold tabular-nums">{session.result.score}%</p><p>{session.result.correct} correct · {session.result.answered} answered · {session.result.total} total</p>{session.message&&<p role="status">{session.message}</p>}<p className="text-sm text-text-secondary">This is a formative practice score, not mastery credit or employer-certified readiness.</p><button className="rounded-lg border px-4 py-3" onClick={()=>{setSession(null);remember(null);setError("");setChoice(null)}}>Choose another practice</button></section>}
  </>}
  <Link className="inline-block py-2 text-sm underline" to="/prepare?area=companies">Return to preparation</Link>
 </main>;
}
