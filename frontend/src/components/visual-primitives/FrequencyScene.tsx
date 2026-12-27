import type {Frame} from "../learning/foundation-labs/contracts";
import {layoutCells,center} from "./geometry";
import {useStageWidth} from "./useStageWidth";
import MemoryCell from "./MemoryCell";
import FlyingToken from "./FlyingToken";
import "./visualPrimitives.css";
export default function FrequencyScene({values,before,after,phase}:{values:Record<string,number>;before:Frame;after:Frame;phase:number}){
 const {ref,width}=useStageWidth(),cur=phase>=.85?after:before,source=[values.first,1,2,4,1,2].slice(0,values.length),layout=layoutCells(Array.from({length:5},(_,i)=>({id:"key "+i})),width,104),key=after.title.match(/^Visit key (\d+)$/)?.[1],target=layout.boxes.find(b=>b.id==="key "+key),sw=(width-32)/Math.max(1,source.length);
 return <div ref={ref} className="bc-vp-root"><svg viewBox={"0 0 "+width+" "+(layout.height+153)} role="img" aria-label="Direct addressing frequency array" data-primitive="frequency-array">
 <text x="16" y="23" fontSize="12" fill="#7c3aed" fontWeight="750">INPUT STREAM → COUNTER BY KEY</text>
 {source.map((n,i)=><g key={i}><rect x={16+i*sw} y="42" width={sw-5} height="28" rx="6" fill="#f5f3ff" stroke="#c4b5fd"/><text x={16+i*sw+(sw-5)/2} y="60" fontSize="12" fill="#5b21b6" textAnchor="middle">{n}</text></g>)}
 {!source.length&&<text x="16" y="60" fontSize="12" fill="#475569">Empty stream</text>}
 {layout.boxes.map(b=>{const c=cur.cells.find(c=>c.label===b.id);return <MemoryCell key={b.id} box={b} label={b.id} value={c?.value??"0"} active={!!c?.active&&phase>=.85}/>})}
 {target&&before!==after&&<FlyingToken from={{x:width/2,y:82}} to={center(target)} value={key!} phase={phase} start={.05} end={.85}/>}
 <text x="16" y={layout.height+132} fontSize="12" fill="#475569">{cur.output!==undefined?"Frequency of key "+values.target+": "+cur.output:cur.title}</text>
 </svg><p className="bc-vp-help">Only the counter addressed by the incoming key increases. This bounded example uses direct addressing, not collision-based hashing.</p></div>
}
