import {useEffect,useState} from "react";

export const SCENE_SPEEDS=[0.5,1,1.5,2] as const;
export const DEFAULT_SCENE_SPEED=1.5;

/** One discrete clock for immutable teaching or observed-event replays. No progression or evidence writes.
 * Callers reset on semantic sequence changes, never reuse a cursor for new content.
 */
export function useScenePlayback(length:number,speed:number,enabled=true,initialPosition=0){
 const [position,setPosition]=useState(()=>Number.isSafeInteger(initialPosition)?Math.max(0,Math.min(Math.max(0,length-1),initialPosition)):0);
 const [playing,setPlaying]=useState(false);
 const last=Math.max(0,length-1);
 const index=Math.min(position,last);
 useEffect(()=>{
  const stopWhenHidden=()=>{if(document.hidden)setPlaying(false);};
  document.addEventListener("visibilitychange",stopWhenHidden);
  return()=>document.removeEventListener("visibilitychange",stopWhenHidden);
 },[]);
 useEffect(()=>{
  if(!playing)return;
  if(!enabled||index>=last||document.hidden){setPlaying(false);return;}
  const timer=setTimeout(()=>setPosition(i=>Math.min(i+1,last)),1200/speed);
  return()=>clearTimeout(timer);
 },[enabled,playing,index,last,speed]);
 const seek=(next:number)=>{setPlaying(false);setPosition(Math.max(0,Math.min(last,next)));};
 const toggle=()=>{
  if(!enabled||length<2||document.hidden)return;
  if(playing){setPlaying(false);return;}
  if(index===last)setPosition(0);
  setPlaying(true);
 };
 return {index,playing,seek,toggle,reset:()=>seek(0)};
}
