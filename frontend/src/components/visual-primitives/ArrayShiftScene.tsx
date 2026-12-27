import type {Frame} from "../learning/foundation-labs/contracts";
import {layoutCells,center,phaseBetween} from "./geometry";
import {useStageWidth} from "./useStageWidth";
import MemoryCell from "./MemoryCell";
import FlyingToken from "./FlyingToken";
import PointerCursor from "./PointerCursor";
import "./visualPrimitives.css";
export const arrayShiftSceneIds=Object.freeze(["beginner-shift-insert","beginner-indexed-write"]);
export default function ArrayShiftScene({id,before,after,phase}:{id:string;before:Frame;after:Frame;phase:number}){
 const {ref,width}=useStageWidth(),commit=phase>=.85,current=commit?after:before,layout=layoutCells(before.cells.map(c=>({id:c.label})),width,82),boxes=layout.boxes,height=layout.height+118;
 const target=after.cells.find(c=>c.active),old=before.cells.find(c=>c.active),box=boxes.find(b=>b.id===target?.label),prior=boxes.find(b=>b.id===old?.label),shift=Number(after.title.match(/^Shift into (\d+)$/)?.[1]),source=Number.isInteger(shift)&&shift>0?boxes.find(b=>b.id==="slot "+(shift-1)):undefined;
 return <div ref={ref} className="bc-vp-root"><svg viewBox={"0 0 "+width+" "+height} data-primitive="array-shift" role="img" aria-label="Indexed storage and value movement">
 <text x="16" y="24" fontSize="12" fontWeight="750" fill="#2563eb">{id==="beginner-shift-insert"?"SHIFT THE SUFFIX FROM RIGHT TO LEFT":"READ AND OVERWRITE"}</text>
 {boxes.map(b=>{const cell=current.cells.find(c=>c.label===b.id);return cell?<MemoryCell key={b.id} box={b} label={cell.label} value={cell.value} active={commit&&!!cell.active} commitProgress={phaseBetween(phase,.85,1)}/>:null})}
 {box&&<PointerCursor from={{x:center(prior??box).x,y:(prior??box).y-2}} to={{x:center(box).x,y:box.y-2}} phase={phaseBetween(phase,.05,.85)} label="index"/>}
 {source&&box&&<FlyingToken from={center(source)} to={center(box)} value={before.cells.find(c=>c.label===source.id)?.value??""} phase={phase} start={.05} end={.85}/>}
 </svg><p className="bc-vp-help">The source value remains in its slot during a copy. The destination changes only at the committed step.</p></div>
}
