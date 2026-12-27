import type {Frame} from "../learning/foundation-labs/contracts";
import {clamp01,phaseBetween,springProgress,mix,type Point} from "./geometry";
import {useStageWidth} from "./useStageWidth";
import "./visualPrimitives.css";
type Props={before:Frame;after:Frame;phase:number;hops:number;initialTTL:number};
const hop=(f:Frame)=>Number(f.title.match(/^Router (\d+)$/)?.[1]??0);
const ttl=(f:Frame)=>Number(f.cells.find(c=>c.label==="TTL")?.value);
export function packetState(before:Frame,after:Frame,phase:number){
 const a=hop(before),b=hop(after),from=before.title==="Outcome"?Number(before.cells.find(c=>c.label==="Forwarded hops")?.value??0)+(ttl(before)===0?1:0):a;
 const to=after.title==="Outcome"?Number(after.cells.find(c=>c.label==="Forwarded hops")?.value??0)+(ttl(after)===0?1:0):b;
 const committed=phase>=.85;
 return {from,to,ttl:committed?ttl(after):ttl(before),dropped:committed&&ttl(after)===0||ttl(before)===0,progress:clamp01(springProgress(phaseBetween(phase,.05,.85)))};
}
/** A packet occupies one modeled hop, and stops at the router that exhausts TTL. */
export default function PacketTracer({before,after,phase,hops,initialTTL}:Props){
 const {ref,width}=useStageWidth(),n=Math.max(1,Math.min(8,hops)),columns=Math.max(2,Math.floor((width-24)/92)),cell=(width-24)/columns;
 const nodes=Array.from({length:n+1},(_,i)=>{const row=Math.floor(i/columns),col=i%columns;return {x:12+(row%2?columns-1-col:col)*cell+cell/2,y:85+row*112}});
 const state=packetState(before,after,phase),a=nodes[Math.min(n,state.from)]??nodes[0],b=nodes[Math.min(n,state.to)]??a,point=mix(a,b,state.progress),height=nodes.at(-1)!.y+80;
 return <div ref={ref} className="bc-vp-root"><svg viewBox={"0 0 "+width+" "+height} role="img" aria-label="IPv4 packet route and TTL">
 <text x={16} y="22" fill="#1d4ed8" fontSize="12" fontWeight="750">PACKET JOURNEY</text><text x={width-16} y="22" fill="#475569" textAnchor="end" fontSize="12">TTL {state.ttl} / {initialTTL}</text>
 <path d={nodes.map((p,i)=>(i?"L":"M")+p.x+" "+p.y).join(" ")} stroke="#cbd5e1" strokeWidth="3" fill="none" strokeDasharray="5 5"/>
 {nodes.map((p,i)=>{const reached=i<=Math.floor(state.from+(state.to-state.from)*state.progress),dead=state.dropped&&i===state.to;return <g key={i} transform={"translate("+p.x+" "+p.y+")"}><rect x="-28" y="-20" width="56" height="40" rx="9" fill={dead?"#ffedd5":reached?"#dbeafe":"#f1f5f9"} stroke={dead?"#c2410c":reached?"#2563eb":"#94a3b8"} strokeWidth="1.5"/><path d="M-16 -5 H16 M-16 4 H16" stroke={dead?"#c2410c":"#475569"} strokeWidth="2" strokeLinecap="round"/><circle cx="11" cy="12" r="2.4" fill={reached?"#2563eb":"#94a3b8"}/><text y="36" fill="#475569" textAnchor="middle" fontSize="11" fontWeight="650">{i===0?"Source":"Router "+i}</text></g>})}
 {!state.dropped?<g data-primitive="packet-tracer" transform={"translate("+point.x+" "+(point.y-28)+")"}><rect x="-25" y="-15" width="50" height="25" rx="6" fill="#1d4ed8"/><path d="M-14 -7 L0 1 L14 -7" stroke="#fff" strokeWidth="1.5" fill="none"/><text y="-21" textAnchor="middle" fill="#1d4ed8" fontSize="10" fontWeight="750">TTL {state.ttl}</text></g>:<g data-primitive="packet-drop" transform={"translate("+b.x+" "+(b.y-30)+")"}><circle r={15+phaseBetween(phase,.85,1)*10} fill="none" stroke="#ea580c" strokeWidth="2" opacity={1-phaseBetween(phase,.85,1)*.75}/><rect x="-28" y="-13" width="56" height="24" rx="7" fill="#c2410c"/><text textAnchor="middle" y="3" fill="white" fontSize="10" fontWeight="700">DROP</text></g>}
 </svg><p className="bc-vp-help">One packet, one route. Each router consumes one TTL unit; exhausted packets are discarded, not forwarded.</p></div>
}
