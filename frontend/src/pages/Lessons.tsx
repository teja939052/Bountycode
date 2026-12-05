import {useEffect,useState} from "react";
import {Link} from "react-router-dom";
import api from "../services/api";
type Summary={id:string;slug:string;title:string;description?:string;domain?:string;difficulty?:string;duration_min?:number};
export default function LessonsPage(){
 const [items,setItems]=useState<Summary[]>([]);
 const [query,setQuery]=useState("");
 const [loading,setLoading]=useState(true);
 const [error,setError]=useState("");
 const [reload,setReload]=useState(0);
 useEffect(()=>{let active=true;setLoading(true);setError("");api.lessons.list().then(data=>{if(!Array.isArray(data?.lessons))throw Error("Invalid lesson catalog");if(active)setItems(data.lessons)}).catch(()=>{if(active){setItems([]);setError("Could not load the lesson catalog.")}}).finally(()=>{if(active)setLoading(false)});return()=>{active=false}},[reload]);
 const filtered=items.filter(l=>[l.title,l.description,l.domain].some(v=>typeof v==="string"&&v.toLowerCase().includes(query.trim().toLowerCase())));
 return <main className="mx-auto max-w-5xl space-y-5 p-5"><Link to="/prepare?area=journey" className="text-sm underline">Back to your journey</Link><header><h1 className="text-2xl font-semibold">Concept library</h1><p className="mt-2 text-sm opacity-75">Browse available guided lessons. Reading a lesson does not award mastery.</p></header><label className="block text-sm">Find a concept<input value={query} onChange={e=>setQuery(e.target.value)} className="mt-1 block w-full rounded-xl border bg-transparent p-3" placeholder="Variables, arrays, percentages…"/></label>{loading?<p role="status">Loading concepts…</p>:error?<div role="alert">{error} <button onClick={()=>setReload(n=>n+1)} className="underline">Retry</button></div>:<div className="grid gap-3 sm:grid-cols-2">{filtered.map(l=><Link key={l.slug} to={"/lessons/"+encodeURIComponent(l.slug)} className="rounded-xl border p-4 hover:border-emerald-500"><p className="text-xs opacity-70">{l.domain||"Foundations"} · {l.difficulty||"Guided"}{l.duration_min? " · "+l.duration_min+" min":""}</p><h2 className="mt-2 font-semibold">{l.title}</h2><p className="mt-1 text-sm opacity-80">{l.description}</p></Link>)}{filtered.length===0&&<p>No available concepts match this search.</p>}</div>}</main>
}
