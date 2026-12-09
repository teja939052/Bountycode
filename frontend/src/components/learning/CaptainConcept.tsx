import {useEffect,useMemo,useRef,useState} from "react";
import {Volume2,Play,Pause,RotateCcw,ChevronLeft,ChevronRight} from "lucide-react";

/** Narrates authored teaching text, not AI-generated grading material. */
function Bytekin({speaking}:{speaking:boolean}){return <svg viewBox="0 0 100 100" width="64" height="64" aria-hidden="true" className="shrink-0"><path d="M24 45Q2 30 9 7Q31 11 39 34M76 45Q98 30 91 7Q69 11 61 34" fill="#146b43" stroke="#17231c" strokeWidth="2"/><path d="M23 32L15 16L32 32M77 32L85 16L68 32" fill="#a9c8ae"/><path d="M35 31Q24 12 35 8L48 23Q45 4 57 2L64 24Q78 10 84 23L68 36" fill="#dcefe0" stroke="#17231c" strokeWidth="2"/><ellipse cx="50" cy="83" rx="24" ry="16" fill="#146b43"/><ellipse cx="50" cy="53" rx="39" ry="33" fill="#146b43" stroke="#17231c" strokeWidth="2"/><path d="M50 46Q30 30 20 49Q10 72 34 80Q50 89 66 80Q90 72 80 49Q70 30 50 46" fill="#f1f7f2"/><ellipse cx="34" cy="56" rx="6" ry="9" fill="#17231c"/><ellipse cx="66" cy="56" rx="6" ry="9" fill="#17231c"/><circle cx="32" cy="53" r="2" fill="white"/><circle cx="64" cy="53" r="2" fill="white"/><ellipse cx="23" cy="68" rx="5" ry="3" fill="#a9c8ae"/><ellipse cx="77" cy="68" rx="5" ry="3" fill="#a9c8ae"/><path d="M46 65H54L50 69Z" fill="#17231c"/>{speaking?<ellipse cx="50" cy="75" rx="5" ry="4" fill="#17231c"/>:<path d="M43 73Q50 81 57 73" fill="none" stroke="#17231c" strokeWidth="2" strokeLinecap="round"/>}</svg>}

export default function CaptainConcept({title,content}:{title:string;content:string}){
 const beats=useMemo(()=>content.split(/\n\s*\n/).map(s=>s.trim()).filter(Boolean),[content]);
 const [index,setIndex]=useState(0),[playing,setPlaying]=useState(false),[voice,setVoice]=useState(false),[speaking,setSpeaking]=useState(false),[error,setError]=useState(""),[speed,setSpeed]=useState(2);
 const [voices,setVoices]=useState<SpeechSynthesisVoice[]>([]);
 const utterance=useRef<SpeechSynthesisUtterance|null>(null);
 const supported=typeof window!=="undefined"&&"speechSynthesis" in window&&"SpeechSynthesisUtterance" in window;
 const beat=beats[Math.min(index,Math.max(0,beats.length-1))]??"";
 const last=index>=beats.length-1;
 const localVoice=voices.find(v=>v.localService&&v.lang.toLowerCase()==="en-in")??voices.find(v=>v.localService&&v.lang.toLowerCase().startsWith("en"));
 useEffect(()=>{if(!supported)return;const synth=window.speechSynthesis;const sync=()=>setVoices(synth.getVoices().filter(v=>v.localService));sync();synth.addEventListener("voiceschanged",sync);return()=>synth.removeEventListener("voiceschanged",sync)},[supported]);
 useEffect(()=>{setIndex(0);setPlaying(false);setError("");},[title,content]);
 useEffect(()=>{
  if(!playing||!beat)return;
  let active=true, timer:ReturnType<typeof setTimeout>|undefined;
  const advance=()=>{if(!active)return;active=false;setSpeaking(false);if(last)setPlaying(false);else setIndex(i=>i+1)};
  const readingTime=Math.max(2500,beat.trim().split(/\s+/).length*420/speed);
  if(voice&&supported&&localVoice){
   const u=new SpeechSynthesisUtterance(beat);u.voice=localVoice;u.lang=localVoice.lang;u.rate=Math.min(2,speed);utterance.current=u;
   u.onstart=()=>{if(active)setSpeaking(true)};
   u.onend=advance;
   u.onerror=()=>{if(active){setSpeaking(false);setError("Local voice could not play. Continuing with captions.");if(timer)clearTimeout(timer);timer=setTimeout(advance,readingTime)}};
   timer=setTimeout(()=>{if(active){setPlaying(false);setVoice(false);setError("Narration paused because local speech did not finish. Resume with captions.");}},Math.max(15000,readingTime*3));
   try{window.speechSynthesis.speak(u)}catch{setError("Local voice unavailable. Continuing with captions.");if(timer)clearTimeout(timer);timer=setTimeout(advance,readingTime)}
  }else timer=setTimeout(advance,readingTime);
  return()=>{active=false;if(timer)clearTimeout(timer);if(utterance.current&&supported){const u=utterance.current;utterance.current=null;u.onend=null;u.onerror=null;window.speechSynthesis.cancel();}setSpeaking(false)};
 },[playing,beat,last,voice,supported,localVoice,speed]);
 function jump(i:number){setPlaying(false);setIndex(Math.min(Math.max(0,i),Math.max(0,beats.length-1)));}
 if(!beats.length)return null;
 return <section className="mb-4 rounded-lg border border-[#d7e5dc] bg-[#ffffff] p-3 text-[#17231c] sm:p-4">
  <header className="flex items-center gap-3"><Bytekin speaking={speaking}/><div className="min-w-0 flex-1"><h3 className="font-semibold">DOOM · Your guide</h3><p className="text-xs text-[#52675a]">Connect & understand · {index+1} / {beats.length}</p></div><button type="button" aria-label={playing?"Pause explanation":"Play explanation"} className="flex items-center gap-1 rounded border border-[#17231c] bg-[#dcefe0] px-3 py-2 text-sm font-semibold" onClick={()=>{setPlaying(p=>!p)}}>{playing?<Pause size={15}/>:<Play size={15}/>} {playing?"Pause":"Play"}</button></header>
  <div className="mt-3 flex gap-1" role="progressbar" aria-label="Narration section" aria-valuemin={1} aria-valuemax={beats.length} aria-valuenow={index+1}>{beats.map((_,i)=><button key={i} type="button" aria-label={"Go to explanation "+(i+1)} aria-current={i===index?"step":undefined} onClick={()=>jump(i)} className={`min-h-[28px] flex-1 rounded-md text-xs ${i===index?"bg-[#146b43] text-white":i<index?"bg-[#dcefe0] text-[#146b43]":"bg-[#f3f7f4] text-[#52675a]"}`}>{i+1}</button>)}</div>
  <div className="mt-4 border-l-4 border-[#146b43] pl-3"><p className="whitespace-pre-wrap text-sm leading-7" aria-live={playing?"off":"polite"}>{beat}</p></div>
  <div className="mt-4 flex flex-wrap items-center gap-2"><button type="button" aria-label="Previous explanation section" disabled={index===0} onClick={()=>jump(index-1)} className="rounded border p-2 disabled:opacity-40"><ChevronLeft size={16}/></button><button type="button" aria-label="Next explanation section" disabled={last} onClick={()=>jump(index+1)} className="rounded border p-2 disabled:opacity-40"><ChevronRight size={16}/></button><button type="button" aria-label="Restart explanation" onClick={()=>jump(0)} className="rounded border p-2"><RotateCcw size={16}/></button><label className="flex items-center gap-1 text-xs">Speed<select aria-label="Explanation speed" className="rounded border bg-white p-2" value={speed} onChange={e=>setSpeed(Number(e.target.value))}>{[0.75,1,1.5,2].map(n=><option key={n} value={n}>{n}×</option>)}</select></label>{localVoice&&<label className="ml-auto flex items-center gap-2 text-xs"><Volume2 size={15}/><input type="checkbox" checked={voice} onChange={e=>setVoice(e.target.checked)}/>Local voice</label>}</div>
  {!localVoice&&<p className="mt-2 text-xs text-[#52675a]">Captions available. Offline English speech depends on your device.</p>}
  {beats.length>1&&<details className="mt-3 text-sm"><summary className="cursor-pointer">Read full explanation</summary><p className="mt-2 whitespace-pre-wrap leading-7">{content}</p></details>}
  {error&&<p role="status" className="mt-2 text-xs">{error}</p>}
 </section>
}
