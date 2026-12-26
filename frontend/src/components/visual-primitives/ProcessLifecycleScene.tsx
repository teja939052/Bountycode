import type {Frame} from "../learning/foundation-labs/contracts";
import {clamp01,phaseBetween,springProgress,mix} from "./geometry";
import {useStageWidth} from "./useStageWidth";
import "./visualPrimitives.css";
export const lifecycleSceneIds=Object.freeze([...["ready","blocked","zombie","fork","exec","wait","reparent","admission","preemption","dispatch"].map(x=>"os-state-process-"+x),...["exclusive","hold-wait","no-preempt"].map(x=>"os-state-deadlock-"+x),...["condition","spin"].map(x=>"os-state-sync-"+x)]);
type Props={id:string;values:Record<string,number>;before:Frame;after:Frame;phase:number;initial:Frame};
const read=(f:Frame,k:string)=>f.cells.find(c=>c.label===k)?.value;
const short=(s:string,n:number)=>s.length>n?s.slice(0,n-1)+"…":s;
const blue="#2563eb",purple="#7c3aed",orange="#c2410c";
export default function ProcessLifecycleScene({id,values:v,before,after,phase,initial}:Props){
 const {ref,width}=useStageWidth(),p=clamp01(springProgress(phaseBetween(phase,.05,.85))),done=phase>=.85,cur=done?after:before,kind=id.replace(/^os-state-(process|deadlock|sync)-/,""),f=after.title==="Result"?before:after;
 const w=width-32,cw=(w-14)/2,x1=16,x2=30+cw;
 let height=232,picture:import("react").ReactNode;
 const card=(x:number,y:number,ww:number,label:string,detail:string,color=blue,opacity=1)=><g transform={"translate("+x+" "+y+")"} opacity={opacity}><rect width={ww} height="57" rx="9" fill="white" stroke={color}/><text x="9" y="16" fontSize="10" fontWeight="750" fill={color}>{short(label,Math.floor(ww/6)-1)}</text><text x="9" y="39" fontSize="14" fontWeight="750" fill="#0f172a">{short(detail,Math.floor(ww/7)-1)}</text><title>{label+": "+detail}</title></g>;
 if(["ready","blocked","preemption","condition"].includes(kind)){
  const names=kind==="condition"?["Worker"]:kind==="blocked"?["Task"]:["A","B"],labels=["READY","CPU","WAITING","COMPLETE"],points=labels.map((_,i)=>({x:16+(i%2)*(cw+14)+cw/2,y:76+Math.floor(i/2)*72}));
  const idx=(s:string)=>s==="running"||s==="consume"?1:s==="selected"?0:s==="done"?3:s.includes("block")||s.includes("wait")?2:0;
  const fallback=(name:string)=>name==="A"?"running":name==="Worker"||name==="Task"?"waiting":"ready";
  picture=<>{labels.map((l,i)=><g key={l} transform={"translate("+(points[i].x-cw/2)+" "+(points[i].y-24)+")"}><rect width={cw} height="48" rx="9" fill={["#eff6ff","#ecfdf5","#fff7ed","#f1f5f9"][i]} stroke="#cbd5e1"/><text x="8" y="13" fill="#475569" fontSize="10" fontWeight="750">{l}</text></g>)}{names.map((name,i)=>{const a=read(before,name)??fallback(name),b=read(f,name)??a,at=mix(points[idx(a)],points[idx(b)],p);return <g key={name} transform={"translate("+(at.x+(i?12:-12))+" "+(at.y+6)+")"} opacity={kind==="ready"&&name==="A"&&f.title==="CPU becomes free"?1-p:1}><circle r="12" fill={i?purple:blue}/><text y="4" textAnchor="middle" fontSize="10" fontWeight="750" fill="white">{name.length>1?"P":name}</text></g>})}<text x="16" y="205" fill="#475569" fontSize="12">{cur.output??cur.title}</text></>;
 }else if(kind==="fork"){
  const old=read(before,"Child x"),next=read(f,"Child x"),child=done?next:old??next;
  picture=<>{card(x1,81,cw,"PARENT","x = "+v.value)}{next!==undefined&&<g opacity={old===undefined?p:1} transform={"translate("+(-14*(old===undefined?1-p:0))+" 0)"}>{card(x2,81,cw,"CHILD","x = "+(child??v.value),purple)}</g>}{next!==undefined&&<path d={"M"+(x1+cw)+" 109 H"+x2} stroke={purple} strokeDasharray="4 3" strokeWidth="2" opacity={old===undefined?p:1}/>}<text x="16" y="179" fontSize="12" fill="#475569">Separate logical address spaces</text></>;
 }else if(kind==="exec"||kind==="reparent"){
  picture=kind==="exec"?<>{card(x1,81,cw,"PROCESS ID",String(v.pid))}{card(x2,81,cw,"PROGRAM IMAGE",read(cur,"Program")??read(f,"Program")??"A",purple)}<text x="16" y="178" fontSize="12" fill="#475569">The process identity stays the same.</text></>:<>{card(x1,81,cw,"PARENT",read(cur,"Parent")??read(f,"Parent")??"P")}{card(x2,81,cw,"CHILD",read(cur,"Child")??"alive",purple)}<path d={"M"+(x1+cw)+" 109 H"+x2} stroke={purple} strokeWidth="2" strokeDasharray="4 3"/></>;
 }else if(kind==="zombie"||kind==="wait"){
  const removed=read(f,"Retained entry")==="none",alpha=removed?(before.title==="Child exits"?1-p:0):1;
  picture=<>{card(x1,76,cw,"PARENT",read(cur,"Parent result")??"await status")}{<g transform={"translate(0 "+(removed?-18*p:0)+")"}>{card(x2,76,cw,"EXIT STATUS",String(v.status),orange,alpha)}</g>}{removed&&<path d={"M"+x2+" 107 H"+(x1+cw)} stroke={orange} strokeWidth="2" opacity={p}/>}<text x="16" y="184" fontSize="12" fill="#475569">{removed&&done?"Retained metadata collected":"Child has exited; status is retained."}</text></>;
 }else if(kind==="admission"){
  const count=Number(read(cur,"Active after decision")??v.active),cols=Math.min(4,v.limit),bw=w/cols,rows=Math.ceil(v.limit/cols);height=125+rows*45;
  picture=<>{Array.from({length:v.limit},(_,i)=><g key={i} transform={"translate("+(16+i%cols*bw)+" "+(57+Math.floor(i/cols)*45)+")"}><rect width={bw-7} height="37" rx="7" fill={i<count?"#dbeafe":"#f8fafc"} stroke="#cbd5e1"/>{i<count&&<circle cx={(bw-7)/2} cy="18" r="11" fill={blue}/>}</g>)}<text x="16" y={height-25} fill="#475569" fontSize="12">Active {count} · capacity {v.limit}{count>v.limit?" · over capacity":""}</text></>;
 }else if(kind==="dispatch"||kind==="spin"){
  const total=kind==="dispatch"?v.delay:v.ticks,progress=kind==="dispatch"?(before.title==="Old task stops"?p:1):Math.min(1,Number(cur.title.match(/^Poll (\d+)$/)?.[1]??(cur.output!==undefined?total:0))/Math.max(1,total));
  picture=<><rect x="16" y="84" width={w} height="35" rx="7" fill="#e2e8f0"/><rect x="0" y="0" width={w} height="35" rx="7" fill="#ea580c" transform={"translate(16 84) scale("+progress+" 1)"}/><text x="16" y="65" fontSize="12" fill="#475569">{kind==="dispatch"?"Context switch overhead":"Poll until release"}</text><text x="16" y="148" fontSize="12" fill="#475569">{kind==="dispatch"?"Delay: "+v.delay+" units":read(cur,"Lock")??"Wait for lock"}</text><text x="16" y="187" fontSize="12" fill="#334155">{cur.output??cur.title}</text></>;
 }else{
  // Resource owner and request are separate facts. A waiting request does not transfer ownership.
  const hold=kind==="hold-wait",r1=hold?(read(cur,"A holds")??"R1"):read(initial,"Owner")??"none",decision=cur.output??read(cur,"B")??read(cur,"A waits")??cur.title;
  picture=<>{card(x1,61,cw,"TASK A",hold?"holds "+r1:read(initial,"Owner")==="A"?"owns R1":"no ownership")}{card(x2,61,cw,"TASK B",hold?"holds R2":"requests R1",purple)}<path d={"M"+(x2+cw/2)+" 119 V141 H"+(width/2)} stroke={orange} strokeWidth="2" strokeDasharray="4 3" fill="none"/><g opacity={.35+.65*p}>{card(width/2-cw/2,140,cw,hold?"REQUEST R2":"RESOURCE R1",short(decision,20),orange)}</g></>;
 }
 return <div ref={ref} className="bc-vp-root"><svg viewBox={"0 0 "+width+" "+height} role="img" aria-label="Process and resource lifecycle" data-primitive="process-lifecycle"><text x="16" y="24" fill={orange} fontSize="12" fontWeight="750">{kind.replaceAll("-"," ").toUpperCase()} · SYSTEM MODEL</text>{picture}</svg><p className="bc-vp-help">Observe the process or resource state in the authored trace. A selected task is not necessarily already running.</p></div>
}
