import React,{useState,useRef,useLayoutEffect} from 'react';
import gsap from 'gsap';
import {MemoryStudio,OwnershipStudio} from './MemoryStudio';
import TraceStudio from './TraceStudio';
import {KnowledgeAtlas} from './KnowledgeAtlas';
import './experience.css';
const labs={memory:MemoryStudio,ownership:OwnershipStudio,trace:TraceStudio};
// Host owns session, grading, retries, hint policy and next action.
export default function LessonExperience({lesson,assessment,onAnswer,onHint,onContinue,onReflection}){
 const [reveal,setReveal]=useState(false),[prediction,setPrediction]=useState(''),[answer,setAnswer]=useState(''),[reflection,setReflection]=useState('');
 const panel=useRef(null); const Lab=labs[lesson.lab];
 useLayoutEffect(()=>{if(window.matchMedia('(prefers-reduced-motion: reduce)').matches)return;const ctx=gsap.context(()=>gsap.fromTo(panel.current,{opacity:.5,y:6},{opacity:1,y:0,duration:.24}),panel);return()=>ctx.revert()},[reveal]);
 const task=assessment?.kind==='independent'?lesson.independent:lesson.quiz;
 return <article className="bc-experience"><header><small>BOUNTYCODE / LEARNING STUDIO / {lesson.language}</small><h1>{lesson.topic}</h1><p>{lesson.purpose}</p></header><section><small>01 / UNDERSTAND</small><h2>The underlying rule</h2><p>{lesson.intuition}</p><div className="bc-exp-split"><pre>{lesson.example.code}</pre><div><label>Predict the output<textarea value={prediction} onChange={e=>setPrediction(e.target.value)}/></label><button onClick={()=>setReveal(true)}>Inspect worked example</button>{reveal&&<div ref={panel}><output>{lesson.example.expected_output}</output><p>{lesson.example.explanation}</p></div>}</div></div></section>{Lab&&<section><small>02 / EXPERIMENT</small><Lab/></section>}<section><small>03 / CONNECT THE DOTS</small>{lesson.atlas?<KnowledgeAtlas map={lesson.atlas} onRecall={onReflection}/>:<><h2>Apply the rule elsewhere</h2><p>{lesson.recall}</p><textarea aria-label="Reflection" value={reflection} onChange={e=>setReflection(e.target.value)}/>{onReflection&&<button onClick={()=>onReflection({text:reflection,kind:'ungraded_reflection'})}>Save reflection</button>}</>}</section>{task&&assessment&&<section><small>04 / PROVE UNDERSTANDING</small><h2>{task.prompt}</h2>{task.code&&<pre>{task.code}</pre>}<form onSubmit={e=>{e.preventDefault();onAnswer(answer)}}>{task.options.length?task.options.map(o=><label key={o.id}><input type="radio" name="answer" checked={answer===o.id} onChange={()=>setAnswer(o.id)}/>{o.label}</label>):<textarea aria-label="Your answer" value={answer} onChange={e=>setAnswer(e.target.value)}/>}<button disabled={!answer.trim()||assessment.pending||assessment.closed}>Submit answer</button></form><button disabled={assessment.pending||assessment.closed} onClick={onHint}>Request hint</button>{assessment.hint&&<p>{assessment.hint}</p>}<output aria-live="polite">{assessment.feedback}</output>{assessment.canContinue&&<button onClick={onContinue}>Continue</button>}</section>}</article>
}
