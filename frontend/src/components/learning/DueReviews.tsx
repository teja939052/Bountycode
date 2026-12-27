import {useEffect,useRef,useState} from "react";
import {useNavigate} from "react-router-dom";
import {requestWithRetry as request} from "../../services/api/request";

type Review={card_id:string;skill_id:string;due_at:string;available:number};
export default function DueReviews(){
 const navigate=useNavigate();
 const [reviews,setReviews]=useState<Review[]|null>(null);
 const [error,setError]=useState("");
 const [retry,setRetry]=useState(0);
 const [busy,setBusy]=useState<string|null>(null);
 const lock=useRef(false);
 useEffect(()=>{let active=true;setReviews(null);setError("");
   request<{reviews:Review[]}>("/api/v1/study/reviews",{cache:"no-store"})
    .then(r=>{if(active)setReviews(r.reviews)})
    .catch(()=>{if(active)setError("Unable to load due reviews.")});
   return()=>{active=false};
 },[retry]);
 async function start(r:Review){
  if(lock.current)return;
  lock.current=true;setBusy(r.card_id);setError("");
  try{
   const v=await request<{session_id:string;review_card_id:string}>("/api/v1/study/reviews/"+encodeURIComponent(r.card_id)+"/start",{method:"POST"},0);
   if(!v.session_id||v.review_card_id!==r.card_id)throw Error("Review session could not be confirmed.");
   navigate("/prepare/assessment/"+encodeURIComponent(r.skill_id)+"?session="+encodeURIComponent(v.session_id));
  }catch(e){setError(e instanceof Error?e.message:"Unable to start review.")}
  finally{lock.current=false;setBusy(null)}
 }
 return <section className="my-5 rounded-2xl border border-slate-200 bg-white p-5 text-slate-900">
  <h2 className="text-lg font-semibold">Keep what you've learned</h2>
  <p className="mt-1 text-sm text-slate-600">Due reviews use independent questions, not self-rated confidence. A review updates the existing spaced-repetition schedule.</p>
  {error&&<p role="alert" className="mt-3 text-sm text-red-700">{error} <button className="underline" onClick={()=>setRetry(n=>n+1)}>Reload</button></p>}
  {reviews===null&&!error?<p role="status" className="mt-3 text-sm">Checking your review schedule…</p>:reviews?.length?reviews.map(r=><article key={r.card_id} className="mt-3 flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-3"><div><h3 className="font-medium">{r.skill_id.replaceAll("."," · ").replaceAll("_"," ")}</h3><p className="text-sm text-slate-600">{r.available?r.available+" unused or resumable released checks":"No released check available"}</p></div><button disabled={busy!==null||r.available===0} onClick={()=>void start(r)} className="rounded-lg bg-blue-700 px-4 py-2 text-sm font-semibold text-white disabled:opacity-40">{busy===r.card_id?"Opening…":"Review now"}</button></article>):reviews&&<p className="mt-3 text-sm text-slate-600">No mapped skill reviews due now.</p>}
 </section>
}
