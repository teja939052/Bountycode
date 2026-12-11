import NextMission from './NextMission';
import {useEffect,useState} from "react";
import {Link} from "react-router-dom";
import {lessonsApi,type LessonLearningContext} from "../../services/api/lessons";

/** Display available actions, never infer mastery or choose the next mission. */
export default function LessonLearningHandoff({lessonSlug,saved}:{lessonSlug:string;saved?:boolean}){
 const [context,setContext]=useState<LessonLearningContext|null>(null);
 const [error,setError]=useState(false),[retry,setRetry]=useState(0);
 useEffect(()=>{let active=true;setContext(null);setError(false);
   lessonsApi.learningContext(lessonSlug).then(data=>{if(active)setContext(data)})
     .catch(()=>{if(active)setError(true)});
   return()=>{active=false};
 },[lessonSlug,retry]);
 return <section className="mt-5 rounded-lg border border-[#d5e5d8] bg-white p-5 text-[#17231c]">
 <h3 className="font-semibold">Apply your understanding independently</h3>
 <p className="mt-1 text-sm">{saved===true?"Your lesson check is saved. Take an independent challenge to demonstrate mastery.":"Your check passed, but saved formative progress is not confirmed. Independent evidence is separate."}</p>
 {error?<p role="alert" className="mt-3 text-sm">Unable to verify available checks. <button className="underline" onClick={()=>setRetry(x=>x+1)}>Retry</button></p>:!context?<p role="status" className="mt-3 text-sm">Checking available activities…</p>:<>
 {context.status!=="preview_only"&&!(context.concept_assessment_available??0)&&<p className="mt-3 text-xs text-slate-600">A new interview challenge for this exact lesson is not currently available. General skill checks are separate.</p>}
 {context.mastery&&<p className="mt-3 text-sm">Recorded skill level: {context.mastery.level.replaceAll("_"," ")} · {context.mastery.recorded_attempts} recorded attempts</p>}
 {context.skill_id&&(context.concept_assessment_available??0)>0&&<Link className="mt-3 block rounded border border-[#146b43] bg-[#146b43] text-white px-4 py-3 text-sm font-semibold" to={"/prepare/assessment/"+encodeURIComponent(context.skill_id)+"?lesson="+encodeURIComponent(lessonSlug)}>Interview challenge for this concept ({context.concept_assessment_available} available)</Link>}
 {context.status==="available"&&context.skill_id&&context.assessment_available>0?<Link className="mt-3 inline-block rounded border border-[#146b43] bg-[#146b43] text-white px-4 py-3 text-sm font-semibold" to={"/prepare/assessment/"+encodeURIComponent(context.skill_id)}>General skill check ({context.assessment_available} available)</Link>:<p className="mt-3 text-sm">{context.status==="preview_only"?"Review-only lesson; independent checks are not attached to draft content.":context.status==="skill_not_installed"?"This skill is not installed in the learning database yet.":context.status==="unmapped"?"A canonical assessment mapping is not available for this lesson.":(context.concept_assessment_available??0)>0?"":"No unused released assessment is available for this skill."}</p>}
 {!!context.open_repair_count&&context.skill_id&&<Link className="mt-3 block text-sm underline" to={"/repair/"+encodeURIComponent(context.skill_id)}>View {context.open_repair_count} open repair {context.open_repair_count===1?"mission":"missions"}</Link>}
 </>}
 <NextMission excludePath={"/lessons/"+encodeURIComponent(lessonSlug)}/>
 </section>;
}
