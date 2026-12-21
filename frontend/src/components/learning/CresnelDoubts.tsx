import {useState,useEffect,useId,useRef} from "react";
import GuideCreature from "./GuideCreature";
import {answerDoubt,guideFocus,type GuideFact} from "../../utils/cresnelContext.mjs";
import {lessonsApi,type LessonLearningContext} from "../../services/api/lessons";
import {requestWithRetry} from "../../services/api/request";
import "./cresnelGuide.css";

export default function CresnelDoubts({lessonSlug,title,facts,feedback,reviewOnly=false,scope="lesson",teachingStepId,visibleStepId,hintProgress}:{lessonSlug:string;title:string;facts:GuideFact[];feedback?:boolean|null;reviewOnly?:boolean;scope?:"lesson"|"practice";teachingStepId?:string;visibleStepId?:string;hintProgress?:{revealed:number;total:number;onReveal:()=>void}}){
 const [open,setOpen]=useState(false),[question,setQuestion]=useState(""),[result,setResult]=useState<{scope:string;answer:ReturnType<typeof answerDoubt>}|null>(null);
 const [context,setContext]=useState<LessonLearningContext|null>(null),[status,setStatus]=useState("idle");
 const uid=useId();
 const [aiQuestion,setAiQuestion]=useState(""),[aiMessage,setAiMessage]=useState(""),[remaining,setRemaining]=useState<number|null>(null),[asking,setAsking]=useState(false);
 const pending=useRef<AbortController|null>(null);
 // Explanations belong to a particular visible lesson/step, whereas the
 // allowance belongs to the module. Cancel stale requests and clear their
 // UI state before allowing another step to ask.
 const aiScope=JSON.stringify([lessonSlug,teachingStepId,visibleStepId,scope,reviewOnly]);
 const [activeAiScope,setActiveAiScope]=useState(aiScope);
 const contextLesson=useRef<string|null>(null);
 const interruptedAllowance=useRef(false);
 useEffect(()=>{
  setActiveAiScope(aiScope);setAiQuestion("");setAiMessage("");setAsking(false);
  // A canceled client request might already have consumed server allowance.
  if(interruptedAllowance.current){setRemaining(null);interruptedAllowance.current=false}
  return()=>{if(pending.current){interruptedAllowance.current=true;pending.current.abort();pending.current=null}};
 },[aiScope]);
 useEffect(()=>{setRemaining(null)},[lessonSlug]);
 useEffect(()=>{setOpen(false);setQuestion("");setResult(null)},[visibleStepId]);
 const canAskAI=activeAiScope===aiScope&&!reviewOnly&&scope==="lesson"&&!!teachingStepId&&status==="ready"&&contextLesson.current===lessonSlug&&!!context&&context.status!=="preview_only";
 const askAI=async()=>{
  if(!canAskAI||!aiQuestion.trim()||pending.current||remaining===0)return;
  const controller=new AbortController();pending.current=controller;setAsking(true);setAiMessage("");
  try{
   const data=await requestWithRetry<{message:string;status:string;remaining_requests:number}>("/api/v1/captain-byte/lesson-explanation",{method:"POST",body:JSON.stringify({lesson_id:lessonSlug,step_id:teachingStepId,student_message:aiQuestion.trim()}),signal:controller.signal,timeoutMs:25000},0);
   if(controller.signal.aborted||pending.current!==controller)return;
   setAiMessage(data.message);setRemaining(data.remaining_requests);
  }catch(error){
   if(controller.signal.aborted||pending.current!==controller)return;
   if((error as {status?:number})?.status===429){setRemaining(0);setAiMessage("Your three AI requests for this module are used. The authored hints remain available.")}
   else setAiMessage("AI guidance is unavailable. You can still use the authored explanation and hints.");
  }finally{if(pending.current===controller){pending.current=null;setAsking(false)}}
 };
 const factSignature=JSON.stringify([lessonSlug,title,feedback,facts]);
 useEffect(()=>{setResult(null)},[feedback,title,factSignature]);
 useEffect(()=>{
  if(!open||reviewOnly||scope==="practice")return;
  let active=true;contextLesson.current=null;setContext(null);setStatus("loading");
  lessonsApi.learningContext(lessonSlug).then(data=>{if(active){contextLesson.current=lessonSlug;setContext(data);setStatus("ready")}}).catch(()=>{if(active)setStatus("unavailable")});
  return()=>{active=false};
 },[open,lessonSlug,reviewOnly,scope]);
 const currentContext=contextLesson.current===lessonSlug?context:null;
 const focus=guideFocus(reviewOnly||scope==="practice"?{status:"preview_only"}:currentContext,feedback);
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
   {!reviewOnly&&currentContext?.mastery&&status==="ready"&&<small>Recorded level: {currentContext.mastery.level.replaceAll("_"," ")} · {currentContext.mastery.recorded_attempts} attempts</small>}
   <div className="cresnel-doubt-actions">
    {scope==="lesson"&&hintProgress&&hintProgress.revealed<hintProgress.total&&<button type="button" onClick={()=>{hintProgress.onReveal();setResult(null)}}>Reveal next hint ({hintProgress.revealed+1}/{hintProgress.total})</button>}
    {facts.some(f=>f.id==="concept")&&<button type="button" onClick={()=>ask("concept")}>{scope==="practice"?"Revisit question":"Revisit idea"}</button>}
    {facts.some(f=>f.id==="example"||f.id==="formula")&&<button type="button" onClick={()=>ask("example")}>Show example</button>}
    {facts.some(f=>f.id==="feedback"||f.id==="tip")&&<button type="button" onClick={()=>ask("feedback")}>Review feedback</button>}
    {facts.some(f=>f.id.startsWith("hint-"))&&<button type="button" onClick={()=>ask("hint")}>Revisit revealed hint</button>}
   </div>
   <form onSubmit={e=>{e.preventDefault();ask("search")}}>
    <label htmlFor={uid+"-q"}>{scope==="practice"?"Find a term in this question":"Find a term in this step"}</label>
    <div className="cresnel-doubt-form"><input id={uid+"-q"} value={question} maxLength={500} onChange={e=>{setQuestion(e.target.value);setResult(null)}} placeholder="e.g. loop condition"/><button type="submit" disabled={!question.trim()}>Find explanation</button></div>
   </form>
   {scope==="lesson"&&hintProgress&&facts.some(f=>f.id.startsWith("hint-"))&&<ol aria-label="Revealed lesson hints" className="list-decimal pl-5 text-sm space-y-1">{facts.filter(f=>f.id.startsWith("hint-")).map(f=><li key={f.id}>{f.text}</li>)}</ol>}
   {currentAnswer&&<div role="status" className="cresnel-doubt-answer">{currentAnswer.label&&<strong>{currentAnswer.label}</strong>}<p>{currentAnswer.message}</p></div>}
   <small>Reference lookup uses visible {scope==="practice"?"question":"lesson"} material. No mastery or assessment credit.</small>
   {canAskAI&&<form onSubmit={e=>{e.preventDefault();void askAI()}} className="cresnel-doubt-body">
    <label htmlFor={uid+"-ai"}>Ask for a different explanation</label>
    <div className="cresnel-doubt-form"><input id={uid+"-ai"} value={aiQuestion} maxLength={1000} onChange={e=>setAiQuestion(e.target.value)} placeholder="What are you confused about?"/><button type="submit" disabled={asking||!aiQuestion.trim()||remaining===0}>{asking?"Asking…":"Ask Cresnel"}</button></div>
    <small>{remaining===null?"Up to 3 AI requests per module.":remaining+" AI requests remaining for this module."} Authored hints are unlimited.</small>
    {aiMessage&&<div role="status" className="cresnel-doubt-answer"><p>{aiMessage}</p></div>}
   </form>}
  </div>}
 </aside>;
}
