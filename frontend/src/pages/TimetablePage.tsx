import {useEffect,useState} from "react";
import {Link} from "react-router-dom";
import {journeyApi} from "../services/api/journey";
import type {DailyPlan} from "../components/learning/PreparationWorkspace";
export default function TimetablePage(){
 const [plan,setPlan]=useState<DailyPlan|null>(null),[error,setError]=useState(""),[revision,setRevision]=useState(0);
 useEffect(()=>{let active=true;setPlan(null);setError("");journeyApi.getToday().then(p=>{if(active)setPlan(p)}).catch(()=>{if(active)setError("Unable to load your current plan.")});return()=>{active=false}},[revision]);
 return <main className="mx-auto max-w-3xl space-y-5 p-5"><Link to="/prepare?area=today" className="underline text-sm">Back to preparation</Link><h1 className="text-2xl font-semibold">Today's study sequence</h1><p className="text-sm opacity-75">Estimated durations from your current plan, not fixed appointments or recorded study time.</p>{error?<p role="alert">{error} <button className="underline" onClick={()=>setRevision(x=>x+1)}>Retry</button></p>:!plan?<p role="status">Loading plan…</p>:<><p>{plan.date} · {plan.scheduled_minutes} minutes planned</p>{plan.missions.length?<ol className="divide-y rounded-xl border">{plan.missions.map(m=><li key={m.id} className="flex justify-between gap-4 p-4"><div><h2 className="font-medium">{m.title}</h2><p className="text-xs opacity-70">{m.kind} · {m.status.replace("_"," ")}</p></div><span>{m.estimated_minutes} min</span></li>)}</ol>:<p>No eligible missions are scheduled.</p>}</>}</main>
}
