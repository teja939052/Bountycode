import CognitiveRepair from '../components/learning/CognitiveRepair';
import {useEffect,useState} from "react";
import {Link,useParams,useNavigate,useSearchParams} from "react-router-dom";
import {requestWithRetry as request} from "../services/api/request";
type Mission={mission_id:string;skill_id:string;title:string;description:string|null;status:string;estimated_minutes:number;targeted_phase?:"guided"|"transfer"|null;cognitive_active?:boolean;targeted_resolutions?:{misconception_id:string;verified:boolean}[]};
type Response={missions:Mission[];verified_retest_enabled:boolean};
type Catalog={lessons:{slug:string;title:string;skill_id?:string}[]};
export default function RepairMission(){
 const {skillId=""}=useParams();
 const navigate=useNavigate();
 const [params]=useSearchParams(); const selectedMission=params.get("mission");
 const [starting,setStarting]=useState<string|null>(null),[startError,setStartError]=useState("");
 const [missions,setMissions]=useState<Mission[]|null>(null),[lessons,setLessons]=useState<Catalog["lessons"]>([]),[error,setError]=useState(false),[retry,setRetry]=useState(0);
 useEffect(()=>{let active=true;setMissions(null);setError(false);setLessons([]);
   Promise.all([request<Response>("/api/v1/repair/missions",{cache:"no-store"}),request<Catalog>("/api/v1/lessons")])
     .then(([r,c])=>{if(active){setMissions(r.missions.filter(m=>m.skill_id===skillId&&(!selectedMission||m.mission_id===selectedMission)));setLessons(c.lessons.filter(l=>l.skill_id===skillId))}})
     .catch(()=>{if(active)setError(true)});
   return()=>{active=false};
 },[skillId,selectedMission,retry]);
 async function startFollowup(m:Mission){
   if(starting)return;
   setStarting(m.mission_id);setStartError("");
   try{
     const response=await request<{session_id:string;repair_mission_id:string}>("/api/v1/repair/missions/"+encodeURIComponent(m.mission_id)+"/follow-up",{method:"POST"},0);
     if(!response.session_id||response.repair_mission_id!==m.mission_id)throw Error("Invalid follow-up session");
     navigate("/prepare/assessment/"+encodeURIComponent(m.skill_id)+"?session="+encodeURIComponent(response.session_id));
   }catch(e){setStartError(e instanceof Error?e.message:"Could not start independent follow-up.")}
   finally{setStarting(null)}
 }
 return <main className="mx-auto max-w-3xl space-y-4 p-4 text-[#17231c]">
 <Link to="/prepare?area=today" className="text-sm underline">Back to preparation</Link>
 <header className="rounded-lg border border-[#d7e5dc] bg-[#ffffff] p-4"><p className="font-mono text-xs uppercase text-[#146b43]">Repair / Review</p><h1 className="mt-2 text-2xl font-bold">Rebuild your understanding</h1><p className="mt-2 text-sm">{skillId}</p></header>
 {error?<p role="alert">Could not load your repair records. <button className="underline" onClick={()=>setRetry(x=>x+1)}>Retry</button></p>:missions===null?<p role="status">Loading your recorded obligations…</p>:<>
 {!missions.length?<p>No open repair mission was found for this skill.</p>:missions.map(m=><section key={m.mission_id} className="rounded-lg border border-[#d7e5dc] bg-[#ffffff] p-4"><h2 className="font-semibold">{m.title}</h2><p className="mt-1 text-sm">{m.description}</p><p className="mt-2 text-xs">Recorded status: {m.status} · {m.estimated_minutes} min estimated</p>{!m.targeted_phase&&<CognitiveRepair key={m.mission_id} missionId={m.mission_id}/>} {!m.cognitive_active&&<button type="button" disabled={starting!==null} onClick={()=>startFollowup(m)} className="mt-3 rounded border border-[#17231c] bg-[#e5f3e8] px-4 py-2 text-sm font-semibold disabled:opacity-50">{starting===m.mission_id?"Opening check…":m.targeted_phase==="guided"?"Start guided repair":m.targeted_phase==="transfer"?"Start independent transfer":"Start independent follow-up"}</button>}<p className="mt-2 text-xs">{m.targeted_phase==="guided"?"Guided practice does not award mastery.":m.targeted_phase==="transfer"?"Use a fresh independent check to verify the specific misconception.":"General follow-up is not verified repair closure."}</p>{m.targeted_resolutions?.map(item=><p key={item.misconception_id} className="mt-2 text-sm">{item.verified?"Specific misconception verified on transfer; broader review may remain.":"Specific misconception still requires independent evidence."}</p>)}</section>)}
 {startError&&<p role="alert" className="text-sm">{startError}</p>}
 <section className="rounded-lg border border-[#d7e5dc] bg-[#ffffff] p-4"><h2 className="font-semibold">Review available concepts</h2>{lessons.length?lessons.map(l=><Link key={l.slug} className="mt-2 block text-sm underline" to={"/lessons/"+encodeURIComponent(l.slug)}>{l.title}</Link>):<p className="mt-2 text-sm">No lesson is currently available for this skill.</p>}
 <p className="mt-4 text-sm">Guided repair requires reviewed diagnostic and retest material. A general follow-up or lesson review alone never closes a repair mission.</p><Link to="/prepare?area=practice" className="mt-3 inline-block rounded border border-[#17231c] bg-[#e5f3e8] px-4 py-2 text-sm font-semibold">Browse guided practice</Link></section>
 </>}
 </main>;
}
