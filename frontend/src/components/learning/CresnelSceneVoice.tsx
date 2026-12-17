import {useEffect,useState} from "react";
import {useCresnelVoice,CresnelVoiceSelect} from "./useCresnelVoice";
export default function CresnelSceneVoice({text}:{text:string}){
 const profile=useCresnelVoice(),[speaking,setSpeaking]=useState(false),[note,setNote]=useState("");
 const [speed,setSpeed]=useState(1);
 useEffect(()=>{setSpeaking(false);setNote("");return()=>profile.stop()},[text,profile.localVoice]);
 function play(){
  if(speaking){profile.stop();setSpeaking(false);return;}
  setNote("");
  const finish=()=>setSpeaking(false);
  const ok=profile.speak(text,speed,{onStart:()=>setSpeaking(true),onEnd:finish,onError:()=>{finish();setNote("Local speech unavailable. Read the caption instead.")},onInterrupted:finish});
  setSpeaking(ok);
  if(!ok)setNote("Local speech unavailable. Read the caption instead.");
 }
 return <div className="cresnel-scene-voice">
  {profile.localVoice&&<div className="cresnel-voice-actions"><button type="button" disabled={!text.trim()} onClick={play}>{speaking?"Stop narration":"Listen to this step"}</button>
   <label>Voice pace <select value={speed} onChange={e=>{profile.stop();setSpeaking(false);setSpeed(Number(e.target.value))}}><option value={.8}>Gentle</option><option value={1}>Natural</option><option value={1.25}>Faster</option></select></label></div>}
  <CresnelVoiceSelect profile={profile}/>
  {note&&<p role="status">{note}</p>}
 </div>;
}
