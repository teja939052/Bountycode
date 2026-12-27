import type {Frame} from "../learning/foundation-labs/contracts";
import {clamp01,phaseBetween,springProgress,mix,type Point} from "./geometry";
import {useStageWidth} from "./useStageWidth";
import "./visualPrimitives.css";
export const concurrencySceneIds=Object.freeze([...["cycle","safe","order","detect","victim"].map(x=>"os-state-deadlock-"+x),...["atomic","critical","barrier","mutex","semaphore","rw"].map(x=>"os-state-sync-"+x)]);
type Props={id:string;values:Record<string,number>;before:Frame;after:Frame;phase:number;initial:Frame};
const read=(f:Frame,k:string)=>f.cells.find(c=>c.label===k)?.value;
const active="#2563eb",violet="#7c3aed",orange="#c2410c",teal="#0f766e";
export default function ConcurrencyScene({id,values:v,before,after,phase,initial}:Props){
 const {ref,width}=useStageWidth(),p=clamp01(springProgress(phaseBetween(phase,.05,.85))),done=phase>=.85,cur=done?after:before,kind=id.replace(/^os-state-(deadlock|sync)-/,""),f=after.title==="Result"?before:after;
 const a={x:width*.23,y:85},b={x:width*.77,y:85},resource={x:width/2,y:165};let height=260,picture:import("react").ReactNode;
 const task=(at:Point,label:string,color:string,opacity=1)=><g transform={"translate("+at.x+" "+at.y+")"} opacity={opacity}><circle r="23" fill={color}/><text y="5" textAnchor="middle" fontSize="15" fontWeight="750" fill="white">{label}</text></g>;
 const line=(from:Point,to:Point,color:string,dash=false)=><path d={"M"+from.x+" "+from.y+" L"+to.x+" "+to.y} stroke={color} strokeWidth="2.5" strokeDasharray={dash?"5 4":undefined} fill="none"/>;
 const output=(value:string)=><g><rect x="16" y={height-46} width={width-32} height="33" rx="8" fill="#f8fafc" stroke="#cbd5e1"/><text x="25" y={height-25} fontSize="12" fontWeight="700" fill="#334155">{value.slice(0,Math.floor((width-48)/6.5))}</text><title>{value}</title></g>;
 if(["cycle","detect","order","victim","hold-wait"].includes(kind)){
  const wait=(frame:Frame)=>{
   if(kind==="victim")return frame.title==="Cycle"?[true,true]:[false,false];
   if(kind==="hold-wait")return [frame.title!=="Initial",false];
   if(kind==="order")return frame.title==="First lock"?[false,!!v.option]:[!v.option,true];
   return [true,!!v.option];
  };
  const old=wait(before),next=wait(f),opacity=(i:number)=>(old[i]?1:0)+((next[i]?1:0)-(old[i]?1:0))*p;
  const victim=read(cur,"Victim"),aliveA=victim!=="A",aliveB=victim!=="B";
  picture=<><g opacity={opacity(0)}><path d={"M"+(a.x+22)+" 77 Q"+width/2+" 33 "+(b.x-22)+" 77"} fill="none" stroke={orange} strokeWidth="2.5"/><path d={"M"+(b.x-30)+" 68 l8 9 -12 0"} fill={orange}/><text x={width/2} y="48" textAnchor="middle" fontSize="11" fill={orange}>A waits for B</text></g><g opacity={opacity(1)}><path d={"M"+(b.x-22)+" 93 Q"+width/2+" 142 "+(a.x+22)+" 93"} fill="none" stroke={violet} strokeWidth="2.5"/><path d={"M"+(a.x+30)+" 103 l-8 -10 12 0"} fill={violet}/><text x={width/2} y="145" textAnchor="middle" fontSize="11" fill={violet}>B waits for A</text></g>{task(a,"A",active,aliveA?1:.25)}{task(b,"B",violet,aliveB?1:.25)}<text x={width/2} y="185" textAnchor="middle" fontSize="12" fill="#475569">{opacity(0)>.98&&opacity(1)>.98?"Circular wait":kind==="victim"?"Release victim resources":"Inspect the wait dependencies"}</text>{output(cur.output??cur.title)}</>;
 }else if(kind==="safe"||kind==="barrier"||kind==="semaphore"||kind==="rw"){
  const slots=kind==="safe"?Math.max(1,v.free+3):kind==="barrier"?v.required:kind==="semaphore"?Math.max(1,v.capacity):Math.max(1,v.readers);
  const cols=Math.min(6,slots),bw=(width-32)/cols,rows=Math.ceil(slots/cols),base=82;
  height=214+rows*45;
  const n=kind==="safe"?v.free:kind==="barrier"?Math.min(v.arrived,v.required):kind==="semaphore"?Number(read(cur,"Remaining")??v.capacity):v.readers;
  const label=kind==="safe"?"Available resource units":kind==="barrier"?"Arrived at barrier":kind==="semaphore"?"Remaining permits":"Existing readers";
  picture=<><text x="16" y="51" fontSize="12" fill="#475569">{label}: {n}</text>{Array.from({length:slots},(_,i)=><g key={i} transform={"translate("+(16+i%cols*bw)+" "+(base+Math.floor(i/cols)*45)+")"}><rect width={bw-6} height="36" rx="6" fill={i<n?"#ccfbf1":"#f1f5f9"} stroke="#cbd5e1"/>{i<n&&<circle cx={(bw-6)/2} cy="18" r="10" fill={teal}/>}</g>)}<text x="16" y={base+rows*45+32} fontSize="12" fill="#334155">{kind==="safe"?"A need "+v.a+" · B need "+v.b:kind==="semaphore"?"Requests "+v.requests:kind==="rw"?v.option?"New writer requests access":"New reader requests access":"Required "+v.required}</text>{output(cur.output??read(cur,"Sequence")??read(cur,"Decision")??cur.title)}</>;
 }else if(kind==="atomic"||kind==="critical"){
  const first=Number(read(cur,"A writes")??v.start),second=Number(read(cur,"B writes")??v.start),to=cur.title==="Two workers"?v.start:second;
  picture=<>{task(a,"A",active)}{task(b,"B",violet)}{line(a,resource,active,true)}{line(b,resource,violet,true)}<rect x={resource.x-49} y={resource.y-26} width="98" height="52" rx="9" fill="#fff7ed" stroke={orange}/><text x={resource.x} y={resource.y-7} textAnchor="middle" fontSize="10" fill={orange} fontWeight="700">COUNTER</text><text x={resource.x} y={resource.y+15} textAnchor="middle" fontSize="18" fontWeight="750" fill="#0f172a">{cur.output??to}</text>{f.title==="Interleaving"&&<circle cx={mix(a,resource,Math.min(1,p*2)).x} cy={mix(a,resource,Math.min(1,p*2)).y} r="5" fill={active}/>}<text x="16" y="205" fontSize="11" fill="#475569">{cur.title==="Two workers"?"Two workers share the counter":"A writes "+first+" · B writes "+second}</text>{output(cur.output??cur.title)}</>;
 }else{
  const owner=read(cur,"Owner")??read(initial,"Owner")??"none",decision=cur.output??read(cur,"B")??read(cur,"Worker")??read(cur,"Lock")??cur.title;
  const oldOwner=read(before,"Owner")??read(initial,"Owner")??"none",newOwner=read(f,"Owner")??oldOwner,to=newOwner==="B"?b:newOwner==="A"?a:resource,from=oldOwner==="B"?b:oldOwner==="A"?a:resource,at=mix(from,to,p);
  picture=<>{task(a,"A",active)}{task(b,"B",violet)}{line(a,resource,active,true)}{line(b,resource,violet,true)}<rect x={resource.x-43} y={resource.y-23} width="86" height="46" rx="9" fill="#fff7ed" stroke={orange}/><text x={resource.x} y={resource.y+4} textAnchor="middle" fill={orange} fontSize="11" fontWeight="750">{kind==="condition"?"CONDITION":kind==="spin"?"LOCK":"RESOURCE"}</text>{owner!=="none"&&<g transform={"translate("+at.x+" "+(at.y-33)+")"}><rect x="-22" y="-9" width="44" height="18" rx="5" fill={orange}/><text y="3" textAnchor="middle" fontSize="9" fill="white">OWNER</text></g>}{output(decision)}</>;
 }
 return <div ref={ref} className="bc-vp-root"><svg viewBox={"0 0 "+width+" "+height} role="img" aria-label="Concurrent tasks and resource state" data-primitive="concurrency"><text x="16" y="24" fill={orange} fontSize="12" fontWeight="750">{kind.replaceAll("-"," ").toUpperCase()} · RESOURCE MODEL</text>{picture}</svg><p className="bc-vp-help">Only the declared bounded resource policy is illustrated. A single condition alone does not prove deadlock.</p></div>
}
