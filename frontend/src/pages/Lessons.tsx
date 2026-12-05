import {useEffect,useMemo,useState} from "react";
import {Link,useSearchParams} from "react-router-dom";
import api from "../services/api";
type Summary={id:string;slug:string;title:string;description?:string;domain?:string;difficulty?:string;duration_min?:number;language?:string;skill_id?:string};
const languages=[["","All languages"],["c","C"],["cpp","C++"],["python","Python"],["java","Java"]] as const;
function normalizedLanguage(raw?:string){const name=raw?.trim().toLowerCase();return name==="c++"?"cpp":name;}
export default function LessonsPage(){
 const [params,setParams]=useSearchParams();
 const language=languages.some(([id])=>id===params.get("language"))?params.get("language")!:"";
 const [items,setItems]=useState<Summary[]>([]),[query,setQuery]=useState(""),[domain,setDomain]=useState(""),[loading,setLoading]=useState(true),[error,setError]=useState(""),[reload,setReload]=useState(0),[page,setPage]=useState(1);
 useEffect(()=>{let active=true;setLoading(true);setError("");api.lessons.list().then(data=>{if(!Array.isArray(data?.lessons))throw Error("Invalid lesson catalog");if(active)setItems(data.lessons)}).catch(()=>{if(active){setItems([]);setError("Could not load the lesson catalog.")}}).finally(()=>{if(active)setLoading(false)});return()=>{active=false}},[reload]);
 const domains=useMemo(()=>Array.from(new Set(items.map(l=>l.domain).filter((d):d is string=>!!d))).sort(),[items]);
 const filtered=useMemo(()=>items.filter(l=>(!language||!normalizedLanguage(l.language)||normalizedLanguage(l.language)===language)&&(!domain||l.domain===domain)&&[l.title,l.description,l.domain,l.skill_id].some(v=>typeof v==="string"&&v.toLowerCase().includes(query.trim().toLowerCase()))),[items,query,domain,language]);
 const pageSize=24,pages=Math.max(1,Math.ceil(filtered.length/pageSize)),current=Math.min(page,pages);
 function chooseLanguage(value:string){const p=new URLSearchParams(params);if(value)p.set("language",value);else p.delete("language");setParams(p,{replace:true});setPage(1);}
 return <main className="min-h-screen bg-[#e5eaf8] p-4 text-[#20263d] sm:p-7"><div className="mx-auto max-w-5xl space-y-5">
 <Link to="/prepare?area=journey" className="text-sm underline">Back to your journey</Link>
 <header className="border-b border-[#aeb8ce] pb-4"><p className="font-mono text-xs uppercase text-[#2846c7]">BountyCode / Learning library</p><h1 className="mt-2 text-3xl font-bold">Build your foundations.</h1><p className="mt-2 max-w-xl text-sm leading-relaxed">Understand why a concept matters, learn through examples, manipulate its behavior and demonstrate your understanding. Mastery is recorded through separate independent evidence.</p></header>
 <div className="space-y-3 rounded-lg border border-[#aeb8ce] bg-[#fffdf5] p-4">
 <div className="flex flex-wrap gap-2" aria-label="Programming language lens">{languages.map(([id,label])=><button type="button" key={id} aria-pressed={language===id} onClick={()=>chooseLanguage(id)} className={`rounded border px-4 py-2 text-sm ${language===id?"border-[#20263d] bg-[#ffc83d] font-semibold":"border-[#aeb8ce]"}`}>{label}</button>)}</div>
 <p className="text-xs">Shared lessons and lessons without explicit language metadata remain visible.</p>
 <div className="grid gap-3 sm:grid-cols-[2fr_1fr]"><label className="text-sm">Find a concept<input value={query} onChange={e=>{setQuery(e.target.value);setPage(1)}} className="mt-1 block w-full rounded border border-[#aeb8ce] bg-white p-3" placeholder="Variables, arrays, percentages…"/></label><label className="text-sm">Subject<select className="mt-1 block w-full rounded border border-[#aeb8ce] bg-white p-3" value={domain} onChange={e=>{setDomain(e.target.value);setPage(1)}}><option value="">All subjects</option>{domains.map(d=><option key={d}>{d}</option>)}</select></label></div>
 </div>
 {loading?<p role="status">Loading concepts…</p>:error?<div role="alert">{error} <button onClick={()=>setReload(n=>n+1)} className="underline">Retry</button></div>:<><p className="font-mono text-xs" role="status">{filtered.length} available lessons · page {current} of {pages}</p><div className="grid gap-3 sm:grid-cols-2">{filtered.slice((current-1)*pageSize,current*pageSize).map(l=><Link key={l.slug} to={"/lessons/"+encodeURIComponent(l.slug)} className="rounded-lg border border-[#aeb8ce] bg-[#fffdf5] p-4 hover:border-[#2846c7]"><p className="text-xs text-[#53618b]">{l.domain||"Foundations"} · {l.difficulty||"Guided"}{l.duration_min?" · "+l.duration_min+" min":""}</p><h2 className="mt-2 font-semibold">{l.title}</h2><p className="mt-1 text-sm">{l.description}</p><span className="mt-3 block text-xs font-semibold text-[#2846c7]">Learn this concept →</span></Link>)}</div>{!filtered.length&&<p>No available lessons match these filters. Try all languages or subjects.</p>}{pages>1&&<div className="flex items-center justify-between"><button disabled={current===1} onClick={()=>setPage(current-1)} className="rounded border bg-[#fffdf5] px-4 py-2 disabled:opacity-40">Previous</button><button disabled={current===pages} onClick={()=>setPage(current+1)} className="rounded border bg-[#fffdf5] px-4 py-2 disabled:opacity-40">Next</button></div>}</>}
 </div></main>
}
