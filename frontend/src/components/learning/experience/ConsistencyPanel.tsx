import BadgeCollection from './BadgeCollection';
import BadgeEmblem from './BadgeEmblem';
import './expeditionMotion.css';
import {useEffect,useState} from 'react';
import {Link} from 'react-router-dom';
import {Flame,CalendarCheck} from 'lucide-react';
import {requestWithRetry as request} from '../../../services/api/request';
export type Consistency={streak:number;longest_streak:number;today_active:boolean;active_days:number;week_active_days:number;attempts:number;formative_sessions:number;as_of:string;calendar:{date:string;attempts:number;formative:number;active:boolean}[];consistency_badges:{id:string;name:string;description:string;progress:number;target:number;earned:boolean}[]};
export function ConsistencyPanel({data,weekly,showBadges=false}:{data:Consistency;weekly?:number[];showBadges?:boolean}){
 const [selected,setSelected]=useState(data.as_of);
 const day=data.calendar.find(d=>d.date===selected);
 const currentWeek=data.calendar.slice(-((new Date(data.as_of+'T12:00:00Z').getUTCDay()+6)%7+1));
 const nextBadge=data.consistency_badges.find(b=>!b.earned);
 return <section className="rounded-2xl border border-[#d7e5dc] bg-white p-5 text-[#17231c]"><div className="flex flex-wrap items-center justify-between gap-3"><div className="flex items-center gap-3"><div className="grid h-14 w-14 place-items-center rounded-2xl bg-emerald-50"><Flame size={29} className="text-emerald-800"/></div><div><p className="text-xs font-semibold text-emerald-800">KEEP YOUR MOMENTUM</p><h2 className="text-2xl font-semibold">{data.streak} day streak</h2></div></div><Link to="/gamification" className="text-sm font-semibold text-emerald-800 underline">Achievements</Link></div>
 <p className="mt-3 text-sm text-slate-600">{data.today_active?'Today is recorded. Keep learning at your own pace.':data.streak?'Your streak is still active. Complete a real learning activity today to extend it.':'Start a fresh run with one meaningful learning activity.'} Planned rest days are welcome; the calendar streak counts consecutive active days.{weekly?' Your current weekly plan has '+weekly.filter(m=>m>0).length+' study days.':''}</p>
 <div className="mt-4 grid grid-cols-3 gap-2">{[{label:'Personal best',value:data.longest_streak},{label:'Active days',value:data.active_days},{label:'This week',value:data.week_active_days}].map(v=><div className="rounded-lg bg-[#f3f8f4] p-3" key={v.label}><strong className="block text-lg tabular-nums">{v.value}</strong><span className="text-xs text-slate-600">{v.label}</span></div>)}</div>
 <div className="mt-4 grid grid-cols-7 gap-1">{['M','T','W','T','F','S','S'].map((d,i)=>{const item=currentWeek[i];return <div key={i} className="flex flex-col items-center gap-1 text-xs"><span className="text-slate-600">{d}</span><div className={'grid h-9 w-9 place-items-center rounded-full '+(item?.active?'bg-emerald-800 text-white':'border border-slate-200 text-slate-400')}>{item?.active?<CalendarCheck size={18}/>:<span>{weekly?.[i]===0?'–':'·'}</span>}</div></div>})}</div>
 <details className="mt-4"><summary className="cursor-pointer text-sm font-semibold text-emerald-800">Explore your last 84 days</summary><div className="mt-3 grid grid-cols-7 gap-1 sm:grid-cols-14">{data.calendar.map(d=><button key={d.date} type="button" aria-label={d.date+(d.active?', learning recorded':', no learning recorded')} aria-pressed={d.date===selected} onClick={()=>setSelected(d.date)} className={'h-6 rounded '+(d.active?'bg-emerald-700':'bg-slate-100')+(d.date===selected?' ring-2 ring-emerald-900 ring-offset-1':'')}/>)}</div><p className="mt-2 text-xs text-slate-600">{day?.date}: {day?.attempts??0} recorded attempts · {day?.formative??0} formative sessions</p></details>
 {nextBadge&&<div className="mt-4 rounded-xl border border-[#dce7df] p-3"><div className="flex items-center gap-3"><div className="w-14 shrink-0"><BadgeEmblem id={nextBadge.id} earned={false}/></div><div><p className="text-xs text-slate-600">NEXT INSIGNIA</p><p className="font-semibold">{nextBadge.name}</p></div></div><div className="mt-2 h-2 overflow-hidden rounded-full bg-slate-100"><div className="h-full bg-emerald-700" style={{width:100*nextBadge.progress/nextBadge.target+'%'}}/></div><p className="mt-1 text-xs text-slate-600">{nextBadge.progress}/{nextBadge.target} · {nextBadge.description}</p></div>}
 {showBadges&&<div className="mt-5"><BadgeCollection badges={data.consistency_badges} title="Consistency insignia"/></div>}
 </section>
}
export default function ConsistencyGallery(){
 const [data,setData]=useState<Consistency|null>(null),[error,setError]=useState(false),[retry,setRetry]=useState(0);
 useEffect(()=>{let live=true;setError(false);request<Consistency>('/api/v1/study/activity-summary',{cache:'no-store'},0).then(v=>{if(!Array.isArray(v.consistency_badges))throw Error('Invalid consistency');if(live)setData(v)}).catch(()=>{if(live)setError(true)});return()=>{live=false}},[retry]);
 return error?<p role="alert">Consistency history unavailable. <button onClick={()=>setRetry(n=>n+1)} className="underline">Retry</button></p>:data?<ConsistencyPanel data={data} showBadges/>:<p role="status">Loading study history…</p>
}
