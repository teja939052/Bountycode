import {useState} from "react";
import {useQuery} from "@tanstack/react-query";
import {Link} from "react-router-dom";
import {curriculumApi} from "../services/api/curriculum";
type Role={role_id:string;display_name:string;description:string;target_companies:string[];skill_count:number;phases:string[]};
export default function LearningPaths(){
 const [selected,setSelected]=useState("");
 const roles=useQuery({queryKey:["curriculum","roles"],queryFn:async()=>await curriculumApi.listRoles() as {roles:Role[]}});
 const role=roles.data?.roles.find(r=>r.role_id===selected);
 return <main className="mx-auto max-w-5xl space-y-5 p-6"><Link to="/prepare?area=journey" className="text-sm underline">Back to journey</Link><h1 className="text-2xl font-semibold">Role curriculum library</h1><p className="text-sm opacity-75">Explore authored curriculum outlines. Listed skills are learning targets, not verified mastery or readiness.</p>{roles.isPending?<p role="status">Loading roles…</p>:roles.isError?<p role="alert">Unable to load roles. <button className="underline" onClick={()=>void roles.refetch()}>Retry</button></p>:<><div className="grid gap-3 sm:grid-cols-2">{(roles.data?.roles??[]).map(r=><button key={r.role_id} aria-pressed={selected===r.role_id} onClick={()=>setSelected(r.role_id)} className="rounded-xl border p-4 text-left"><h2 className="font-semibold">{r.display_name}</h2><p className="mt-1 text-sm">{r.description}</p><p className="mt-2 text-xs opacity-70">{r.skill_count} curriculum skills</p></button>)}</div>{role&&<section className="space-y-3 rounded-xl border p-5"><h2 className="text-lg font-semibold">{role.display_name}</h2><h3 className="font-medium">Curriculum phases</h3><ol className="list-decimal pl-5">{role.phases.map(p=><li key={p}>{p.replaceAll("_"," ")}</li>)}</ol><h3 className="font-medium">Target companies in this outline</h3><p>{role.target_companies.join(", ")||"No company mapping listed"}</p><Link className="underline" to="/prepare?area=profile">Set your actual preparation target</Link></section>}</>}</main>
}
