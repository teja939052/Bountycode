import {useState,useEffect,useId} from "react";
import GuideCreature from "./GuideCreature";
import {answerDoubt,guideFocus,type GuideFact} from "../../utils/cresnelContext.mjs";
import {lessonsApi,type LessonLearningContext} from "../../services/api/lessons";
import "./cresnelGuide.css";

export default function CresnelDoubts({lessonSlug,title,facts,feedback,reviewOnly=false,scope="lesson"}:{lessonSlug:string;title:string;facts:GuideFact[];feedback?:boolean|null;reviewOnly?:boolean;scope?:"lesson"|"practice"}){
 const [open,setOpen]=useState(false),[question,setQuestion]=useState(""),[result,setResult]=useState<{scope:string;answer:ReturnType<typeof answerDoubt>}|null>(null);
 const [context,setContext]=useState<LessonLearningContext|null>(null),[status,setStatus]=useState("idle");
 const uid=useId();
 const factSignature=JSON.stringify([lessonSlug,title,feedback,facts]);
 useEffect(()=>{setResult(null)},[feedback,title,factSignature]);
 useEffect(()=>{
  if(!open||reviewOnly||scope==="practice")return;
  let active=true;setContext(null);setStatus("loading");
  lessonsApi.learningContext(lessonSlug).then(data=>{if(active){setContext(data);setStatus("ready")}}).catch(()=>{if(active)setStatus("unavailable")});
  return()=>{active=false};
 },[open,lessonSlug,reviewOnly,scope]);
 const focus=guideFocus(reviewOnly||scope==="practice"?{status:"preview_only"}:context,feedback);
 const ask=(kind:string)=>setResult({scope:factSignature,answer:answerDoubt(facts,question,kind)});
 const currentAnswer=result?.scope===factSignature?result.answer:null;
 return <aside className="cresnel-doubts" aria-label="Cresnel doubts">
  <button className="cresnel-doubt-toggle" type="button" aria-expanded={open} aria-controls={uid} onClick={()=>setOpen(v=>!v)}>
   <span className="cresnel-doubt-avatar"><GuideCreature state={open?"thinking":"idle"}/></span>
   <span><strong>Ask Cresnel</strong><small>{scope==="practice"?"Need help with this question?":"Stuck on this step? Revisit its reasoning."}</small></span><span aria-hidden="true">{open?"−":"+"}</span>
  </button>
  {open&&<div id={uid} className="cresnel-doubt-body">
   <p className="cresnel-doubt-context">{scope==="practice"?"Current question":"Current step"} · {title}</p>
   <p>{scope==="practice"&&feedback==null?"Read the question and use only the hints you have revealed. Your answer is still checked by the server.":focus.text}</p>
   {status==="loading"&&<small role="status">Checking recorded learning context…</small>}
   {status==="unavailable"&&<small role="status">Recorded context is unavailable. Lesson references still work.</small>}
   {!reviewOnly&&context?.mastery&&status==="ready"&&<small>Recorded level: {context.mastery.level.replaceAll("_"," ")} · {context.mastery.recorded_attempts} attempts</small>}
   <div className="cresnel-doubt-actions">
    {facts.some(f=>f.id==="concept")&&<button type="button" onClick={()=>ask("concept")}>{scope==="practice"?"Revisit question":"Revisit idea"}</button>}
    {facts.some(f=>f.id==="example"||f.id==="formula")&&<button type="button" onClick={()=>ask("example")}>Show example</button>}
    {facts.some(f=>f.id==="feedback"||f.id==="tip")&&<button type="button" onClick={()=>ask("feedback")}>Review feedback</button>}
    {facts.some(f=>f.id.startsWith("hint-"))&&<button type="button" onClick={()=>ask("hint")}>Revisit revealed hint</button>}
   </div>
   <form onSubmit={e=>{e.preventDefault();ask("search")}}>
    <label htmlFor={uid+"-q"}>{scope==="practice"?"Find a term in this question":"Find a term in this step"}</label>
    <div className="cresnel-doubt-form"><input id={uid+"-q"} value={question} maxLength={500} onChange={e=>{setQuestion(e.target.value);setResult(null)}} placeholder="e.g. loop condition"/><button type="submit" disabled={!question.trim()}>Find explanation</button></div>
   </form>
   {currentAnswer&&<div role="status" className="cresnel-doubt-answer">{currentAnswer.label&&<strong>{currentAnswer.label}</strong>}<p>{currentAnswer.message}</p></div>}
   <small>Uses visible {scope==="practice"?"question":"lesson"} references, not a free-form AI tutor. No mastery or assessment credit.</small>
  </div>}
 </aside>;
}
