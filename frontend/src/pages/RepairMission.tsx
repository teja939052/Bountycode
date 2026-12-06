import {useEffect,useState} from "react";
import {Link,useParams} from "react-router-dom";
import {requestWithRetry as request} from "../services/api/request";
type Mission={mission_id:string;skill_id:string;title:string;description:string|null;status:string;estimated_minutes:number};
type Response={missions:Mission[];verified_retest_enabled:boolean};
type Catalog={lessons:{slug:string;title:string;skill_id?:string}[]};
export default function RepairMission(){
 const {skillId=""}=useParams();
 const [missions,setMissions]=useState<Mission[]|null>(null),[lessons,setLessons]=useState<Catalog["lessons"]>([]),[error,setError]=useState(false),[retry,setRetry]=useState(0);
 useEffect(()=>{let active=true;setMissions(null);setError(false);setLessons([]);
   Promise.all([request<Response>("/api/v1/repair/missions",{cache:"no-store"}),request<Catalog>("/api/v1/lessons")])
     .then(([r,c])=>{if(active){setMissions(r.missions.filter(m=>m.skill_id===skillId));setLessons(c.lessons.filter(l=>l.skill_id===skillId))}})
     .catch(()=>{if(active)setError(true)});
   return()=>{active=false};
 },[skillId,retry]);
 return <main className="mx-auto max-w-3xl space-y-4 p-4 text-[#20263d]">
 <Link to="/prepare?area=today" className="text-sm underline">Back to preparation</Link>
 <header className="rounded-lg border border-[#aeb8ce] bg-[#fffdf5] p-4"><p className="font-mono text-xs uppercase text-[#2846c7]">Repair / Review</p><h1 className="mt-2 text-2xl font-bold">Rebuild your understanding</h1><p className="mt-2 text-sm">{skillId}</p></header>
 {error?<p role="alert">Could not load your repair records. <button className="underline" onClick={()=>setRetry(x=>x+1)}>Retry</button></p>:missions===null?<p role="status">Loading your recorded obligations…</p>:<>
 {!missions.length?<p>No open repair mission was found for this skill.</p>:missions.map(m=><section key={m.mission_id} className="rounded-lg border border-[#aeb8ce] bg-[#fffdf5] p-4"><h2 className="font-semibold">{m.title}</h2><p className="mt-1 text-sm">{m.description}</p><p className="mt-2 text-xs">Recorded status: {m.status} · {m.estimated_minutes} min estimated</p></section>)}
 <section className="rounded-lg border border-[#aeb8ce] bg-[#fffdf5] p-4"><h2 className="font-semibold">Review available concepts</h2>{lessons.length?lessons.map(l=><Link key={l.slug} className="mt-2 block text-sm underline" to={"/lessons/"+encodeURIComponent(l.slug)}>{l.title}</Link>):<p className="mt-2 text-sm">No lesson is currently available for this skill.</p>}
 <p className="mt-4 text-sm">A verified repair-specific retest is not yet available. Reviewing a lesson does not close a repair mission or award mastery.</p><Link to="/prepare?area=practice" className="mt-3 inline-block rounded border border-[#20263d] bg-[#ffc83d] px-4 py-2 text-sm font-semibold">Browse guided practice</Link></section>
 </>}
 </main>;
}
