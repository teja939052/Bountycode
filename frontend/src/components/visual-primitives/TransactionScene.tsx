import type {Frame} from "../learning/foundation-labs/contracts";
import {clamp01,phaseBetween,springProgress} from "./geometry";
import {useStageWidth} from "./useStageWidth";
import "./visualPrimitives.css";
export const transactionSceneIds=Object.freeze([...["nonrepeatable","phantom","lost","skew","read-committed","serializable","shared","exclusive"].map(x=>"dbms-tx-"+x),...["wal","redo","undo"].map(x=>"dbms-recovery-"+x)]);
const read=(f:Frame,k:string)=>f.cells.find(c=>c.label===k)?.value;
const short=(s:string,n=28)=>s.length>n?s.slice(0,n-1)+"…":s;
export default function TransactionScene({id,before,after,phase,history}:{id:string;before:Frame;after:Frame;phase:number;history:readonly Frame[]}){
 const {ref,width}=useStageWidth(),p=clamp01(springProgress(phaseBetween(phase,.05,.85))),done=phase>=.85,cur=done?after:before,kind=id.replace(/^dbms-(tx|recovery)-/,""),recovery=id.startsWith("dbms-recovery-");
 const frames=history.filter(f=>f.output===undefined),height=100+Math.max(1,frames.length)*73;
 const lanes=recovery?["Memory / log","Persistent page"]:["Transaction T1","Transaction T2"],cw=(width-46)/2,x=[16,30+cw];
 // Explicit stage-to-lane assignment for the authored concurrency models. Shared operations span both lanes.
 const lane=(f:Frame):number=>kind==="shared"||kind==="exclusive"?f.title==="Existing holder"?0:1:kind==="nonrepeatable"||kind==="read-committed"?f.title==="Concurrent write"?1:0:kind==="phantom"?f.title==="Concurrent insert"?1:0:kind==="lost"?f.title==="T1 updates"?0:f.title==="T2 updates"?1:-1:recovery?f.title==="Before crash"||f.title==="Write in memory"?0:1:-1;
 return <div ref={ref} className="bc-vp-root"><svg viewBox={"0 0 "+width+" "+height} role="img" data-primitive="transaction-scene" aria-label="Database event timeline">
 <text x="16" y="24" fontSize="12" fontWeight="750" fill="#0f766e">{kind.toUpperCase().replaceAll("-"," ")} · EVENT ORDER</text>
 {lanes.map((label,i)=><g key={i}><rect x={x[i]} y="40" width={cw} height={height-51} rx="10" fill={i?"#f5f3ff":"#f0fdfa"} stroke="#cbd5e1"/><text x={x[i]+cw/2} y="60" textAnchor="middle" fontSize="11" fill={i?"#6d28d9":"#0f766e"} fontWeight="750">{label}</text><path d={"M"+(x[i]+cw/2)+" 68 V"+(height-20)} stroke="#cbd5e1" strokeDasharray="4 5"/></g>)}
 {frames.map((f,i)=>{const col=lane(f),left=col<0?16:x[col],w=col<0?width-32:cw,y=79+i*73,isCurrent=f===cur||f.title===cur.title,entering=f===after&&before!==after,alpha=entering?Math.max(.05,p):1;return <g key={i} transform={"translate("+left+" "+(y+(entering?10*(1-p):0))+")"} opacity={alpha}><rect width={w} height="60" rx="8" fill="white" stroke={isCurrent?"#0f766e":"#cbd5e1"} strokeWidth={isCurrent?2:1}/><text x="8" y="15" fontSize="10" fontWeight="750" fill="#0f766e">{short(f.title,Math.floor(w/6))}</text>{f.cells.slice(0,2).map((c,j)=><text key={j} x="8" y={32+j*15} fontSize="11" fill="#334155">{short(c.label+": "+c.value,Math.floor(w/6))}</text>)}<title>{f.title+" · "+f.narration+" · "+f.cells.map(c=>c.label+": "+c.value).join("; ")}</title></g>})}
 </svg><p className="bc-vp-help">Read the events in order. The two lanes show the authored schedule, and only revealed events are displayed.</p></div>
}
