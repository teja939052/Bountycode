import {useState,useEffect} from "react";
import {motion,useReducedMotion} from "framer-motion";
import {lessons,type DemoState} from "./journeyDemoModel";

const scripts=[
 ["Think of a variable as a named place to keep a value. Let's follow two integers.","Watch the assignment carefully. The right side is evaluated first.","Now x changes, but y keeps its earlier integer value.","The computer reads y. That is why the output is 4."],
 ["A decision is a question with a true or false answer. Let's test the boundary.","62 meets the threshold. We follow the true path.","The other branch is skipped. No need to execute both."],
 ["Imagine collecting coins one at a time. The total remembers everything collected so far.","First iteration: add 1.","Second iteration: add 2 to the existing total, not to zero.","Third iteration: add 3. Notice the running sum.","The loop ends; the accumulator contains 6."],
 ["The index is an address within a sequence, not the value itself.","Index 1 means the second position. Watch the highlighted cell.","We read the value 3, not the index 1."],
 ["Sorted data lets us make a useful decision at the middle.","7 is too small. Everything to its left is also too small.","Discard those positions. Keep the interval 3 to 4.","The new middle is 9. We found the target at index 3."]
];
const mistakes=["Reassigning one integer variable does not update another variable that received its earlier value.","Greater than and greater than or equal to are different at the boundary.","Resetting the accumulator inside the loop loses the previous sum.","Index 0 is the first position, not the second.","Binary search requires sorted data; do not discard a half of an unsorted array."];
export function CaptainByte({state,wrong,hint}:{state:DemoState;wrong:boolean;hint:boolean}){
 const lesson=lessons[state.lesson],reduced=useReducedMotion();
 const [detail,setDetail]=useState(false);
 useEffect(()=>setDetail(false),[state.lesson,state.stage,state.frame]);
 const message=state.stage===0?lesson.purpose+" "+scripts[state.lesson][0]:state.stage===1?scripts[state.lesson][state.frame]:state.stage===3?"Nicely reasoned! "+lesson.explanation:wrong?"Not quite. "+(hint?lesson.hint:mistakes[state.lesson]):"Your turn. Predict the result before checking it. You can ask for a hint.";
 return <aside className="jd-byte" aria-label="Captain Byte demo guide">
 <div className="jd-byte-head"><motion.svg viewBox="0 0 100 100" width="76" height="76" aria-hidden="true" animate={reduced?{}:{y:[0,-3,0]}} transition={{duration:2.8,repeat:Infinity}}><rect x="14" y="24" width="72" height="57" rx="24" fill="#dcefe3" stroke="#245b47" strokeWidth="3"/><path d="M50 24V13" stroke="#245b47" strokeWidth="4"/><circle cx="50" cy="10" r="5" fill="#d69c52"/><rect x="24" y="35" width="52" height="30" rx="12" fill="#183f32"/><circle cx="38" cy="49" r="4" fill="#d0f7d8"/><circle cx="62" cy="49" r="4" fill="#d0f7d8"/><path d="M43 72Q50 77 57 72" fill="none" stroke="#245b47" strokeWidth="2.5" strokeLinecap="round"/><path d="M14 48H7M86 48H93" stroke="#245b47" strokeWidth="5" strokeLinecap="round"/></motion.svg><div><strong>Captain Byte</strong><small>Demo teaching guide</small></div></div>
 <motion.p key={message} aria-live="polite" initial={reduced?false:{opacity:0,y:5}} animate={{opacity:1,y:0}} className="jd-speech">{message}</motion.p>
 <button className="jd-secondary" onClick={()=>setDetail(v=>!v)} aria-expanded={detail}>{detail?"Hide common mistake":"Common mistake"}</button>
 {detail&&<p className="jd-note">{mistakes[state.lesson]}</p>}
 <small>Scripted guidance · no AI grading</small></aside>
}
export function ConceptVisual({state}:{state:DemoState}){
 const reduced=useReducedMotion(),l=lessons[state.lesson],f=l.frames[state.frame],n=state.frame;
 const [input,setInput]=useState(62);const [index,setIndex]=useState(1);const [count,setCount]=useState(3);const [target,setTarget]=useState(9);const [x,setX]=useState(4);const [copied,setCopied]=useState<number|null>(null);
 useEffect(()=>{setInput(62);setIndex(1);setCount(3);setTarget(9);setX(4);setCopied(null)},[state.lesson]);
 const tile=(value:string|number,label:string,active:boolean=false)=><motion.div key={label} layout={!reduced} animate={reduced?{}:{scale:active?1.04:1}} className={"jd-tile "+(active?"jd-active":"")}><small>{label}</small><b>{value}</b></motion.div>;
 if(state.stage!==1)return <div className="jd-visual"><div className="jd-visual-label">Experiment · change the inputs</div>
 {state.lesson===0?<><div className="jd-tiles">{tile(x,"x",true)}{tile(copied??"—","y")}</div><label>Change x: {x}<input type="range" min="0" max="12" value={x} onChange={e=>setX(+e.target.value)}/></label><button className="jd-secondary" onClick={()=>setCopied(x)}>Assign y = x</button><p>Change x after copying. Does y change?</p></>:state.lesson===1?<><label>Marks: {input}<input type="range" min="0" max="100" value={input} onChange={e=>setInput(+e.target.value)}/></label><div className="jd-tiles">{tile("Pass","marks ≥ 60",input>=60)}{tile("Retry","otherwise",input<60)}</div><p>Selected branch: {input>=60?"Pass":"Retry"}</p></>:state.lesson===2?<><label>Iterations: {count}<input type="range" min="1" max="7" value={count} onChange={e=>setCount(+e.target.value)}/></label><div className="jd-tiles">{Array.from({length:count},(_,i)=>tile(i+1,"add "+(i+1),true))}</div><p>Running total at the end: <strong>{count*(count+1)/2}</strong></p></>:state.lesson===3?<><div className="jd-tiles">{[8,3,5].map((v,i)=><button key={i} className={"jd-tile "+(index===i?"jd-active":"")} onClick={()=>setIndex(i)} aria-pressed={index===i}><small>index {i}</small><b>{v}</b></button>)}</div><p>a[{index}] = <strong>{[8,3,5][index]}</strong>. Select another index.</p></>:<><label>Find target<select value={target} onChange={e=>setTarget(+e.target.value)}>{[2,4,7,9,12].map(v=><option key={v}>{v}</option>)}</select></label><div className="jd-tiles">{[2,4,7,9,12].map((v,i)=>tile(v,"index "+i,i===2))}</div><p>First compare with 7. {target===7?"Found immediately.":target<7?"Keep the left half.":"Keep the right half."}</p></>}
 </div>;
 return <div className="jd-visual"><div className="jd-visual-label">Live trace · illustrated state</div>
 {state.lesson===4?<div className="jd-tiles">{[2,4,7,9,12].map((v,i)=><div key={i} className={"jd-tile "+(n>=2&&i<3?"jd-eliminated":(n===1&&i===2)||(n===3&&i===3)?"jd-active":"")}><small>{n===1&&i===2?"mid":n===3&&i===3?"found":"index "+i}</small><b>{v}</b></div>)}</div>:state.lesson===3?<div className="jd-tiles">{[8,3,5].map((v,i)=>tile(v,"index "+i,n>=1&&i===1))}</div>:state.lesson===1?<div className="jd-tiles">{tile("62","marks")}{tile("Pass","true branch",n>=1)}{tile("Retry","false branch")}</div>:state.lesson===2?<div className="jd-tiles">{[1,2,3].map((v,i)=>tile(v,"iteration "+v,n>i))}{tile(f.values.total??"0","total",true)}</div>:<div className="jd-tiles">{tile(f.values.x??"—","x",n===0||n===2)}{tile(f.values.y??"—","y",n===1||n===3)}</div>}
 <p>{f.note}</p>{f.output!==undefined&&<div className="jd-output">Output <strong>{f.output}</strong></div>}</div>
}
