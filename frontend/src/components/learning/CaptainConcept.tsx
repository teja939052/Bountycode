import {useEffect,useRef,useState} from "react";
import {Bot,Volume2,Square} from "lucide-react";

/** Narrates authored teaching text, not AI-generated grading material. */
export default function CaptainConcept({title,content}:{title:string;content:string}){
 const utterance=useRef<SpeechSynthesisUtterance|null>(null);
 const [speaking,setSpeaking]=useState(false);
 const [error,setError]=useState("");
 const supported=typeof window!=="undefined"&&"speechSynthesis" in window&&"SpeechSynthesisUtterance" in window;
 const words=content.trim().split(/\s+/).filter(Boolean).length;
 const seconds=Math.max(5,Math.round(words/128*60));
 function stop(){if(utterance.current&&supported)window.speechSynthesis.cancel();utterance.current=null;setSpeaking(false)}
 useEffect(()=>()=>{if(utterance.current&&supported)window.speechSynthesis.cancel();utterance.current=null},[supported,title,content]);
 function play(){
  if(!supported)return;
  stop();setError("");
  // Only one spoken explanation should play at a time.
  window.speechSynthesis.cancel();
  const u=new SpeechSynthesisUtterance(content);u.lang="en-IN";u.rate=.95;utterance.current=u;
  u.onend=()=>{if(utterance.current===u){utterance.current=null;setSpeaking(false)}};
  u.onerror=()=>{if(utterance.current===u){utterance.current=null;setSpeaking(false);setError("Voice unavailable. Read the explanation below.")}};
  setSpeaking(true);window.speechSynthesis.speak(u);
 }
 return <section className="mb-5 rounded-2xl border border-emerald-600/20 bg-emerald-500/5 p-4">
  <header className="flex items-center gap-3"><div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-emerald-800 text-white"><Bot size={26}/></div><div className="flex-1"><h3 className="font-semibold">Captain Byte</h3><p className="text-xs opacity-70">Concept introduction · about {seconds} seconds</p></div>{supported&&<button type="button" className="flex items-center gap-1 rounded-lg border px-3 py-2 text-xs" onClick={speaking?stop:play}>{speaking?<Square size={14}/>:<Volume2 size={14}/>} {speaking?"Stop":"Listen"}</button>}</header>
  <p className="mt-4 whitespace-pre-wrap text-sm leading-7">{content}</p>
  {error&&<p role="status" className="mt-2 text-xs">{error}</p>}
 </section>
}
