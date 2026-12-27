import type {Frame} from "../learning/foundation-labs/contracts";
import {clamp01,phaseBetween,springProgress,layoutCells,center} from "./geometry";
import {useStageWidth} from "./useStageWidth";
import MemoryCell from "./MemoryCell";
import PointerCursor from "./PointerCursor";
import FlyingToken from "./FlyingToken";
import SpotlightMask from "./SpotlightMask";
import "./visualPrimitives.css";
export const algorithmSceneIds=Object.freeze(["stable-zero-compaction","count-pairs-below","dutch-flag-regions","max-flip-window","equilibrium-scan","kadane-ending","nonadjacent-choice","remainder-pairs","balance-prefix","distinct-windows","blocked-paths","descending-search","integer-root","subset-partition","weighted-prefix","linear-search"]);
type Props={id:string;before:Frame;after:Frame;phase:number;initial:Frame;values:Record<string,number>};
type Cell=Frame["cells"][number];
const value=(f:Frame,k:string)=>f.cells.find(c=>c.label===k)?.value;
const short=(s:string,n:number)=>s.length>n?s.slice(0,n-1)+"…":s;
export default function AlgorithmTrackScene({id,before,after,phase,initial,values}:Props){
 const {ref,width}=useStageWidth(),p=clamp01(springProgress(phaseBetween(phase,.05,.85))),done=phase>=.85,cur=done?after:before;
 const select=(f:Frame)=>id==="dutch-flag-regions"?f.cells.filter(c=>/region|^unknown /.test(c.label)):f.cells.filter(c=>/^index \d+$|^\(\d+,\d+\)$/.test(c.label));
 const a=select(before),b=select(after),seed=select(initial),old=a.length?a:seed,next=b.length?b:old,display=done?next:old;
 const count=Math.max(old.length,next.length),grid=id==="blocked-paths",gw=(width-48)/3;
 const normal=layoutCells(Array.from({length:count},(_,i)=>({id:String(i)})),width,78);
 const boxes=grid?Array.from({length:count},(_,i)=>({id:String(i),x:24+(i%3)*gw,y:76+Math.floor(i/3)*80,width:gw-12,height:65})):normal.boxes;
 const focus=(cells:Cell[])=>cells.flatMap((c,i)=>c.active||c.status==="active"||c.status==="match"?[String(i)]:[]);
 const previousFocus=focus(old),nextFocus=focus(next),oldIndex=Number(previousFocus[0]),newIndex=Number(nextFocus[0]);
 const eliminated=(f:Frame)=>id==="descending-search"&&value(f,"lo")!==undefined&&value(f,"hi")!==undefined?boxes.filter(b=>Number(b.id)<Number(value(f,"lo"))||Number(b.id)>Number(value(f,"hi"))).map(b=>b.id):[];
 const metrics=cur.cells.filter(c=>!select(cur).includes(c)),metricStart=Math.max(96,...boxes.map(b=>b.y+b.height+26)),cols=Math.max(1,Math.floor((width-24)/134)),mw=(width-24)/cols,height=metricStart+Math.max(1,Math.ceil(metrics.length/cols))*48+16;
 if(id==="integer-root"){
  const lo=Number(value(cur,"lo")??1),hi=Number(value(cur,"hi")??values.x),candidate=Number(value(cur,"candidate")),max=Math.max(1,values.x),scale=(width-44)/max;
  return <div ref={ref} className="bc-vp-root"><svg viewBox={"0 0 "+width+" 192"} data-primitive="algorithm-track" role="img" aria-label="Monotonic integer search interval"><text x="16" y="24" fontSize="12" fontWeight="750" fill="#7c3aed">SEARCH THE FEASIBLE BOUNDARY</text><rect x="22" y="79" width={width-44} height="23" rx="6" fill="#e2e8f0"/>{hi>=lo&&<rect x={22+lo*scale} y="79" width={Math.max(1,(hi-lo)*scale)} height="23" rx="5" fill="#c4b5fd"/>}{Number.isFinite(candidate)&&<g transform={"translate("+(22+candidate*scale)+" 74)"}><path d="M-5 -8 H5 L0 0Z" fill="#2563eb"/><text y="-14" textAnchor="middle" fill="#1d4ed8" fontSize="11">candidate {candidate}</text></g>}<text x="22" y="120" fontSize="11" fill="#475569">0</text><text x={width-22} y="120" textAnchor="end" fontSize="11" fill="#475569">{max}</text><text x="22" y="153" fill="#334155" fontSize="13">Best feasible: {value(cur,"best")??cur.output??"0"}</text></svg></div>
 }
 const move=id==="stable-zero-compaction"?Number(after.title.match(/^Read (\d+)$/)?.[1]):NaN,write=Number(value(before,"write")),source=boxes[move],dest=boxes[write],copied=source&&dest&&old[move]?.value!=="0"&&value(after,"write")!==value(before,"write");
 return <div ref={ref} className="bc-vp-root"><svg viewBox={"0 0 "+width+" "+Math.max(160,height)} role="img" aria-label="Algorithm state and active positions" data-primitive="algorithm-track">
 <text x="16" y="24" fontSize="12" fontWeight="750" fill="#6d28d9">{grid?"GRID PATH STATE":id==="dutch-flag-regions"?"THREE PARTITIONS":id.includes("window")?"WINDOW TRACK":id.includes("prefix")?"PREFIX STATE":"ALGORITHM TRACE"}</text>
 <SpotlightMask ids={boxes.map(b=>b.id)} activeIds={nextFocus} eliminatedIds={eliminated(after)} previous={{activeIds:previousFocus,eliminatedIds:eliminated(before)}} phase={phase}>{key=>{const i=Number(key),box=boxes[i],c=display[i];if(!c)return null;return grid?<g><rect x={box.x} y={box.y} width={box.width} height={box.height} rx="8" fill={c.value==="blocked"?"#334155":c.active?"#ddd6fe":"#f8fafc"} stroke={c.active?"#7c3aed":"#cbd5e1"}/><text x={box.x+box.width/2} y={box.y+25} textAnchor="middle" fill={c.value==="blocked"?"white":"#334155"} fontSize="12" fontWeight="700">{c.label}</text><text x={box.x+box.width/2} y={box.y+44} textAnchor="middle" fill={c.value==="blocked"?"white":"#475569"} fontSize="11">{c.value}</text></g>:<MemoryCell box={box} label={id==="dutch-flag-regions"?"["+i+"] "+c.label:c.label} value={c.value} active={done&&nextFocus.includes(key)} visited={c.status==="checked"} commitProgress={phaseBetween(phase,.85,1)}/>}}</SpotlightMask>
 {boxes[newIndex]&&<PointerCursor from={{x:center(boxes[oldIndex]??boxes[newIndex]).x,y:(boxes[oldIndex]??boxes[newIndex]).y-2}} to={{x:center(boxes[newIndex]).x,y:boxes[newIndex].y-2}} phase={p} label="focus" tone="violet"/>}
 {copied&&<FlyingToken from={center(source)} to={center(dest)} value={old[move].value} phase={phase} start={.05} end={.85}/>}
 {metrics.map((c,i)=>{const x=12+i%cols*mw,y=metricStart+Math.floor(i/cols)*48;return <g key={c.label+":"+i} transform={"translate("+x+" "+y+")"}><rect width={mw-7} height="40" rx="6" fill={c.active?"#ede9fe":"#f8fafc"} stroke="#cbd5e1"/><text x="7" y="14" fontSize="10" fill="#64748b">{short(c.label,Math.max(8,Math.floor(mw/6)))}</text><text x="7" y="29" fontSize="13" fontWeight="750" fill="#334155">{short(c.value,Math.max(8,Math.floor(mw/7)))}</text><title>{c.label+": "+c.value}</title></g>})}
 </svg><p className="bc-vp-help">Positions and state values follow the actual trace. The focus marker denotes an authored inspected position.</p></div>
}
