import {useEffect,useRef,useState} from "react";
import {Volume2,Square} from "lucide-react";

/** Narrates authored teaching text, not AI-generated grading material. */
function Bytekin({speaking}:{speaking:boolean}){return <svg viewBox="0 0 100 100" width="64" height="64" aria-hidden="true" className="shrink-0"><path d="M24 45Q2 30 9 7Q31 11 39 34M76 45Q98 30 91 7Q69 11 61 34" fill="#2846c7" stroke="#20263d" strokeWidth="2"/><path d="M23 32L15 16L32 32M77 32L85 16L68 32" fill="#ff9d83"/><path d="M35 31Q24 12 35 8L48 23Q45 4 57 2L64 24Q78 10 84 23L68 36" fill="#ffc83d" stroke="#20263d" strokeWidth="2"/><ellipse cx="50" cy="83" rx="24" ry="16" fill="#2846c7"/><ellipse cx="50" cy="53" rx="39" ry="33" fill="#2846c7" stroke="#20263d" strokeWidth="2"/><path d="M50 46Q30 30 20 49Q10 72 34 80Q50 89 66 80Q90 72 80 49Q70 30 50 46" fill="#fff3d4"/><ellipse cx="34" cy="56" rx="6" ry="9" fill="#20263d"/><ellipse cx="66" cy="56" rx="6" ry="9" fill="#20263d"/><circle cx="32" cy="53" r="2" fill="white"/><circle cx="64" cy="53" r="2" fill="white"/><ellipse cx="23" cy="68" rx="5" ry="3" fill="#ff9d83"/><ellipse cx="77" cy="68" rx="5" ry="3" fill="#ff9d83"/><path d="M46 65H54L50 69Z" fill="#20263d"/>{speaking?<ellipse cx="50" cy="75" rx="5" ry="4" fill="#20263d"/>:<path d="M43 73Q50 81 57 73" fill="none" stroke="#20263d" strokeWidth="2" strokeLinecap="round"/>}</svg>}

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
 return <section className="mb-5 rounded-lg border border-[#b9c1d4] bg-[#fffdf5] p-4 text-[#20263d]">
  <header className="flex items-center gap-3"><Bytekin speaking={speaking}/><div className="flex-1"><h3 className="font-semibold">Captain Byte</h3><p className="text-xs opacity-70">Connect & understand · about {seconds} seconds</p></div>{supported&&<button type="button" className="flex items-center gap-1 rounded-lg border px-3 py-2 text-xs" onClick={speaking?stop:play}>{speaking?<Square size={14}/>:<Volume2 size={14}/>} {speaking?"Stop":"Listen"}</button>}</header>
  <p className="mt-4 whitespace-pre-wrap text-sm leading-7">{content}</p>
  {error&&<p role="status" className="mt-2 text-xs">{error}</p>}
 </section>
}
