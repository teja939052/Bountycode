import { useState } from "react";
import { motion, MotionConfig, useReducedMotion } from "framer-motion";
import { ArrowRight, RotateCcw, ChevronLeft, Play, Anchor } from "lucide-react";
import { MentorAvatar } from "../design-system/Mentor";
import "./LessonPreview.css";

const chapters = ["Watch", "Take control", "Predict", "Build", "Break", "Repair", "Try somewhere new", "Your log"];
const titles = ["Light the way home.", "You are the memory.", "A smaller signal arrives.", "Give Java your rule.", "Remove the rule. What breaks?", "Bring the best signal back.", "New waters. Same idea.", "The harbor is open."];
const briefs = [
  "Three buoys send signal strengths: 42, 97, and 61. Keep the strongest signal to guide the ship.",
  "For each incoming number, decide: keep the saved number or replace it?",
  "The saved number is 97. The next signal is 61. What should the lighthouse show?",
  "Choose the missing comparison. Then step through the numbers to see what your rule does.",
  "This version saves every number. Step through it and watch the last number erase the best one.",
  "Restore the comparison that keeps a smaller number from taking over.",
  "The ship needs the shallowest water reading now. Choose a rule for the smallest number.",
  "You have finished this local practice story. Here is what you actually tried."
];
const messages = [
  "I'm Captain Byte. Help me bring this ship home. Tap “Send next signal” and watch the saved number.",
  "A variable holds a value. Ours is called best. You decide when its value changes.",
  "Look carefully: new does not always mean better.",
  "The > sign means “is bigger than”. The < sign means “is smaller than”.",
  "It still runs, but the answer is wrong. Follow the numbers to find out why.",
  "We need a gate: only a bigger number gets through.",
  "We are looking for the smallest number this time. Does your comparison need to change?",
  "You practised comparing, saving, and fixing a value. Try again whenever you want."
];
type Rule = ">" | "<" | "always";
const signals = [42, 97, 61];
const depths = [18, 12, 21, 7, 15];

function Harbor({ best, incoming, tick, finished, wrong, reduced, values }: {best:number;incoming:number|null;tick:number;finished:boolean;wrong:boolean;reduced:boolean;values:number[]}) {
  return <div className="byte-harbor">
    <div className="byte-scene-label"><span>THE SIGNAL HARBOR</span><span>{finished ? "Route found" : "Help the ship reach shore"}</span></div>
    <svg viewBox="0 0 900 410" role="img" aria-label={`Harbor: lighthouse saved value ${best}. ${incoming === null ? "Waiting for a signal." : `Incoming value ${incoming}.`}`}>
      <defs>
        <linearGradient id="byteSky" x2="0" y2="1"><stop stopColor="#edf5ee"/><stop offset="1" stopColor="#f9f1d9"/></linearGradient>
        <linearGradient id="byteSea" x2="0" y2="1"><stop stopColor="#83c9bd"/><stop offset="1" stopColor="#4faaa4"/></linearGradient>
      </defs>
      <rect width="900" height="410" fill="url(#byteSky)"/>
      <circle cx="682" cy="84" r="42" fill="#f6ce73"/>
      <path d="M0 232L80 142 142 215 235 114 350 238 472 174 590 256H0Z" fill="#cadbc7"/>
      <path d="M0 258L125 209 259 259 370 197 515 275H0Z" fill="#aac9b8"/>
      <g fill="#fff" opacity=".75"><path d="M95 83q0-20 25-14 13-27 32-5 24-6 25 19Z"/><path d="M410 73q0-16 20-13 14-24 31-3 23-4 27 16Z"/></g>
      <rect y="277" width="900" height="133" fill="url(#byteSea)"/>
      {[302,336,371].map((y,i)=><motion.path key={y} d={`M-90 ${y}q45 -8 90 0t90 0t90 0t90 0t90 0t90 0t90 0t90 0t90 0t90 0t90 0`} stroke="#c4ece0" strokeWidth="2" fill="none" animate={reduced?{}:{x:[0,45,0]}} transition={{duration:5+i,repeat:Infinity,ease:"easeInOut"}}/>)}
      <path d="M608 293l35-57 120-11 48 59 89 25v29H594Z" fill="#749b7f"/>
      <path d="M645 281l22-131h61l22 131Z" fill="#fffaf0" stroke="#375c50" strokeWidth="3"/>
      <path d="M657 215h83l-5-28h-73Z" fill="#e78965"/>
      <rect x="662" y="123" width="70" height="33" rx="4" fill="#f5ce71" stroke="#375c50" strokeWidth="3"/>
      <path d="M650 122l47-32 47 32Z" fill="#375c50"/>
      <path d="M685 281v-27a12 12 0 0124 0v27" fill="#375c50"/>
      <motion.path d="M664 137L180 62v174Z" fill={wrong?"#e78b6b":"#ffe79c"} animate={{opacity:best?0.38:0.08}}/>
      <g transform="translate(608 35)"><rect width="164" height="45" rx="13" fill="#fffdf5" stroke={wrong?"#bf533c":"#375c50"} strokeWidth="2"/><text x="17" y="28" fill="#375c50" fontSize="15" fontFamily="monospace">best =</text><text x="102" y="29" fill={wrong?"#bf533c":"#234d42"} fontSize="25" fontWeight="bold">{best}</text></g>
      <motion.g animate={{x:finished?460:45,y:reduced?0:[0,-3,0]}} transition={{x:{duration:reduced?0:1.4},y:{duration:3,repeat:Infinity}}}>
        <path d="M115 300h123l-22 26h-82Z" fill="#a56f47" stroke="#4b5240" strokeWidth="3"/>
        <path d="M173 209v90" stroke="#4b5240" strokeWidth="4"/>
        <path d="M179 213l47 70h-47Z" fill="#fff9e9"/><path d="M166 228l-37 55h37Z" fill="#e9ac70"/>
        <path d="M173 209l30 9-30 9Z" fill="#dd7656"/>
      </motion.g>
      {values.map((n,i)=><g key={i} transform={`translate(${290+i*65} ${315+i%2*20})`}><path d="M-18 5h36l-6 9h-24Z" fill="#375c50"/><rect x="-17" y="-32" width="34" height="38" rx="8" fill="#fff4d6" stroke="#375c50" strokeWidth="2"/><text textAnchor="middle" y="-9" fill="#375c50" fontSize="15" fontWeight="bold">{n}</text></g>)}
      {incoming!==null&&<motion.g key={tick} initial={reduced?false:{x:360,y:310,opacity:0}} animate={{x:697,y:139,opacity:1}} transition={{duration:reduced?0:.65,ease:"easeInOut"}}><circle r="25" fill="#fff8d8" stroke="#a77524" strokeWidth="2"/><text y="6" textAnchor="middle" fill="#375c50" fontSize="18" fontWeight="bold">{incoming}</text></motion.g>}
    </svg>
    <div className="byte-scene-bottom"><span><i/> {wrong?"A smaller value replaced the best one":finished?"The ship can follow the signal":"Each signal is one number in the array"}</span><span>JAVA · COMPARING NUMBERS</span></div>
  </div>;
}

export default function LessonPreview() {
  const reduced = !!useReducedMotion();
  const [chapter,setChapter]=useState(0);
  const [cursor,setCursor]=useState(0);
  const [trace,setTrace]=useState<"read"|"compare"|"apply">("read");
  const [best,setBest]=useState(42);
  const [incoming,setIncoming]=useState<number|null>(null);
  const [tick,setTick]=useState(0);
  const [rule,setRule]=useState<Rule>(">");
  const [feedback,setFeedback]=useState("");
  const [wrong,setWrong]=useState(false);
  const [passed,setPassed]=useState(false);
  const [log,setLog]=useState<string[]>([]);
  const [tokens,setTokens]=useState<string[]>([]);
  const [mistakes,setMistakes]=useState(0);
  const [proof,setProof]=useState<string[]>([]);
  const values=chapter===6?depths:signals;
  const done=cursor>=values.length;
  function enter(next:number){
    setTrace("read");
    setChapter(next);setCursor(0);setBest(next===6?18:next===2?97:42);setIncoming(null);setFeedback("");setWrong(false);setPassed(false);setLog([]);setTokens([]);setRule(next===4?"always":">");
  }
  function note(text:string){setProof(p=>p.includes(text)?p:[...p,text]);}
  function respond(ok:boolean,yes:string,no:string){
    setWrong(!ok);setFeedback(ok?yes:no);if(!ok)setMistakes(n=>n+1);return ok;
  }
  function step(decision?:boolean){
    if(done)return;
    const value=values[cursor];
    if(chapter!==1 && trace==="read"){
      setIncoming(value);setTick(t=>t+1);setTrace("compare");
      setFeedback(`Read ${value}. The saved value is still ${best}. Next, compare them.`);
      return;
    }
    if(chapter!==1 && trace==="compare"){
      const save=cursor===0||rule==="always"||(rule===">"?value>best:value<best);
      setTrace("apply");
      setFeedback(cursor===0?`Use the first reading, ${value}, as our starting value.`:rule==="always"?"There is no comparison here. This broken rule saves every value.":`${value} ${rule} ${best} is ${save?"true":"false"}. Next: ${save?"save the incoming value":"skip the assignment and keep the saved value"}.`);
      return;
    }
    setTrace("read");
    const first=cursor===0;
    const expected=first||value>best;
    if(chapter===1&&decision!==expected){
      respond(false,"",`${value} ${value>best?"is bigger than":"is not bigger than"} ${best}. ${expected?"Save the incoming number.":"Keep the saved number."}`);return;
    }
    const replace=first||rule==="always"||(rule===">"?value>best:value<best);
    const updated=replace?value:best;
    setBest(updated);setIncoming(value);setTick(t=>t+1);setCursor(c=>c+1);
    setLog(l=>[...l,`${first?"Start":`${value} ${rule==="always"?"→":rule} ${best}`}: ${replace?"save":"keep"} ${updated}`]);
    setWrong(false);setFeedback(first?`Start with the first number: ${value}.`:`${value} ${replace?"replaces":"does not replace"} ${best}. Saved number: ${updated}.`);
    if(cursor===values.length-1){
      const expectedFinal=chapter===6?7:97;
      if(chapter===4){setPassed(true);setWrong(true);setFeedback("We ended with 61. But 97 was bigger! Saving every number loses the answer.");}
      else if(updated===expectedFinal){setPassed(true);setFeedback(`You kept ${expectedFinal}. ${chapter===6?"The smaller-than rule works in this new setting.":"The strongest signal is safe."}`);if(chapter>0)note(chapters[chapter]);}
      else{setWrong(true);setFeedback(`Your rule kept ${updated}. We needed ${expectedFinal}. Change the comparison and replay.`);}
    }
  }
  function replay(){setTrace("read");setCursor(0);setBest(chapter===6?18:42);setIncoming(null);setLog([]);setPassed(false);setFeedback("");setWrong(false);}
  const line=trace==="compare"?1:trace==="apply"?(cursor===0?0:2):cursor===0?0:chapter===4?2:3;
  const java=[
    `int best = readings[0];`,
    "for (int value : readings) {",
    chapter===4?"  best = value;":`  if (value ${rule==="always"?"?":rule} best) {`,
    chapter===4?"}":"    best = value;",
    ...(chapter===4?[]:["  }","}"])
  ];
  const canContinue=chapter===2?passed:chapter===7?true:passed;
  return <MotionConfig reducedMotion="user"><main className="byte-game">
    <header className="byte-top"><a href="/" className="byte-brand"><Anchor size={23}/> bountycode<span>/ the learning voyage</span></a><span className="byte-preview">LOCAL PLAYTEST · progress is not saved</span><button onClick={()=>{enter(0);setProof([]);setMistakes(0);}} aria-label="Restart mission"><RotateCcw size={17}/></button></header>
    <div className="byte-layout">
      <section className="byte-world">
        <div className="byte-mission"><div><p>PROGRAMMING LOGIC / JAVA</p><h1>{titles[chapter]}</h1></div><span className="byte-chapter">0{chapter+1}<small>/ 08</small></span></div>
        <Harbor best={best} incoming={incoming} tick={tick} finished={passed&&!wrong&&chapter!==4} wrong={wrong} reduced={reduced} values={values}/>
        <div className="byte-dialogue"><div className="byte-captain"><MentorAvatar size={86} mood={wrong?"encouraging":passed?"proud":"briefing"}/></div><div><strong>CAPTAIN BYTE <span>your guide</span></strong><p>{feedback||messages[chapter]}</p></div></div>
        <div className="byte-route" aria-label="Lesson chapters">{chapters.map((name,i)=><span key={name} className={i===chapter?"current":i<chapter?"visited":""} aria-current={i===chapter?"step":undefined}><b>{i<chapter?"✓":i+1}</b><small>{name}</small></span>)}</div>
      </section>
      <section className="byte-desk" aria-label="Mission controls">
        <div className="byte-desk-heading"><span>YOUR MOVE</span><span>{chapters[chapter]}</span></div>
        <h2>{chapter===7?"What you tried":chapter===2?"What stays in best?":chapter===3?"Build the comparison":chapter===6?"Keep the lowest reading":"Make the next move"}</h2>
        <p className="byte-brief">{briefs[chapter]}</p>
        {chapter!==7&&chapter!==2&&<><div className="byte-code-label">Harbor.java <span>visual simulation</span></div><div className="byte-code">{java.map((s,i)=><div key={i} className={i===line?"active":""}><span>{i+1}</span><code>{s}</code></div>)}</div></>}
        {[0,1,3,4,5,6].includes(chapter)&&<div className="byte-readings" aria-label="Incoming readings">{values.map((v,i)=><span key={i} className={cursor===i?"next":cursor>i?"read":""}><small>{cursor>i?"read":cursor===i?"next":"then"}</small>{v}</span>)}</div>}
        {chapter===1&&!done&&<div className="byte-choices"><button onClick={()=>step(false)}>Keep {best}</button><button onClick={()=>step(true)}>Save {values[cursor]}</button></div>}
        {chapter===2&&<><div className="byte-comparison"><span>saved<strong>97</strong></span><ArrowRight/><span>incoming<strong>61</strong></span></div><div className="byte-choices">{[61,97,158].map(v=><button key={v} onClick={()=>{const ok=respond(v===97,"Exactly. 61 is smaller, so best stays 97.",v===158?"Assignment does not add the numbers. Keep the larger one.":"The newest number is not always the biggest. Compare 61 with 97.");setPassed(ok);if(ok)note("Prediction");}}>{v}</button>)}</div></>}
        {chapter===3&&<div className="byte-builder"><p>Tap the pieces in order:</p><div className="byte-slots" aria-live="polite">{tokens.length?tokens.join(" "):"___   ___   ___"}</div><div className="byte-choices">{["best",">","value","<"].map(t=><button key={t} disabled={tokens.length===3} onClick={()=>{const next=[...tokens,t];setTokens(next);if(next.length===3){const ok=next.join(" ")==="value > best";respond(ok,"Your condition says: only save a bigger value. Now replay the signals.","Read it left to right: incoming value, bigger than, saved best.");setRule(ok?">":"<");}}}>{t}</button>)}</div><button className="byte-link" onClick={()=>{setTokens([]);replay();}}>Clear pieces</button></div>}
        {[5,6].includes(chapter)&&<div className="byte-choices">{([">","<"] as Rule[]).map(r=><button key={r} aria-pressed={rule===r} onClick={()=>{setRule(r);replay();}}><code>value {r} best</code></button>)}</div>}
        {chapter===7?<div className="byte-log"><p>Completed in this playtest:</p>{proof.map(p=><p key={p}>✓ {p}</p>)}<p>{mistakes} wrong {mistakes===1?"choice":"choices"} explored. Retries were always available.</p><small>This is a lesson design preview, not a saved mastery assessment.</small></div>:<>
          {chapter!==1&&chapter!==2&&<><div className="byte-trace" aria-label="Execution steps">{["read","compare","apply"].map((s,i)=><span key={s} aria-current={trace===s?"step":undefined}>{i+1}. {s==="apply"?"Save or keep":s==="read"?"Read":"Compare"}</span>)}</div><button className="byte-primary" disabled={done||(chapter===3&&tokens.join(" ")!=="value > best")} onClick={()=>step()}><Play size={17}/>{done?"Trace complete":trace==="read"?"Read next number":trace==="compare"?"Compare values":"Apply this step"}</button></>}
          <p className={`byte-feedback ${wrong?"error":""}`} role="status">{feedback||"Take your time. You can replay every step."}</p>
          {log.length>0&&<details className="byte-log"><summary>See what changed ({log.length} steps)</summary>{log.map((entry,i)=><p key={i}>{i+1}. {entry}</p>)}</details>}
          {done&&<button className="byte-link" onClick={replay}><RotateCcw size={14}/> Replay these numbers</button>}
        </>}
        <footer className="byte-actions"><button className="byte-link" disabled={chapter===0} onClick={()=>enter(chapter-1)}><ChevronLeft size={16}/> Back</button><button className="byte-next" disabled={!canContinue} onClick={()=>enter(chapter===7?0:chapter+1)}>{chapter===7?"Play again":"Continue"}<ArrowRight size={17}/></button></footer>
        <p className="byte-footnote">{chapter===0?"A variable is a name for a stored value.":chapter===6?"We start with the first reading, so negative numbers work too.":"Java shown here is a guided simulation; no compiler or account rewards."}</p>
      </section>
    </div>
  </main></MotionConfig>;
}
