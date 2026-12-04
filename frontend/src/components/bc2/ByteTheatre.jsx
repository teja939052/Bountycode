import React,{useState,useEffect,useRef,useLayoutEffect} from 'react';
import gsap from 'gsap';
import {validateScene,advance} from '../runtime/byte.mjs';
import './byte.css';
export default function ByteTheatre({scene,onReflection}){validateScene(scene);return <Theatre key={scene.id+':'+scene.revision} scene={scene} onReflection={onReflection}/>}
function Theatre({scene,onReflection}){
 const [index,setIndex]=useState(0),[prediction,setPrediction]=useState(''),[speaking,setSpeaking]=useState(false);const utterance=useRef(null),panel=useRef(null);const f=scene.frames[index];
 const stop=()=>{if(utterance.current){utterance.current.onend=null;utterance.current.onerror=null;window.speechSynthesis?.cancel();utterance.current=null;}setSpeaking(false)};
 useEffect(()=>()=>{if(utterance.current){utterance.current.onend=null;utterance.current.onerror=null;window.speechSynthesis?.cancel();}},[]);
 useLayoutEffect(()=>{if(window.matchMedia('(prefers-reduced-motion: reduce)').matches)return;const ctx=gsap.context(()=>gsap.fromTo(panel.current,{opacity:.6,y:4},{opacity:1,y:0,duration:.2}),panel);return()=>ctx.revert()},[index]);
 function speak(){stop();if(!window.speechSynthesis||!window.SpeechSynthesisUtterance)return;const u=new SpeechSynthesisUtterance(f.narration);u.lang='en-IN';u.rate=.9;utterance.current=u;u.onend=u.onerror=()=>{if(utterance.current===u){utterance.current=null;setSpeaking(false)}};setSpeaking(true);window.speechSynthesis.speak(u)}
 function go(n){stop();setPrediction('');setIndex(n)}
 function next(){const n=advance(scene,index,prediction);if(n===index)return;if(f.kind==='predict')onReflection?.({scene_id:scene.id,frame:index,text:prediction,kind:'ungraded_reflection'});go(n)}
 return <section className="bc-byte" aria-label="Captain Byte teaching theatre"><header><small>BOUNTYCODE / CAPTAIN BYTE</small><h2>{scene.title}</h2><span>Scene {index+1} / {scene.frames.length}</span></header><div className="bc-byte-stage"><pre aria-label="Worked example">{scene.code.split('\n').map((line,i)=><span key={i} className={f.lines.includes(i+1)?'active':''}><i>{i+1}</i>{line}{'\n'}</span>)}</pre><div ref={panel}><small>{f.kind.toUpperCase()}</small><p aria-live="polite">{f.narration}</p>{f.kind==='predict'&&<label>{f.prompt}<textarea maxLength={2000} value={prediction} onChange={e=>setPrediction(e.target.value)}/></label>}{f.kind==='reveal'&&<output>{f.output}</output>}<button onClick={speaking?stop:speak} disabled={typeof window==='undefined'||!window.speechSynthesis}>{speaking?'Stop narration':'Listen to Byte'}</button></div></div><footer><button disabled={!index} onClick={()=>go(index-1)}>Previous</button><button onClick={()=>go(0)}>Replay</button><button disabled={index===scene.frames.length-1||(f.kind==='predict'&&!prediction.trim())} onClick={next}>Next scene</button></footer><small>Teaching only · No mastery or assessment credit</small></section>
}
