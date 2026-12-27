import {useEffect,useRef,useState} from "react";
import {useCresnelVoice,CresnelVoiceSelect} from "./useCresnelVoice";
export default function CresnelSceneVoice({text,onSpeakingChange}:{text:string;onSpeakingChange?:(active:boolean)=>void}){
 const profile=useCresnelVoice(),[speaking,setSpeaking]=useState(false),[note,setNote]=useState("");
 const [speed,setSpeed]=useState(1), timer=useRef<ReturnType<typeof setTimeout>|null>(null);
 function clearTimer(){if(timer.current!==null){clearTimeout(timer.current);timer.current=null}}
 function update(active:boolean){setSpeaking(active);onSpeakingChange?.(active)}
 function stop(){clearTimer();profile.stop();update(false)}
 useEffect(()=>{setSpeaking(false);setNote("");onSpeakingChange?.(false);return()=>{clearTimer();profile.stop();onSpeakingChange?.(false)}},[text,profile.localVoice]);
 function play(){
  if(speaking){stop();return;}
  setNote("");
  const finish=()=>{clearTimer();update(false)};
  const fallback=()=>{finish();setNote("Local speech unavailable. Read the caption instead.")};
  const ok=profile.speak(text,speed,{onStart:()=>update(true),onEnd:finish,onError:fallback,onInterrupted:finish});
  if(ok){update(true);timer.current=setTimeout(()=>{stop();setNote("Narration stopped because local speech did not finish. Captions remain available.")},Math.max(15000,Math.ceil(text.length/10)*1000))}
  else fallback();
 }
 return <div className="cresnel-scene-voice">
  {profile.localVoice&&<div className="cresnel-voice-actions"><button type="button" disabled={!text.trim()} onClick={play}>{speaking?"Stop narration":"Listen to this step"}</button>
   <label>Voice pace <select value={speed} onChange={e=>{stop();setSpeed(Number(e.target.value))}}><option value={.8}>Gentle</option><option value={1}>Natural</option><option value={1.25}>Faster</option></select></label></div>}
  <CresnelVoiceSelect profile={profile}/>
  {note&&<p role="status">{note}</p>}
 </div>;
}
