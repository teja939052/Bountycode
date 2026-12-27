import type {Frame} from "../learning/foundation-labs/contracts";
import {clamp01,phaseBetween,springProgress,layoutCells,center} from "./geometry";
import {useStageWidth} from "./useStageWidth";
import MemoryCell from "./MemoryCell";
import FlyingToken from "./FlyingToken";
import PointerCursor from "./PointerCursor";
import "./visualPrimitives.css";
export const memoryAllocationSceneIds=Object.freeze(["os-internal-waste","os-external-holes","os-coalesce","os-fit-first","os-fit-best","os-fit-worst","os-page-lru","os-page-clock","os-page-optimal"]);
type Props={id:string;values:Record<string,number>;before:Frame;after:Frame;phase:number};
const val=(f:Frame,label:string)=>f.cells.find(c=>c.label===label)?.value;
const active=(f:Frame)=>f.cells.find(c=>c.active)?.label;
const showPage=(f:Frame,i:number)=>val(f,"Frame "+i)??"empty";
export const residentPage=(value:string)=>value.split(" / ")[0];
export default function MemoryAllocationScene({id,values:v,before,after,phase}:Props){
 const {ref,width}=useStageWidth(),p=clamp01(springProgress(phaseBetween(phase,.05,.85))),committed=phase>=.85,current=committed?after:before,w=width-32;
 if(id.startsWith("os-page-")){
  // Final fault count intentionally keeps the last resident state on screen.
  const previous=before.title==="Reference stream"?null:before,latest=after.title==="Total faults"?previous:after,old=previous??before,next=latest??before;
  const frames=layoutCells(Array.from({length:v.capacity},(_,i)=>({id:String(i)})),width,100),boxes=frames.boxes;
  const changed=boxes.find(b=>residentPage(showPage(old,Number(b.id)))!==residentPage(showPage(next,Number(b.id)))),page=after.title.match(/^Reference (\d+)$/)?.[1],pageFrom={x:width/2,y:55};
  const faults=Number(val(current,"Faults")??0),hand=Number(val(current,"Next hand")),handBox=boxes.find(b=>Number(b.id)===hand);
  return <div ref={ref} className="bc-vp-root"><svg viewBox={"0 0 "+width+" "+(frames.height+166)} role="img" aria-label="Resident memory pages and page faults" data-primitive="page-replacement">
   <text x="16" y="24" fontSize="12" fontWeight="750" fill="#7c3aed">PAGE REPLACEMENT · {id.split("-").at(-1)?.toUpperCase()}</text>
   <g transform={"translate("+pageFrom.x+" 55)"}><rect x="-55" y="-15" width="110" height="29" rx="8" fill="#f5f3ff" stroke="#7c3aed"/><text y="4" textAnchor="middle" fill="#4c1d95" fontSize="12" fontWeight="700">{page?"Reference "+page:"Reference stream"}</text></g>
   {boxes.map(b=>{const i=Number(b.id),value=showPage(committed?next:old,i);return <MemoryCell key={b.id} box={b} label={"Frame "+i} value={value} active={committed&&changed?.id===b.id} commitProgress={phaseBetween(phase,.85,1)}/>})}
   {changed&&page&&<FlyingToken from={pageFrom} to={center(changed)} value={page} phase={phase} start={.05} end={.85}/>}
   {handBox&&<PointerCursor from={{x:center(handBox).x,y:handBox.y-2}} to={{x:center(handBox).x,y:handBox.y-2}} phase={1} label="hand" tone="violet"/>}
   <text x="16" y={frames.height+133} fill="#c2410c" fontSize="13" fontWeight="750">Page faults: {faults}</text>
  </svg><p className="bc-vp-help">A loaded page occupies a frame. Hits keep the resident value; a fault may replace it. Full metadata is in the watchers.</p></div>
 }
 const internal=id==="os-internal-waste",coalesce=id==="os-coalesce",external=id==="os-external-holes";
 const sizes=internal?Array.from({length:Math.ceil(v.request/v.block)},()=>v.block):coalesce?[v.a,v.b,v.d]:external?[v.a,Math.max(1,Math.min(v.a,v.b)*.4),v.b]:[v.a,v.b,v.d];
 const total=sizes.reduce((a,b)=>a+b,0),gap=!internal&&!coalesce&&!external?8:0,scale=(w-gap*(sizes.length-1))/total;
 const selected=Number(val(current,"Selected")),a=Number(active(before)?.match(/^Hole (\d+)$/)?.[1]),b=Number(active(after)?.match(/^Hole (\d+)$/)?.[1]);
 const bounds=sizes.map((size,i)=>({x:16+i*gap+sizes.slice(0,i).reduce((a,b)=>a+b,0)*scale,width:size*scale}));
 const coalesced=coalesce&&v.release===1&&(current.title==="Coalesce"||current.title==="Update middle");
 const allocation=internal?current.title!=="Request":Number.isFinite(selected)&&selected>0;
 const from=bounds[a-1],to=bounds[b-1],requestWidth=internal?Math.min(w,v.request*scale):v.request?Math.min(w,v.request*scale):0;
 const final=after.title==="Allocate"&&Number(val(after,"Selected"))>0,goal=bounds[Number(val(after,"Selected"))-1];
 const fly=final&&goal&&!val(before,"Selected"),end={x:goal?goal.x+requestWidth/2:width/2,y:110},origin={x:width/2,y:60};
 const position={x:origin.x+(end.x-origin.x)*p,y:origin.y+(end.y-origin.y)*p};
 return <div ref={ref} className="bc-vp-root"><svg viewBox={"0 0 "+width+" 211"} role="img" aria-label="Contiguous memory allocation" data-primitive="memory-allocation">
 <text x="16" y="24" fontSize="12" fontWeight="750" fill="#c2410c">{internal?"FIXED BLOCK ALLOCATION":coalesce?"ADJACENT FREE SPACE":"CONTIGUOUS FREE REGIONS"}</text>
 {v.request!==undefined&&<g transform={"translate("+(width/2-requestWidth/2)+" 45)"}><rect width={requestWidth} height="27" rx="5" fill="#dbeafe" stroke="#2563eb"/><text x={requestWidth/2} y="17" textAnchor="middle" fontSize="10" fill="#1d4ed8" fontWeight="750">{requestWidth>52?v.request+" units":""}</text></g>}
 {gap>0&&bounds.slice(0,-1).map((box,i)=><rect key={"separator"+i} x={box.x+box.width} y="94" width={gap} height="51" fill="#64748b"/>)}
 {bounds.map((box,i)=>{const occupied=coalesce&&i===1&&!coalesced||external&&i===1,highlight=Number.isFinite(b)&&b===i+1,used=internal&&allocation?Math.min(v.block,Math.max(0,v.request-i*v.block)):0,chosen=allocation&&selected===i+1;
 return <g key={i}><rect x={box.x} y="94" width={box.width} height="51" fill={occupied?"#94a3b8":"#ccfbf1"} stroke={highlight?"#7c3aed":"white"} strokeWidth={highlight?2:1}/>{internal&&used>0&&<rect x={box.x} y="94" width={box.width} height="51" fill="#2563eb" transform={"translate("+box.x+" 0) scale("+used/v.block+" 1) translate("+(-box.x)+" 0)"}/>}
 {chosen&&<rect x={box.x} y="94" width={Math.min(box.width,requestWidth)} height="51" fill="#2563eb"/>}
 {box.width>22&&<text x={box.x+box.width/2} y="124" textAnchor="middle" fontSize="11" fill={occupied||chosen||used>0?"white":"#0f766e"} fontWeight="700">{external&&i===1?"Used":sizes[i]}</text>}
 <title>{occupied?"Occupied":internal?"Allocated block":"Free hole"} · {sizes[i]} units</title></g>})}
 {coalesce&&v.release===1&&committed&&current.title==="Coalesce"&&<rect x="16" y="94" width={w} height="51" rx="5" fill="#14b8a6" opacity=".85"/>}
 {from&&to&&<PointerCursor from={{x:from.x+from.width/2,y:90}} to={{x:to.x+to.width/2,y:90}} phase={p} label="scan" tone="violet"/>}
 {fly&&phase>0&&!committed&&<g transform={"translate("+(position.x-requestWidth/2)+" "+(position.y-13)+")"}><rect width={requestWidth} height="27" rx="5" fill="#2563eb" opacity=".9"/></g>}
 <text x="16" y="170" fill="#475569" fontSize="11">{internal?"Blue = used bytes · remaining allocated tail = waste":coalesce?"Adjacent free regions can merge.":external?"Gray separator is occupied; free holes cannot cross it.":"Each teal region is a separate free hole."}</text>
 <text x="16" y="192" fill="#0f172a" fontSize="12" fontWeight="700">{current.output!==undefined?"Result: "+current.output:"Inspect the current memory state"}</text>
 </svg><p className="bc-vp-help">Region widths represent capacity within this teaching model. Separate holes have explicit boundaries; the intervening occupied regions are not to scale.</p></div>
}
