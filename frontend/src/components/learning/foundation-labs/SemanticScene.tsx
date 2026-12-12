import type {ReactNode,KeyboardEvent} from "react";
import BinarySearchScene from "../../visual-primitives/BinarySearchScene";
import DomainPrimitiveScene from "../../visual-primitives/DomainPrimitiveScene";
import type {Demo,Frame,Prediction} from "./contracts";
import {branchPath,lerp,numericValue,signedBar,valueAt} from "./sceneModel";
type Ghost={choice:string;actual:string;target:string;visual?:import("./contracts").VisualTarget}|null;
type Select={pending?:Prediction;choice:string|null;onChoose:(s:string)=>void;ghost:Ghost};
type Props=Select&{kind:NonNullable<Demo["quizScene"]>;before:Frame;after:Frame;prediction?:Prediction;phase:number};
const selectKey=(e:KeyboardEvent<SVGGElement>,fn:()=>void)=>{if(e.key==="Enter"||e.key===" "){e.preventDefault();fn()}};
const ink="#0F172A",green="#2563EB",muted="#475569",line="#CBD5E1",soft="#F1F5F9";
const progress=(p:number,a:number,b:number)=>Math.max(0,Math.min(1,(p-a)/(b-a)));
const shorten=(s:string,n=20)=>s.length>n?s.slice(0,n-1)+"…":s;
function Caption({x,y,children}:{x:number;y:number;children:ReactNode}){return <text x={x} y={y} textAnchor="middle" fill={muted} fontSize="12" fontWeight="600">{children}</text>}
function Token({x,y,value,opacity=1}:{x:number;y:number;value:string;opacity?:number}){return <g transform={"translate("+x+" "+y+")"} opacity={opacity}><rect x="-33" y="-17" width="66" height="34" rx="10" fill={green}/><text y="5" textAnchor="middle" fontSize="15" fontWeight="700" fill="white">{shorten(value,8)}</text></g>}
function Gate({before,after,q,p,pending,choice:selectedChoice,onChoose,ghost}:{before:Frame;after:Frame;q?:Prediction;p:number}&Select){
 const path=branchPath(after,q),choice=path==="body"?0:path==="alternate"?1:path==="stop"||path==="continue"?2:-1;
 const active=p>=.25&&choice>=0,x=choice===0?150:choice===1?490:320;
 const route=choice===2?"M320 138 L320 193":choice===0?"M292 110 H150 V192":"M348 110 H490 V192";
 return <><Caption x={320} y={24}>CONTROL FLOW · CHECK BEFORE ACTING</Caption>
 <rect x="238" y="38" width="164" height="44" rx="10" stroke={line} fill="white"/><text x="320" y="65" textAnchor="middle" fill={ink} fontWeight="700" fontSize="14">{shorten(before.cells.slice(0,2).map(c=>c.label+"="+c.value).join(" · "),29)}</text>
 <path d="M320 82 L348 110 L320 138 L292 110 Z" fill={soft} stroke={green} strokeWidth="2"/><text x="320" y="114" textAnchor="middle" fontSize="12" fill={ink}>?</text>
 <path d="M292 110 H150 V192 M348 110 H490 V192 M320 138 V192" fill="none" stroke={line} strokeWidth="3" strokeDasharray="5 5"/>
 {active&&<path d={route} fill="none" stroke={green} strokeWidth="4" pathLength="1" strokeDasharray="1" strokeDashoffset={1-progress(p,.25,.8)} strokeLinecap="round"/>}
 {[["Run body",150,0,"body"],[path==="continue"?"Continue":"Exit loop",320,2,"stop"],["Skip / else",490,1,"alternate"]].map(([label,cx,k,key])=>{const target=pending?.visualTargets?.find(t=>t.kind==="branch"&&t.target===key),selected=!!target&&target.choice===selectedChoice,wrong=ghost?.visual?.kind==="branch"&&ghost.visual.target===key;return <g key={String(k)} role={target?"button":undefined} tabIndex={target?0:undefined} aria-label={target?"Select "+label:undefined} aria-pressed={target?selected:undefined} onClick={target?()=>onChoose(target.choice):undefined} onKeyDown={target?e=>selectKey(e,()=>onChoose(target.choice)):undefined} className={target?"bc-aq-svg-choice":undefined}><rect x={Number(cx)-65} y="194" width="130" height="43" rx="10" fill={active&&choice===k?"#DBEAFE":"white"} stroke={active&&choice===k||selected?green:line} strokeWidth={selected?3:1}/>{wrong&&<rect x={Number(cx)-69} y="190" width="138" height="51" rx="12" fill="none" stroke={muted} strokeDasharray="5 4" strokeWidth="2"/>}<text x={Number(cx)} y="220" textAnchor="middle" fill={ink} fontSize="13" fontWeight="700">{label}</text></g>})}
 {active&&p<.85&&<Token x={lerp(320,x,progress(p,.42,.82))} y={lerp(111,190,progress(p,.25,.82))} value="flow"/>}
 <Caption x={320} y={266}>{p>=.85&&choice>=0?choice===0?"Condition allows the action":choice===1?"Other path / body skipped":path==="continue"?"Continue after the selected branch":"Condition failed: no further iteration":"Which path will execute?"}</Caption></>;
}
function Total({before,after,q,p,ghost}:{before:Frame;after:Frame;q?:Prediction;p:number;ghost:Ghost}){
 const label=q?.target??before.cells.at(-1)?.label??"Total",old=numericValue(valueAt(before,label)),next=numericValue(valueAt(after,label));
 const valid=old!==null&&next!==null,guess=ghost?numericValue(ghost.choice):null,scale=Math.max(1,Math.abs(old??0),Math.abs(next??0),Math.abs(guess??0)),t=progress(p,.25,.85),bar=signedBar(lerp(old??0,next??0,t),scale),source=q?valueAt(before,q.source??label):undefined;
 return <><Caption x={320} y={22}>RUNNING STATE · KEEP THE PREVIOUS VALUE</Caption>
 <rect x="105" y="36" width="180" height="58" rx="12" fill="white" stroke={line}/><Caption x={195} y={54}>Previous {label}</Caption><text x="195" y="79" textAnchor="middle" fill={ink} fontWeight="800" fontSize="22">{valueAt(before,label)??"—"}</text>
 <rect x="355" y="36" width="180" height="58" rx="12" fill="white" stroke={line}/><Caption x={445} y={54}>Current input / test</Caption><text x="445" y="79" textAnchor="middle" fill={ink} fontWeight="800" fontSize="18">{shorten(source??"next action",17)}</text>
 {valid&&<><line x1="110" y1="150" x2="530" y2="150" stroke={line} strokeWidth="26" strokeLinecap="round"/><rect x={bar.x} y="137" width={bar.width} height="26" rx="5" fill={green}/>{guess!==null&&p>=.85&&<rect x={signedBar(guess,scale).x} y="132" width={signedBar(guess,scale).width} height="36" rx="5" fill="none" stroke={muted} strokeDasharray="5 4" strokeWidth="2"/>}<line x1="320" y1="121" x2="320" y2="176" stroke={ink} strokeWidth="1.5"/><Caption x={110} y={190}>{-scale}</Caption><Caption x={320} y={190}>0</Caption><Caption x={530} y={190}>{scale}</Caption></>}
 {q&&p>0&&p<.82&&<Token x={lerp(445,320,t)} y={lerp(95,213,t)} value={q.operation==="skip"?"keep":q.operation==="stop"?"stop":"update"}/>}
 <rect x="220" y="209" width="200" height="45" rx="12" fill={p>=.85?"#DBEAFE":"white"} stroke={line}/><text x="320" y="237" textAnchor="middle" fontSize="18" fontWeight="800" fill={ink}>{label}: {p>=.85?valueAt(after,label)??"—":valueAt(before,label)??"—"}</text>
 </>;
}
/** Stateless drawing: same snapshots + phase always give the same diagram. */
export default function SemanticScene(props:Props){
 const {kind,before,after,prediction,phase,pending,choice,onChoose,ghost}=props;
 if(kind==="binary-search")return <BinarySearchScene {...props}/>;
 if(kind==="memory"||kind==="track"||kind==="accumulator")return <DomainPrimitiveScene {...props} kind={kind}/>;
 const select={pending,choice,onChoose,ghost};
 return <div className="bc-aq-semantic"><svg viewBox="0 0 640 280" preserveAspectRatio="xMidYMid meet" role={pending?.visualTargets?.length?"group":"img"} aria-label={kind==="gate"?"Program control flow":"Running numeric state"}>{kind==="gate"?<Gate before={before} after={after} q={prediction} p={phase} {...select}/>:<Total before={before} after={after} q={prediction} p={phase} ghost={ghost}/>}</svg>{pending?.visualTargets?.length&&<p className="text-xs mt-2">Select a highlighted region of the diagram, or use the answer controls below.</p>}</div>
}
