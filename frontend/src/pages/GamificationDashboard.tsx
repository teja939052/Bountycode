import ConsistencyGallery from '../components/learning/experience/ConsistencyPanel';
import {useEffect,useState} from 'react';
import {Link} from 'react-router-dom';
import {ArrowRight} from 'lucide-react';
import {requestWithRetry as request} from '../services/api/request';
import RewardHud from '../components/learning/experience/RewardHud';
import BadgeCollection,{type Collectible} from '../components/learning/experience/BadgeCollection';
export default function GamificationDashboard(){
 const [badges,setBadges]=useState<Collectible[]|null>(null),[error,setError]=useState(false),[retry,setRetry]=useState(0);
 useEffect(()=>{let active=true;const c=new AbortController();setError(false);setBadges(null);request<{badges:Collectible[]}>('/api/v1/gamification/badges',{cache:'no-store',signal:c.signal},0).then(data=>{if(!Array.isArray(data.badges))throw Error('Invalid badges');if(active)setBadges(data.badges)}).catch(()=>{if(active)setError(true)});return()=>{active=false;c.abort()}},[retry]);
 return <div className="mx-auto max-w-5xl space-y-6 text-[#17231c]"><header><p className="text-xs font-semibold uppercase tracking-widest text-emerald-800">THE TROPHY ROOM</p><h1 className="mt-2 text-4xl font-semibold tracking-tight">Every voyage leaves a mark.</h1><p className="mt-2 max-w-xl text-sm text-slate-600">Your insignia celebrate recorded effort and accomplishments. Mastery is measured separately through independent evidence.</p></header><RewardHud/><ConsistencyGallery/>{error?<p role="alert">Recorded rewards unavailable. <button className="underline" onClick={()=>setRetry(i=>i+1)}>Retry</button></p>:badges?<BadgeCollection badges={badges} title="Recorded reward insignia"/>:<p role="status">Loading rewards…</p>}<Link to="/prepare?area=journey" className="inline-flex items-center gap-2 rounded-lg bg-emerald-800 px-4 py-3 text-sm font-medium text-white">Return to voyage <ArrowRight size={16}/></Link></div>
}
