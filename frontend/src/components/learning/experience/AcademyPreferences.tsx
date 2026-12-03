import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { requestWithRetry as request, clearApiCache } from "@/services/api/request";

type Profile = {
  target_role: string; target_companies: string[]; preferred_language: string;
  daily_minutes: number; weekly_days: number; assessment_date: string | null;
  placement_date: string | null;
  [key: string]: unknown;
};
type Blueprint = { id: string; name: string };
const roles = ["software_engineer","full_stack_developer","backend_developer","frontend_developer","qa_engineer","data_analyst","devops_engineer","support_engineer","undecided"];
const languages = ["c","cpp","python","java","javascript"];
const initial: Profile = {target_role:"undecided",target_companies:[],preferred_language:"cpp",daily_minutes:60,weekly_days:5,assessment_date:null,placement_date:null};
const field = "mt-2 w-full rounded-xl border border-slate-300 bg-transparent p-3 dark:border-slate-700";
export default function AcademyPreferences() {
  const [profile,setProfile] = useState<Profile|null>(null);
  const [companies,setCompanies] = useState<Blueprint[]>([]);
  const [error,setError] = useState("");
  const [saving,setSaving] = useState(false);
  const [saved,setSaved] = useState(false);
  useEffect(()=>{
    let active=true;
    clearApiCache();
    Promise.all([
      request<{profile:Profile|null}>("/api/v1/academy/profile"),
      request<{blueprints:Blueprint[]}>("/api/v1/company-prep/blueprints"),
    ]).then(([p,b])=>{if(active){setProfile(p.profile ?? initial);setCompanies(b.blueprints.filter(x=>x.id&&x.name));}})
      .catch(()=>{if(active)setError("Unable to load your saved preferences. Reload to retry.");});
    return ()=>{active=false};
  },[]);
  function update<K extends keyof Profile>(key:K,value:Profile[K]) {
    setSaved(false);setProfile(p=>p?{...p,[key]:value}:p);
  }
  async function save(e:React.FormEvent) {
    e.preventDefault();if(!profile||saving)return;
    setSaving(true);setError("");setSaved(false);
    try {
      const result=await request<{profile:Profile}>("/api/v1/academy/profile",{method:"PUT",body:JSON.stringify(profile)});
      if(!result.profile)throw Error("Save not confirmed");
      setProfile(result.profile);setSaved(true);
    } catch {setError("Preferences could not be saved. Your changes are still here.");}
    finally {setSaving(false);}
  }
  return <main className="mx-auto max-w-4xl space-y-6 p-5 sm:p-8">
    <Link to="/prepare" className="text-sm font-medium text-indigo-600 dark:text-indigo-300">← Back to Today</Link>
    <header><p className="text-sm text-slate-500">Preparation settings</p><h1 className="mt-2 text-3xl font-bold">Build a plan around your life.</h1><p className="mt-2 text-slate-500">Your saved study time, language, target companies and deadline inform the canonical daily planner.</p></header>
    {error&&<p role="alert" className="rounded-xl border border-red-500 p-3">{error}</p>}
    {saved&&<p role="status" className="rounded-xl border p-3">Preferences saved. Return to Today to generate a new proposal.</p>}
    {!profile?(!error&&<p role="status">Loading preferences…</p>):<form onSubmit={save} className="space-y-6">
      <fieldset disabled={saving} className="space-y-5 rounded-2xl border p-5">
        <legend className="px-2 font-semibold">Your targets</legend>
        <label className="block">Role<select className={field} value={profile.target_role} onChange={e=>update("target_role",e.target.value)}>{roles.map(r=><option key={r} value={r}>{r.replaceAll("_"," ")}</option>)}</select></label>
        <div><p className="mb-2 font-medium">Companies (up to 8)</p>{!companies.length&&<p>No company blueprints available.</p>}<div className="grid gap-2 sm:grid-cols-2">{companies.map(c=><label key={c.id} className="flex items-center gap-3 rounded-xl border p-3"><input type="checkbox" checked={profile.target_companies.includes(c.id)} disabled={!profile.target_companies.includes(c.id)&&profile.target_companies.length>=8} onChange={e=>update("target_companies",e.target.checked?[...profile.target_companies,c.id]:profile.target_companies.filter(x=>x!==c.id))}/>{c.name}</label>)}</div>{profile.target_companies.filter(id=>!companies.some(c=>c.id===id)).map(id=><button type="button" key={id} className="mt-2 mr-2 rounded-lg border p-2" onClick={()=>update("target_companies",profile.target_companies.filter(x=>x!==id))}>Remove unavailable target: {id}</button>)}</div>
        <div className="grid gap-4 sm:grid-cols-2"><label>Assessment date<input className={field} type="date" value={profile.assessment_date??""} onChange={e=>update("assessment_date",e.target.value||null)}/></label><label>Placement date<input className={field} type="date" value={profile.placement_date??""} onChange={e=>update("placement_date",e.target.value||null)}/></label></div>
      </fieldset>
      <fieldset disabled={saving} className="space-y-4 rounded-2xl border p-5"><legend className="px-2 font-semibold">Study capacity</legend>
        <label className="block">Preferred language<select className={field} value={profile.preferred_language} onChange={e=>update("preferred_language",e.target.value)}>{languages.map(l=><option key={l}>{l}</option>)}</select></label>
        <div className="grid gap-4 sm:grid-cols-2"><label>Minutes per study day<input className={field} type="number" required min={15} max={480} value={profile.daily_minutes} onChange={e=>update("daily_minutes",Number(e.target.value))}/></label><label>Study days per week<input className={field} type="number" required min={1} max={7} value={profile.weekly_days} onChange={e=>update("weekly_days",Number(e.target.value))}/></label></div>
        <p className="text-sm text-slate-500">Weekly capacity: {profile.daily_minutes*profile.weekly_days} minutes. Individual weekday schedules are not supported by the current profile model.</p>
      </fieldset>
      <button disabled={saving} className="rounded-xl bg-indigo-600 px-5 py-3 font-semibold text-white disabled:opacity-50">{saving?"Saving…":"Save preferences"}</button>
    </form>}
  </main>;
}
