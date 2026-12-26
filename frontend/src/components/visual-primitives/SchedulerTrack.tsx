import type {Frame} from "../learning/foundation-labs/contracts";
import {clamp01,phaseBetween,springProgress} from "./geometry";
import {useStageWidth} from "./useStageWidth";
import "./visualPrimitives.css";
type Props={id:string;values:Record<string,number>;before:Frame;after:Frame;phase:number};
type Segment={label:string;duration:number;color:string};
export const schedulerSceneIds=Object.freeze(["os-metric-response","os-metric-throughput","os-metric-utilization",...["aging","srtf","feedback","quantum","edf","rm"].map(n=>"os-state-schedule-"+n)]);
const colors={A:"#2563eb",B:"#7c3aed",idle:"#94a3b8",switch:"#ea580c",wait:"#d97706"};
export function roundRobinSegments(burst:number,q:number,overhead:number):Segment[]{
 if(!Number.isInteger(burst)||!Number.isInteger(q)||!Number.isInteger(overhead)||burst<1||burst>12||q<1||q>12||overhead<0||overhead>3)throw Error("Outside bounded teaching inputs");
 const result:Segment[]=[];let a=burst,b=burst;
 while(a>0||b>0){for(const name of ["A","B"] as const){const remaining=name==="A"?a:b;if(remaining<=0)continue;if(result.length&&overhead>0)result.push({label:"Switch",duration:overhead,color:colors.switch});const duration=Math.min(q,remaining);result.push({label:name,duration,color:colors[name]});if(name==="A")a-=duration;else b-=duration}}
 return result;
}
export function scheduleSegments(id:string,v:Record<string,number>):Segment[]{
 if(id.endsWith("-quantum"))return roundRobinSegments(v.burst,v.q,v.switch);
 if(id.endsWith("-response"))return [{label:"Before arrival",duration:v.arrival,color:colors.idle},{label:"Ready",duration:v.delay,color:colors.wait},{label:"Running",duration:v.burst,color:colors.A}].filter(s=>s.duration>0);
 if(id.endsWith("-throughput")||id.endsWith("-utilization"))return [...Array.from({length:v.jobs},(_,i)=>({label:"P"+(i+1),duration:v.burst,color:i%2?colors.B:colors.A})),...(v.idle?[{label:"Idle",duration:v.idle,color:colors.idle}]:[])];
 return [];
}
const num=(f:Frame,name:string)=>{const raw=f.cells.find(c=>c.label===name)?.value;return raw===undefined?undefined:Number(raw)};
export default function SchedulerTrack({id,values:v,before,after,phase}:Props){
 const {ref,width}=useStageWidth(),p=clamp01(springProgress(phaseBetween(phase,.05,.85))),current=phase>=.85?after:before,segments=scheduleSegments(id,v),w=width-32;
 if(segments.length){
  const total=segments.reduce((a,b)=>a+b.duration,0),scale=w/Math.max(1,total);
  const at=(f:Frame)=>id.endsWith("-response")?f.title==="Arrive"?v.arrival:f.title==="First dispatch"||f.output!==undefined?v.arrival+v.delay:0:f.output!==undefined||f.title==="Measure duration"||f.title==="Switch count"?total:0;
  const cursor=at(before)+(at(after)-at(before))*p;
  let offset=0;
  return <div ref={ref} className="bc-vp-root"><svg viewBox={"0 0 "+width+" 208"} data-primitive="scheduler-track" role="img" aria-label="CPU execution timeline">
  <text x="16" y="24" fill="#c2410c" fontSize="12" fontWeight="750">CPU TIME · {id.endsWith("-response")?"FIRST RESPONSE":"WORK AND OVERHEAD"}</text>
  <text x="16" y="49" fill="#475569" fontSize="11">{id.endsWith("-response")?"Arrival → ready queue → first dispatch":"Teaching timeline; idle placement is illustrative"}</text>
  {segments.map((s,i)=>{const x=16+offset*scale,sw=s.duration*scale,shown=clamp01((cursor-offset)/s.duration);offset+=s.duration;return <g key={i}><rect x={x} y="87" width={sw} height="38" fill="#f1f5f9" stroke="#fff"/><rect x="0" y="0" width={sw} height="38" fill={s.color} opacity=".9" transform={"translate("+x+" 87) scale("+shown+" 1)"}/>{sw>27&&shown>.9&&<text x={x+sw/2} y="110" textAnchor="middle" fill="white" fontSize="10" fontWeight="700">{s.label}</text>}<title>{s.label+" · "+s.duration+" time units"}</title></g>})}
  <line x1="16" y1="138" x2={width-16} y2="138" stroke="#94a3b8"/><text x="16" y="155" fontSize="10" fill="#475569">0</text><text x={width-16} y="155" textAnchor="end" fontSize="10" fill="#475569">{total}</text>
  <g transform={"translate("+(16+cursor*scale)+" 76)"}><path d="M-6 -6 H6 L0 0Z" fill="#0f172a"/><line y2="56" stroke="#0f172a" strokeWidth="1.5"/></g>
  <text x="16" y="182" fill="#334155" fontSize="12" fontWeight="650">Elapsed on timeline: {Number(cursor.toFixed(2))}</text>
  </svg><p className="bc-vp-help">Blue and violet are CPU work, slate is idle time, orange is waiting or context-switch overhead.</p></div>
 }
 const feedback=id.endsWith("-feedback"),selection=(f:Frame)=>f.output??f.cells.find(c=>c.label==="Selected")?.value;
 const outcome=selection(current),a0=id.endsWith("-aging")?v.base:id.endsWith("-srtf")?v.burst-v.elapsed:feedback?v.burst:v.a,b0=id.endsWith("-aging")?v.other:id.endsWith("-srtf")?v.new:feedback?0:v.b;
 const a1=id.endsWith("-aging")?num(after,"A effective")??a0:feedback?num(after,"Remaining")??a0:a0;
 const aBefore=id.endsWith("-aging")?num(before,"A effective")??a0:feedback?num(before,"Remaining")??a0:a0;
 const aNow=aBefore+(a1-aBefore)*p,scale=w/Math.max(1,a0,a1,b0),winner=outcome==="A"?"A":outcome==="B"?"B":undefined;
 const moving=selection(after)&&!selection(before)?"translate(0 "+(14*(1-p))+")":"translate(0 0)";
 return <div ref={ref} className="bc-vp-root"><svg viewBox={"0 0 "+width+" 230"} data-primitive="scheduler-track" role="img" aria-label="Scheduling decision and process state">
 <text x="16" y="24" fill="#c2410c" fontSize="12" fontWeight="750">{feedback?"FEEDBACK QUEUE":"COMPARE READY TASKS"}</text>
 {([{name:"A",value:aNow,color:colors.A},{name:"B",value:b0,color:colors.B}]).filter(x=>!feedback||x.name==="A").map((x,i)=><g key={x.name} transform={"translate(16 "+(67+i*70)+")"}><text y="-10" fontSize="12" fontWeight="700" fill="#334155">Task {x.name} · {Number(x.value.toFixed(2))}</text><rect width={w} height="29" rx="6" fill="#e2e8f0"/><rect width={w} height="29" rx="6" fill={x.color} transform={"scale("+clamp01(x.value*scale/w)+" 1)"}/></g>)}
 <g transform={moving}><rect x="16" y="185" width={w} height="35" rx="8" fill={outcome?"#ecfdf5":"#f8fafc"} stroke={outcome?"#047857":"#cbd5e1"}/><text x={width/2} y="207" textAnchor="middle" fill="#0f172a" fontSize="12" fontWeight="700">{winner?"Dispatch "+winner:outcome??"Compare before choosing"}</text></g>
 </svg><p className="bc-vp-help">The selected task comes from the authored policy, not a separate scheduling calculation.</p></div>
}
