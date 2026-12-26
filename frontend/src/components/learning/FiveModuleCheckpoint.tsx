import {useState} from "react";
import {Link} from "react-router-dom";
import api from "../../services/api";
import type {FiveModuleCheckpointData} from "../../pages/LessonPlayer";

type Verdict={passed:boolean;score:number;results:{index:number;correct:boolean;explanation?:string}[]};
export default function FiveModuleCheckpoint({data}:{data:FiveModuleCheckpointData}){
  const [open,setOpen]=useState(false),[answers,setAnswers]=useState<Record<string,Record<string,number>>>({});
  const [results,setResults]=useState<Record<string,Verdict>>({}),[busy,setBusy]=useState(false),[error,setError]=useState("");
  const complete=data.modules.every(m=>m.questions.every((_,i)=>answers[m.lesson_id]?.[String(i)]!==undefined));
  const submitted=data.modules.every(m=>!!results[m.lesson_id]);
  async function submit(){
    if(busy||!complete)return;
    setBusy(true);setError("");
    const updated={...results};
    try {
      for(const m of data.modules){
        if(updated[m.lesson_id])continue;
        const verdict=await api.lessons.formativeCheck({lesson_id:m.lesson_id,answers:answers[m.lesson_id]});
        updated[m.lesson_id]=verdict as Verdict;
        setResults({...updated});
      }
    } catch {setError("Some checks could not be saved. Retry to continue from the remaining modules.");}
    finally {setBusy(false);}
  }
  return <section className="mt-6 space-y-4 rounded-2xl border border-teal-200 bg-white p-5 text-slate-900" aria-label="Five-module checkpoint">
    <p className="text-xs font-semibold uppercase tracking-widest text-teal-800">Five-module checkpoint</p>
    <h2 className="text-xl font-bold">Connect what you learned</h2>
    <p className="text-sm text-slate-600">{data.preview_only?"Draft preview · progress may not be saved. ":""}Review the five module checks together. This is formative practice and does not award mastery.</p>
    <ol className="grid gap-2 sm:grid-cols-5">{data.modules.map((m,i)=><li key={m.lesson_id} className="rounded-lg border border-slate-200 p-2 text-xs">
      <span className="block text-teal-800">Module {i+1}</span><Link className="font-semibold underline" to={"/lessons/"+encodeURIComponent(m.lesson_id)}>{m.title}</Link>
    </li>)}</ol>
    {!open?<button type="button" className="rounded-lg bg-teal-800 px-4 py-2 text-white" onClick={()=>setOpen(true)}>Open checkpoint</button>:<>
      {data.modules.map((m,mi)=><fieldset key={m.lesson_id} className="space-y-3 rounded-xl border border-slate-200 p-3">
        <legend className="px-1 font-semibold">{mi+1}. {m.title}</legend>
        {m.questions.map((q,qi)=><div key={qi} className="space-y-2"><p>{q.prompt}</p>
          {q.options.map((option,oi)=><button type="button" key={oi} disabled={busy||!!results[m.lesson_id]}
            aria-pressed={answers[m.lesson_id]?.[String(qi)]===oi}
            onClick={()=>setAnswers(prev=>({...prev,[m.lesson_id]:{...prev[m.lesson_id],[String(qi)]:oi}}))}
            className="block w-full rounded-lg border border-slate-200 px-3 py-2 text-left text-sm aria-pressed:border-teal-700 aria-pressed:bg-teal-50">{option}</button>)}
          {results[m.lesson_id]?.results?.find(r=>r.index===qi)&&<p role="status" className="text-sm text-slate-700">
            {results[m.lesson_id].results[qi]?.correct?"Correct. ":"Review. "}{results[m.lesson_id].results[qi]?.explanation}</p>}
        </div>)}
      </fieldset>)}
      {error&&<p role="alert" className="text-sm text-red-700">{error}</p>}
      {submitted?<div className="space-y-2"><p role="status" className="font-semibold">{Object.values(results).filter(r=>r.passed).length} of {data.modules.length} module checks passed.</p>
        <button type="button" className="rounded border px-3 py-2" onClick={()=>{setAnswers({});setResults({});setError("");}}>Practice again</button></div>:
        <button type="button" disabled={!complete||busy} className="rounded-lg bg-teal-800 px-4 py-2 text-white disabled:opacity-50" onClick={()=>void submit()}>{busy?"Checking…":error?"Retry remaining checks":"Submit checkpoint"}</button>}
    </>}
  </section>;
}
