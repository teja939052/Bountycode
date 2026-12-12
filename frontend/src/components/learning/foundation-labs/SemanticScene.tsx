import {useEffect,useRef,useState,type ReactNode} from "react";
import {gsap} from "gsap";
import {Play,Pause,RotateCcw} from "lucide-react";
import type {Demo,Frame,Prediction} from "./contracts";
import {branchPath,lerp,numericValue,signedBar,trackIndex,valueAt} from "./sceneModel";
type Props={kind:NonNullable<Demo["quizScene"]>;before:Frame;after?:Frame;revealed:boolean;speed:number};
const ink="#153b29",green="#168047",muted="#567564",line="#bed9c5",soft="#edf6ef";
const progress=(p:number,a:number,b:number)=>Math.max(0,Math.min(1,(p-a)/(b-a)));
const shorten=(s:string,n=20)=>s.length>n?s.slice(0,n-1)+"…":s;
function Caption({x,y,children}:{x:number;y:number;children:ReactNode}){return <text x={x} y={y} textAnchor="middle" fill={muted} fontSize="12" fontWeight="600">{children}</text>}
function Token({x,y,value,opacity=1}:{x:number;y:number;value:string;opacity?:number}){return <g transform={"translate("+x+" "+y+")"} opacity={opacity}><rect x="-33" y="-17" width="66" height="34" rx="10" fill={green}/><text y="5" textAnchor="middle" fontSize="15" fontWeight="700" fill="white">{shorten(value,8)}</text></g>}
function Memory({before,after,q,p}:{before:Frame;after:Frame;q?:Prediction;p:number}){
 const slots=before.cells,space=560/Math.max(1,slots.length),pos=(label:string|undefined)=>{const i=slots.findIndex(c=>c.label===label);return i<0?320:40+space*(i+.5)};
 const destination=pos(q?.target),source=q?.source?pos(q.source):320,old=q?valueAt(before,q.target):undefined,fresh=q?valueAt(after,q.target):undefined;
 const flying=progress(p,.35,.82),read=progress(p,0,.28),write=p>=.82;
 const input=q?.source?valueAt(before,q.source):q?.operation==="write"?fresh:undefined;
 return <><Caption x={320} y={22}>READ → CALCULATE / COPY → WRITE</Caption>
 <rect x="210" y="40" width="220" height="65" rx="15" fill="white" stroke={line}/><text x="320" y="65" fill={ink} fontWeight="700" fontSize="15" textAnchor="middle">{q?.operation==="copy"?"COPY UNIT":"INSTRUCTION / ALU"}</text>
 <text x="320" y="88" fill={green} fontSize="14" textAnchor="middle">{q?shorten(p<.35?input??"read":fresh??"write",23):"Awaiting prediction"}</text>
 {slots.map((cell,i)=>{const x=40+space*(i+.5),active=!!q&&cell.label===q.target&&write,v=active?fresh??cell.value:cell.value,w=Math.min(142,space-14);return <g key={cell.label}><rect x={x-w/2} y="155" width={w} height="86" rx="12" fill={active?"#d8f0dd":"white"} stroke={active?green:line} strokeWidth={active?2:1}/><path d={"M "+(x-w/2)+" 168 L "+(x+w/2)+" 168"} stroke={line}/><Caption x={x} y={184}>{shorten(cell.label,16)}</Caption><text x={x} y="215" textAnchor="middle" fontWeight="800" fontSize="22" fill={ink}>{shorten(v,12)}</text></g>})}
 {q&&<><path d={"M "+source+" 155 Q "+source+" 112 320 105"} fill="none" stroke={line} strokeDasharray="5 5"/><path d={"M 320 105 Q "+destination+" 115 "+destination+" 155"} fill="none" stroke={green} strokeDasharray="5 5"/>
 {q.source&&p>0&&p<.35&&<Token x={lerp(source,320,read)} y={lerp(146,110,read)} value={input??"value"}/>}
 {p>=.35&&p<.82&&<Token x={lerp(320,destination,flying)} y={lerp(108,184,flying)} value={fresh??"value"}/>}
 {write&&<Caption x={320} y={267}>{q.target}: {old??"empty"} → {fresh??"unchanged"}</Caption>}</>}
 </>;
}
function Gate({before,after,q,p}:{before:Frame;after:Frame;q?:Prediction;p:number}){
 const path=branchPath(after,q),choice=path==="body"?0:path==="alternate"?1:path==="stop"||path==="continue"?2:-1;
 const active=p>=.25&&choice>=0,x=choice===0?150:choice===1?490:320;
 const route=choice===2?"M320 138 L320 193":choice===0?"M292 110 H150 V192":"M348 110 H490 V192";
 return <><Caption x={320} y={24}>CONTROL FLOW · CHECK BEFORE ACTING</Caption>
 <rect x="238" y="38" width="164" height="44" rx="10" stroke={line} fill="white"/><text x="320" y="65" textAnchor="middle" fill={ink} fontWeight="700" fontSize="14">{shorten(before.cells.slice(0,2).map(c=>c.label+"="+c.value).join(" · "),29)}</text>
 <path d="M320 82 L348 110 L320 138 L292 110 Z" fill={soft} stroke={green} strokeWidth="2"/><text x="320" y="114" textAnchor="middle" fontSize="12" fill={ink}>?</text>
 <path d="M292 110 H150 V192 M348 110 H490 V192 M320 138 V192" fill="none" stroke={line} strokeWidth="3" strokeDasharray="5 5"/>
 {active&&<path d={route} fill="none" stroke={green} strokeWidth="4" pathLength="1" strokeDasharray="1" strokeDashoffset={1-progress(p,.25,.8)} strokeLinecap="round"/>}
 {[["Run body",150,0],[path==="continue"?"Continue":"Exit loop",320,2],["Skip / else",490,1]].map(([label,cx,k])=><g key={String(k)}><rect x={Number(cx)-65} y="194" width="130" height="43" rx="10" fill={active&&choice===k?"#d8f0dd":"white"} stroke={active&&choice===k?green:line}/><text x={Number(cx)} y="220" textAnchor="middle" fill={ink} fontSize="13" fontWeight="700">{label}</text></g>)}
 {active&&p<.85&&<Token x={lerp(320,x,progress(p,.42,.82))} y={lerp(111,190,progress(p,.25,.82))} value="flow"/>}
 <Caption x={320} y={266}>{p>=.85&&choice>=0?choice===0?"Condition allows the action":choice===1?"Other path / body skipped":path==="continue"?"Continue after the selected branch":"Condition failed: no further iteration":"Which path will execute?"}</Caption></>;
}
function Track({before,after,q,p}:{before:Frame;after:Frame;q?:Prediction;p:number}){
 const items=before.cells.filter(c=>/^\[\d+\]$/.test(c.label)),n=items.length,space=560/Math.max(1,n),current=trackIndex(q);
 const oldIndex=items.reduce((last,c,i)=>c.value.includes("✓")?i:last,-1),from=oldIndex<0?40:40+space*(oldIndex+.5),to=current<0?600:40+space*(current+.5),x=lerp(from,to,progress(p,0,.65)),done=p>=.72;
 const summary=after.cells.filter(c=>!/^\[\d+\]$/.test(c.label));
 return <><Caption x={320} y={24}>ITERATION TRACK · ONE ITEM AT A TIME</Caption>
 <path d="M40 84 H600" stroke={line} strokeWidth="4" strokeLinecap="round"/>
 {q&&<g transform={"translate("+x+" 84)"}><circle r="12" fill={green}/><path d="M-6 15 L6 15 L0 24Z" fill={green}/></g>}
 {items.map((c,i)=>{const cx=40+space*(i+.5),v=done?valueAt(after,c.label)??c.value:c.value,visited=v.includes("✓"),w=Math.min(86,space-10);return <g key={c.label}><rect x={cx-w/2} y="117" width={w} height="70" rx="10" fill={visited?"#d8f0dd":"white"} stroke={done&&current===i?green:line} strokeWidth={done&&current===i?2:1}/><Caption x={cx} y={136}>{c.label}</Caption><text x={cx} y="165" textAnchor="middle" fill={ink} fontSize="17" fontWeight="700">{shorten(v,10)}</text></g>})}
 {n===0&&<Caption x={320} y={156}>Empty input — no index to visit</Caption>}
 {q?.operation==="stop"&&done&&<g><rect x="540" y="47" width="75" height="29" rx="8" fill={green}/><text x="577" y="66" textAnchor="middle" fill="white" fontWeight="700" fontSize="12">STOP</text></g>}
 <rect x="60" y="211" width="520" height="43" rx="10" fill="white" stroke={line}/><text x="320" y="237" textAnchor="middle" fill={ink} fontSize="14" fontWeight="700">{shorten((done?summary:before.cells.filter(c=>!/^\[\d+\]$/.test(c.label))).map(c=>c.label+": "+c.value).join(" · "),66)}</text></>;
}
function Total({before,after,q,p}:{before:Frame;after:Frame;q?:Prediction;p:number}){
 const label=q?.target??before.cells.at(-1)?.label??"Total",old=numericValue(valueAt(before,label)),next=numericValue(valueAt(after,label));
 const valid=old!==null&&next!==null,scale=Math.max(1,Math.abs(old??0),Math.abs(next??0)),t=progress(p,.25,.85),bar=signedBar(lerp(old??0,next??0,t),scale),source=q?valueAt(before,q.source??label):undefined;
 return <><Caption x={320} y={22}>RUNNING STATE · KEEP THE PREVIOUS VALUE</Caption>
 <rect x="105" y="36" width="180" height="58" rx="12" fill="white" stroke={line}/><Caption x={195} y={54}>Previous {label}</Caption><text x="195" y="79" textAnchor="middle" fill={ink} fontWeight="800" fontSize="22">{valueAt(before,label)??"—"}</text>
 <rect x="355" y="36" width="180" height="58" rx="12" fill="white" stroke={line}/><Caption x={445} y={54}>Current input / test</Caption><text x="445" y="79" textAnchor="middle" fill={ink} fontWeight="800" fontSize="18">{shorten(source??"next action",17)}</text>
 {valid&&<><line x1="110" y1="150" x2="530" y2="150" stroke={line} strokeWidth="26" strokeLinecap="round"/><rect x={bar.x} y="137" width={bar.width} height="26" rx="5" fill={green}/><line x1="320" y1="121" x2="320" y2="176" stroke={ink} strokeWidth="1.5"/><Caption x={110} y={190}>{-scale}</Caption><Caption x={320} y={190}>0</Caption><Caption x={530} y={190}>{scale}</Caption></>}
 {q&&p>0&&p<.82&&<Token x={lerp(445,320,t)} y={lerp(95,213,t)} value={q.operation==="skip"?"keep":q.operation==="stop"?"stop":"update"}/>}
 <rect x="220" y="209" width="200" height="45" rx="12" fill={p>=.85?"#d8f0dd":"white"} stroke={line}/><text x="320" y="237" textAnchor="middle" fontSize="18" fontWeight="800" fill={ink}>{label}: {p>=.85?valueAt(after,label)??"—":valueAt(before,label)??"—"}</text>
 </>;
}
export default function SemanticScene({kind,before,after,revealed,speed}:Props){
 const [p,setP]=useState(0),[playing,setPlaying]=useState(false),timeline=useRef<gsap.core.Timeline|null>(null);
 useEffect(()=>{
  setP(0);setPlaying(false);if(!revealed||!after)return;
  if(window.matchMedia?.("(prefers-reduced-motion: reduce)").matches){setP(1);return}
  const cursor={p:0};const tl=gsap.timeline({paused:true,onUpdate:()=>setP(cursor.p),onComplete:()=>setPlaying(false)});
  tl.to(cursor,{p:1,duration:2.2,ease:"none"});timeline.current=tl;tl.timeScale(speed);setPlaying(true);tl.play();
  return()=>{tl.kill();timeline.current=null};
 },[before,after,revealed]);
 useEffect(()=>{timeline.current?.timeScale(speed)},[speed]);
 const q=revealed?after?.prediction:undefined,actual=revealed&&after?after:before,phase=revealed?p:0;
 const replay=()=>{const tl=timeline.current;if(tl){setPlaying(true);tl.restart()}else setP(1)};
 return <section className="bc-aq-semantic" aria-label="Concept animation">
 <svg viewBox="0 0 640 280" role="img" aria-label={kind==="memory"?"Named integer memory slots":kind==="gate"?"Program control flow":kind==="track"?"Sequence of inspected items":"Running numeric state"}>{kind==="memory"?<Memory before={before} after={actual} q={q} p={phase}/>:kind==="gate"?<Gate before={before} after={actual} q={q} p={phase}/>:kind==="track"?<Track before={before} after={actual} q={q} p={phase}/>:<Total before={before} after={actual} q={q} p={phase}/>}</svg>
 {revealed&&<div className="bc-aq-playback"><button type="button" className="bc-aq-quiet" onClick={()=>{const tl=timeline.current;if(!tl)return;if(playing){tl.pause();setPlaying(false)}else{if(tl.progress()>=1)tl.restart();else tl.play();setPlaying(true)}}}>{playing?<Pause size={15}/>:<Play size={15}/>} {playing?"Pause":"Play"}</button><button type="button" className="bc-aq-quiet" onClick={replay}><RotateCcw size={15}/> Replay animation</button><label>Execution timeline<input aria-label="Execution timeline" type="range" min="0" max="100" value={Math.round(p*100)} onChange={e=>{const v=Number(e.target.value)/100;timeline.current?.pause().progress(v);setP(v);setPlaying(false)}}/></label></div>}
 <p className="sr-only">{(phase>=.85?actual:before).cells.map(c=>c.label+": "+c.value).join("; ")}</p>
 </section>
}
