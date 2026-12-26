import {useEffect,useRef,useState} from "react";
import {pickVoice,createSpeechOwner,narrationRate} from "../../utils/cresnelVoice.mjs";
const KEY="bountycode.cresnel.localVoice.v1";
let shared:ReturnType<typeof createSpeechOwner>|null=null;
const supported=()=>typeof window!=="undefined"&&"speechSynthesis" in window&&"SpeechSynthesisUtterance" in window;
const stored=()=>{try{return window.localStorage.getItem(KEY)||""}catch{return ""}};
function controller(){return shared??(shared=createSpeechOwner(window.speechSynthesis))}
export function useCresnelVoice(){
 const [voices,setVoices]=useState<SpeechSynthesisVoice[]>([]);
 const [preferred,setPreferred]=useState(stored);
 const owner=useRef({});
 const enabled=supported();
 useEffect(()=>{
  if(!enabled)return;
  const sync=()=>setVoices(window.speechSynthesis.getVoices().filter(v=>v.localService&&/^en(?:-|$)/i.test(v.lang)));
  const update=()=>setPreferred(stored());
  sync();window.speechSynthesis.addEventListener("voiceschanged",sync);window.addEventListener("bc-cresnel-voice",update);window.addEventListener("storage",update);
  return()=>{window.speechSynthesis.removeEventListener("voiceschanged",sync);window.removeEventListener("bc-cresnel-voice",update);window.removeEventListener("storage",update);shared?.stop(owner.current)};
 },[enabled]);
 const localVoice=pickVoice(voices,preferred);
 function select(uri:string){setPreferred(uri);try{window.localStorage.setItem(KEY,uri);window.dispatchEvent(new Event("bc-cresnel-voice"))}catch{}}
 function speak(text:string,speed:number,events:{onStart?:()=>void;onEnd:()=>void;onError:()=>void;onInterrupted:()=>void}){
  if(!enabled||!localVoice)return false;
  const u=new SpeechSynthesisUtterance(text) as SpeechSynthesisUtterance & {__interrupted?:()=>void};
  u.voice=localVoice;u.lang=localVoice.lang;u.rate=narrationRate(speed);u.pitch=1;
  u.onstart=()=>{if(controller().owns(owner.current,u))events.onStart?.()};
  u.onend=()=>{if(controller().finish(owner.current,u))events.onEnd()};
  u.onerror=()=>{if(controller().finish(owner.current,u))events.onError()};
  u.__interrupted=events.onInterrupted;
  try{controller().start(owner.current,u);return true}catch{return false}
 }
 return {voices,localVoice,preferred,select,speak,stop:()=>shared?.stop(owner.current)};
}
export function CresnelVoiceSelect({profile}:{profile:ReturnType<typeof useCresnelVoice>}){
 if(!profile.voices.length)return <small className="text-xs">No local English voice found. Captions remain available.</small>;
 return <label className="flex flex-wrap items-center gap-2 text-xs">Cresnel voice
  <select aria-label="Cresnel local voice" className="max-w-full rounded border bg-white p-2 text-[#21382b]" value={profile.localVoice?.voiceURI??""} onChange={e=>profile.select(e.target.value)}>
   {profile.voices.map(v=><option key={v.voiceURI} value={v.voiceURI}>{v.name} · {v.lang}</option>)}
  </select>
 </label>;
}
