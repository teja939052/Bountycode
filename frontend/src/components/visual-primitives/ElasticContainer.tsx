import type {Frame} from "../learning/foundation-labs/contracts";
import {clamp01,phaseBetween,springProgress,mix} from "./geometry";
import {useStageWidth} from "./useStageWidth";
import "./visualPrimitives.css";
type Props={before:Frame;after:Frame;phase:number};
export const elasticSceneIds=Object.freeze(["beginner-function-stack"]);
/** Stable call identities move into and out of the actual call stack. */
export default function ElasticContainer({before,after,phase}:Props){
 const {ref,width}=useStageWidth(),p=clamp01(springProgress(phaseBetween(phase,.05,.85))),committed=phase>=.85,old=before.cells,next=after.cells,depth=Math.max(old.length,next.length),w=Math.min(width-44,310),x=(width-w)/2,base=65+depth*70,height=base+32;
 const y=(i:number)=>base-(i+1)*70;
 const keys=[...new Set([...old.map(c=>c.label),...next.map(c=>c.label)])];
 return <div ref={ref} className="bc-vp-root"><svg viewBox={"0 0 "+width+" "+height} role="img" aria-label="Function call stack" data-primitive="elastic-container">
 <text x="16" y="24" fill="#7c3aed" fontSize="12" fontWeight="750">CALL STACK · LAST IN, FIRST OUT</text>
 <path d={"M"+(x-8)+" 45 V"+(base+6)+" H"+(x+w+8)+" V45"} fill="none" stroke="#cbd5e1" strokeWidth="2" strokeLinecap="round"/>
 {keys.map(key=>{const a=old.findIndex(c=>c.label===key),b=next.findIndex(c=>c.label===key),enter=a<0,exit=b<0,from={x,y:enter?28:y(a)},to={x,y:exit?20:y(b)},at=mix(from,to,p),cell=committed?next[b]??old[a]:old[a]??next[b],alpha=enter?p:exit?1-p:1,active=cell.active;
 return <g key={key} transform={"translate("+at.x+" "+at.y+")"} opacity={alpha}><rect x="2" y="5" width={w} height="59" rx="10" fill="#ddd6fe"/><rect width={w} height="59" rx="10" fill={active?"#f5f3ff":"white"} stroke={active?"#7c3aed":"#cbd5e1"} strokeWidth={active?2:1}/><text x="12" y="20" fontSize="13" fontWeight="750" fill="#4c1d95">{key}</text><text x="12" y="42" fontSize="13" fill="#0f172a">{cell.value}</text>{active&&<text x={w-10} y="20" textAnchor="end" fontSize="10" fontWeight="700" fill="#6d28d9">ACTIVE</text>}</g>
 })}
 <text x={width/2} y={base+24} textAnchor="middle" fontSize="11" fill="#475569">Bottom of stack · {committed?next.length:old.length} active calls</text>
 </svg><p className="bc-vp-help">A caller waits while the callee runs. Returning removes the callee's frame and resumes its caller.</p></div>
}
