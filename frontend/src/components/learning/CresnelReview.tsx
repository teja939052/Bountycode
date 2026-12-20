import {useEffect,useId,useState} from "react";
import GuideCreature from "./GuideCreature";
import CresnelRoute from "./CresnelRoute";
import AuthoredLessonTrace from "./AuthoredLessonTrace";
import InterviewRecall from "./InterviewRecall";
import CresnelDoubts from "./CresnelDoubts";
import CresnelSceneVoice from "./CresnelSceneVoice";
import {contextFacts} from "../../utils/cresnelContext.mjs";
import FoundationLabSlot from "./foundation-labs/FoundationLabSlot";
import {requestWithRetry} from "../../services/api/request";
import "./cresnelReview.css";

type Story = {
 lesson_id:string; version:number; title:string; objective:string; theme:string;
 scenes:{phase:string;narration:string;prompt:string|null;hints?:string[]}[];
 prediction:{prompt:string;options:string[];correct_index:number;hints:string[];explanation:string};
 example:{language:string|null;code:string|null;expected:string|null;authored_trace?:unknown};
 transfer:{prompt:string|null;expected:string|null;code?:string|null;authored_trace?:unknown};
 interview?:{prompt:string;reference:string};
 visual_lab_available:boolean;review_only:true;
};
const names=["Feel","Discover","Predict","Build","Break","Transfer","Return"];

export function CresnelStory({story,preferredLanguage}:{story:Story;preferredLanguage:string}){
 const uid=useId();
 const [step,setStep]=useState(0),[choice,setChoice]=useState<number|null>(null);
 const [attempted,setAttempted]=useState(false),[hint,setHint]=useState(0),[reveal,setReveal]=useState(false);
 const [transfer,setTransfer]=useState(false),[showLab,setShowLab]=useState(false),[speaking,setSpeaking]=useState(false);
 const [sceneHint,setSceneHint]=useState(0);
 useEffect(()=>setSceneHint(0),[step]);
 const scene=story.scenes[step],prediction=story.prediction;
 const correct=choice===prediction.correct_index;
 const ready=step!==2||reveal||(attempted&&correct);
 const reset=()=>{setStep(0);setChoice(null);setAttempted(false);setHint(0);setReveal(false);setTransfer(false);setShowLab(false);setSceneHint(0)};
 return <section className="cresnel-review" data-blossom={story.theme} aria-label="Cresnel draft review">
  <header><p className="cr-kicker">CRESNEL · AUTHOR REVIEW · FORMATIVE ONLY</p><h2>{story.title}</h2><p>{story.objective}</p></header>
  <CresnelRoute titles={names} current={step}/>
  <div className="cr-narration">{step===3&&story.visual_lab_available&&showLab?<span aria-hidden="true"/>:<GuideCreature state={step===2&&!attempted?"thinking":attempted&&correct&&step===2?"success":speaking?"speaking":"idle"}/>}<div><h3>{names[step]}</h3><p aria-live="polite">{scene.narration}</p>{scene.prompt&&step!==2&&<p className="cr-prompt">{scene.prompt}</p>}</div></div>
  <CresnelSceneVoice key={story.lesson_id+":"+step} text={scene.narration} onSpeakingChange={setSpeaking}/>
  {story.example.code&&step>=1&&(!story.example.authored_trace||step<=2)&&<pre className="cr-code" aria-label="Authored example"><code>{story.example.code}</code></pre>}
  {step===2&&<fieldset className="cr-prediction"><legend>{prediction.prompt}</legend>{prediction.options.map((option,i)=><label key={i}><input type="radio" name={uid} checked={choice===i} disabled={reveal||(attempted&&correct)} onChange={()=>{setChoice(i);setAttempted(false)}}/>{option}</label>)}<button type="button" disabled={choice===null||reveal||(attempted&&correct)} onClick={()=>setAttempted(true)}>Check prediction</button>
   {attempted&&<p role="status">{correct?prediction.explanation:"Not quite. Revisit the example, or ask for a hint."}</p>}
   {attempted&&!correct&&!reveal&&<><button type="button" disabled={hint>=prediction.hints.length} onClick={()=>setHint(x=>x+1)}>Reveal next hint</button>{prediction.hints.slice(0,hint).map((h,i)=><p key={i}>{h}</p>)}<button type="button" onClick={()=>setReveal(true)}>Show explanation</button></>}
   {reveal&&<p role="status">{prediction.explanation}</p>}
  </fieldset>}
  {step>=3&&story.example.expected&&<div className="cr-result"><strong>Authored expected result</strong><pre>{story.example.expected}</pre><small>Not a live execution trace.</small></div>}
  {step!==2&&!!scene.hints?.length&&<div className="cr-result"><button type="button" disabled={sceneHint>=scene.hints.length} onClick={()=>setSceneHint(n=>n+1)}>{sceneHint>=scene.hints.length?"All hints revealed":"Need a hint?"}</button>{scene.hints.slice(0,sceneHint).map(h=><p key={h}>{h}</p>)}</div>}
  {step===3&&story.example.code&&story.example.authored_trace!=null&&<AuthoredLessonTrace key={story.lesson_id+":worked"} source={story.example.code} raw={story.example.authored_trace}/>}
  {step===5&&story.transfer.code&&story.transfer.authored_trace!=null&&<AuthoredLessonTrace key={story.lesson_id+":transfer"} source={story.transfer.code} raw={story.transfer.authored_trace}/>}
  {step===6&&story.interview&&<InterviewRecall practice={story.interview}/>}
  {step===3&&story.visual_lab_available&&<><button type="button" aria-expanded={showLab} onClick={()=>setShowLab(v=>!v)}>{showLab?"Hide experiment":"Explore a separate interactive example"}</button>{showLab&&<FoundationLabSlot lessonSlug={story.lesson_id} preferredLanguage={preferredLanguage}/>}</>}
  {step===3&&!story.visual_lab_available&&<p className="cr-note">Interactive primitive binding is pending review. This scene is an authored explanation, not a live simulation.</p>}
  {step===5&&story.transfer.prompt&&<div className="cr-result"><p>{story.transfer.prompt}</p><button type="button" onClick={()=>setTransfer(v=>!v)} aria-expanded={transfer}>{transfer?"Hide reference":"Reveal formative reference"}</button>{transfer&&<p>{story.transfer.expected??"Reference result not supplied."}</p>}</div>}
  <CresnelDoubts key={story.lesson_id+":"+step} lessonSlug={story.lesson_id} title={names[step]} facts={contextFacts({content:scene.narration},reveal||(attempted&&correct)?prediction.explanation:undefined,step===2&&attempted&&!correct&&!reveal?prediction.hints.slice(0,hint):scene.hints?.slice(0,sceneHint)??[])} feedback={attempted?correct:null} reviewOnly/>
  <nav className="cr-controls" aria-label="Story controls"><button type="button" disabled={step===0} onClick={()=>setStep(s=>s-1)}>Back</button><button type="button" onClick={reset}>Reset</button><button type="button" className="cr-primary" disabled={!ready||step===6} onClick={()=>setStep(s=>s+1)}>{step===6?"Story reviewed":"Continue"}</button></nav>
  <p className="cr-note">Draft review only. No mastery, assessment, reward or plan completion is recorded. Use the normal lesson flow for server-owned independent checks and the daily plan.</p>
 </section>
}
export default function CresnelReview({lessonSlug,preferredLanguage}:{lessonSlug:string;preferredLanguage:string}){
 const [story,setStory]=useState<Story|null>(null),[unavailable,setUnavailable]=useState(false);
 useEffect(()=>{let live=true;const controller=new AbortController();setStory(null);setUnavailable(false);
 requestWithRetry<Story>("/api/v1/lesson-runtime/cresnel-review/"+encodeURIComponent(lessonSlug),{cache:"no-store",signal:controller.signal},0).then(s=>{if(live){if(s.review_only===true&&s.lesson_id===lessonSlug&&s.scenes?.length===7)setStory(s);else setUnavailable(true)}}).catch(()=>{if(live)setUnavailable(true)});
 return()=>{live=false;controller.abort()};
 },[lessonSlug]);
 return story?<CresnelStory key={story.lesson_id+":"+story.version} story={story} preferredLanguage={preferredLanguage}/>:<p role="status">{unavailable?"Cresnel draft review is unavailable. The normal lesson is unchanged.":"Opening draft review…"}</p>
}
