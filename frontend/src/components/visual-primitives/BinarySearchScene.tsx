import type {Frame,Prediction} from "../learning/foundation-labs/contracts";
import {valueAt} from "../learning/foundation-labs/sceneModel";
import {COMMIT_PHASE} from "../learning/foundation-labs/simulationTrace";
import {layoutCells,phaseBetween,upper,type CellBox} from "./geometry";
import MemoryCell from "./MemoryCell";
import PointerCursor from "./PointerCursor";
import SpotlightMask from "./SpotlightMask";
import {useStageWidth} from "./useStageWidth";
import "./visualPrimitives.css";
type Props={before:Frame;after:Frame;prediction?:Prediction;phase:number;pending?:Prediction;choice:string|null;onChoose:(s:string)=>void;ghost:{choice:string;actual:string;target:string;visual?:import("../learning/foundation-labs/contracts").VisualTarget}|null};
export default function BinarySearchScene({before,after,phase,pending,choice,onChoose,ghost}:Props){
 const {ref,width}=useStageWidth(),cells=before.cells.filter(c=>/^\[\d+\]$/.test(c.label)),base=layoutCells(cells.map(c=>({id:c.label})),width,110);
 // Extra lanes are derived from the row layout, not viewport coordinates.
 const boxes=base.boxes.map(b=>({...b,y:b.y+Math.round((b.y-110)/129)*60}));
 const height=Math.max(215,...boxes.map(b=>b.y+b.height+24)),current=phase>=COMMIT_PHASE?after:before;
 const byId=(id:string)=>boxes.find(b=>b.id===id);
 const anchor=(b:CellBox,lane:number)=>({x:upper(b).x,y:b.y-4-lane*25});
 const bound=(frame:Frame,name:string)=>{const raw=valueAt(frame,name);const n=raw===undefined||raw==="—"?NaN:Number(raw);return Number.isInteger(n)?byId("["+n+"]"):undefined};
 const active=after.focus?.activeIds??[],eliminated=after.focus?.eliminatedIds??[];
 return <div ref={ref} className="bc-vp-root"><svg viewBox={"0 0 "+width+" "+height} role={pending?.visualTargets?.length?"group":"img"} aria-label="Binary search bounds and midpoint">
 <text x={width/2} y="20" textAnchor="middle" fontSize="12" fill="#475569" fontWeight="700">TARGET {valueAt(current,"target")} · SORTED ARRAY</text>
 <SpotlightMask ids={cells.map(c=>c.label)} activeIds={active} eliminatedIds={eliminated} previous={before.focus} phase={phase}>{id=>{const b=byId(id)!,c=cells.find(x=>x.label===id)!,target=pending?.visualTargets?.find(t=>t.kind==="cell"&&t.target===id);return <MemoryCell box={b} label={id} value={c.value} active={current.output!==undefined&&current.output===id.slice(1,-1)} selected={!!target&&choice===target.choice} ghost={ghost?.visual?.target===id} onSelect={target?()=>onChoose(target.choice):undefined} selectLabel={"Select index "+id.slice(1,-1)}/>}}</SpotlightMask>
 {(["low","mid","high"] as const).map((name,lane)=>{const a=bound(before,name),b=bound(after,name);if(!a&&!b)return null;if(!b&&phase>=COMMIT_PHASE)return null;if(!a&&phase<=0)return null;const from=anchor(a??b!,lane),to=anchor(b??a!,lane);return <PointerCursor key={name} from={from} to={to} phase={phaseBetween(phase,.05,.85)} label={name} tone={name==="mid"?"blue":name==="low"?"slate":"violet"}/>})}
 </svg><p className="bc-vp-help">Faded cells are no longer candidates. Pointers show indices, not values. Bounds: {valueAt(current,"low")}–{valueAt(current,"high")}.</p></div>
}
