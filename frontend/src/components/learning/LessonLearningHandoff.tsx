import NextMission from './NextMission';
import {useEffect,useState} from "react";
import {Link} from "react-router-dom";
import {lessonsApi,type LessonLearningContext} from "../../services/api/lessons";

/** Display available actions, never infer mastery or choose the next mission. */
export default function LessonLearningHandoff({lessonSlug,saved,entry="check"}:{lessonSlug:string;saved?:boolean;entry?:"check"|"teaching"}){
 const [context,setContext]=useState<LessonLearningContext|null>(null);
 const [error,setError]=useState(false),[retry,setRetry]=useState(0);
 useEffect(()=>{let active=true;setContext(null);setError(false);
   lessonsApi.learningContext(lessonSlug,true).then(data=>{if(active)setContext(data)})
     .catch(()=>{if(active)setError(true)});
   return()=>{active=false};
 },[lessonSlug,retry]);
 return <section className="mt-5 rounded-lg border border-[#d5e5d8] bg-white p-5 text-[#17231c]">
 <h3 className="font-semibold">Apply your understanding independently</h3>
 <p className="mt-1 text-sm">{entry==="teaching"?"This is a teaching activity, not a scored check. The server determines which independent activities are available.":saved===true?"Your lesson check is saved. Take an independent challenge to demonstrate mastery.":"Your check passed, but saved formative progress is not confirmed. Independent evidence is separate."}</p>
 {error?<p role="alert" className="mt-3 text-sm">Unable to verify available checks. <button className="underline" onClick={()=>setRetry(x=>x+1)}>Retry</button></p>:!context?<p role="status" className="mt-3 text-sm">Checking available activities…</p>:<>
 {context.mastery&&<p className="mt-3 text-sm">Recorded skill level: {context.mastery.level.replaceAll("_"," ")} · {context.mastery.recorded_attempts} recorded attempts</p>}
 {context.concept_check_status==="passed"&&<p className="mt-3 text-sm">Independent concept check passed. Continue building evidence across new problems.</p>}
 {context.concept_check_status==="formative_required"&&<p className="mt-3 text-sm">Complete and save the lesson knowledge check before starting its independent concept challenge.</p>}
 {context.concept_check_status==="fresh_check_needed"&&<p className="mt-3 text-sm">A fresh independent concept check is needed. Your previous attempt is not a diagnosis.</p>}
 {context.skill_id&&(context.concept_assessment_available??0)>0&&<Link className="mt-3 block rounded border border-[#146b43] bg-[#146b43] text-white px-4 py-3 text-sm font-semibold" to={"/prepare/assessment/"+encodeURIComponent(context.skill_id)+"?lesson="+encodeURIComponent(lessonSlug)}>Independent concept challenge ({context.concept_assessment_available} available)</Link>}
 {context.status==="available"&&context.skill_id&&context.assessment_available>0?<Link className="mt-3 inline-block rounded border border-[#146b43] bg-[#146b43] text-white px-4 py-3 text-sm font-semibold" to={"/prepare/assessment/"+encodeURIComponent(context.skill_id)}>{context.next_check_kind==="retention"?"Start or resume delayed retrieval":context.next_check_kind==="transfer"?"Start or resume transfer check":context.next_check_kind==="acquisition"?"Start or resume independent acquisition check":"Start or resume independent check"} ({context.assessment_available} available)</Link>:<p className="mt-3 text-sm">{context.status==="preview_only"?"Review-only lesson; independent checks are not attached to draft content.":context.status==="skill_not_installed"?"This skill is not installed in the learning database yet.":context.status==="unmapped"?"A canonical assessment mapping is not available for this lesson.":"No unused released assessment is available for this skill."}</p>}
 {context.checkpoint&&<section className="mt-4 rounded-lg border p-3">
  <h4 className="font-semibold">Five-module checkpoint</h4>
  <p className="text-sm">{context.checkpoint.status==="completed"?"All five independent checks passed. This does not by itself establish skill mastery.":context.checkpoint.status==="available"?"Independent concept checks are available for the remaining modules.":"Some modules still require release, completed formative work, or eligible independent questions."} These are separate server-graded checks, not a combined score.</p>
  <p className="mt-2 text-sm">{context.checkpoint.passed_modules??0} of {context.checkpoint.modules.length} independent checks passed</p>
  <ul className="mt-2 space-y-2 text-sm">{context.checkpoint.modules.map(m=><li key={m.lesson_id}>{m.status==="available"&&m.available>0&&m.skill_id?<Link className="underline" to={"/prepare/assessment/"+encodeURIComponent(m.skill_id)+"?lesson="+encodeURIComponent(m.lesson_id)}>{m.title} · {m.available} available</Link>:m.status==="formative_required"?<Link className="underline" to={"/lessons/"+encodeURIComponent(m.lesson_id)}>{m.title} · Complete lesson check</Link>:<span>{m.title} · {m.status==="passed"?"Independent check passed":m.status==="fresh_check_needed"?"Fresh independent check needed":m.status==="unreleased"?"Awaiting review":"No eligible check yet"}</span>}</li>)}</ul>
 </section>}
 {!!context.open_repair_count&&context.skill_id&&<Link className="mt-3 block text-sm underline" to={"/repair/"+encodeURIComponent(context.skill_id)}>View {context.open_repair_count} open repair {context.open_repair_count===1?"mission":"missions"}</Link>}
 </>}
 <NextMission excludePath={"/lessons/"+encodeURIComponent(lessonSlug)}/>
 </section>;
}
