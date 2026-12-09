import {useEffect,useState} from 'react';
import {Link} from 'react-router-dom';
import {Flame,Trophy,Zap} from 'lucide-react';
import {requestWithRetry as request} from '../../../services/api/request';
type Profile={xp?:number;level?:number;streak?:number;badges?:string[];coins?:number;stars?:number};
export default function RewardHud(){
 const [profile,setProfile]=useState<Profile|null>(null),[failed,setFailed]=useState(false),[retry,setRetry]=useState(0);
 useEffect(()=>{let active=true;let generation=0;const load=()=>{const id=++generation;setFailed(false);request<Profile>('/api/v1/gamification/profile',{cache:'no-store'},0).then(raw=>{if(active&&id===generation){if(!raw||typeof raw!=='object')throw Error('Invalid profile');setProfile(raw as Profile)}}).catch(()=>{if(active&&id===generation){setFailed(true);setProfile(null)}})};load();window.addEventListener('focus',load);window.addEventListener('xp-gained',load);return()=>{active=false;window.removeEventListener('focus',load);window.removeEventListener('xp-gained',load)}},[retry]);
 const n=(value:unknown)=>typeof value==='number'&&Number.isFinite(value)?value.toLocaleString():'—';
 return <section aria-label="Recorded rewards" className="flex flex-wrap items-center gap-4 rounded-xl border border-[#dce7df] bg-white px-4 py-3 text-sm"><span className="flex items-center gap-2"><Zap size={18} className="text-emerald-800"/><strong>{n(profile?.xp)} XP</strong><span className="text-slate-500">Level {n(profile?.level)}</span></span><span className="flex items-center gap-2"><Flame size={18} className="text-emerald-800"/>{n(profile?.streak)} day streak</span><span>{n(profile?.coins)} coins · {n(profile?.stars)} stars</span><Link className="flex items-center gap-2 font-medium text-emerald-800 underline-offset-4 hover:underline" to="/gamification"><Trophy size={18}/>{Array.isArray(profile?.badges)?profile.badges.length:'—'} badges · View rewards</Link>{failed&&<button className="underline" onClick={()=>setRetry(i=>i+1)}>Rewards unavailable · retry</button>}{!profile&&!failed&&<span role="status" className="text-slate-500">Loading rewards…</span>}</section>
}
