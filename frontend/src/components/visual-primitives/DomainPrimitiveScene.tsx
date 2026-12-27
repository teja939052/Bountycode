import type {Frame,Prediction,VisualTarget} from "../learning/foundation-labs/contracts";
import {trackIndex,valueAt} from "../learning/foundation-labs/sceneModel";
import {COMMIT_PHASE} from "../learning/foundation-labs/simulationTrace";
import {center,upper,layoutCells,phaseBetween,type Point,type CellBox} from "./geometry";
import MemoryCell from "./MemoryCell";
import FlyingToken from "./FlyingToken";
import PointerCursor from "./PointerCursor";
import {useStageWidth} from "./useStageWidth";
import "./visualPrimitives.css";
type Ghost={choice:string;actual:string;target:string;visual?:VisualTarget}|null;
export type PrimitiveSceneProps={kind:"memory"|"track"|"accumulator";before:Frame;after:Frame;prediction?:Prediction;phase:number;pending?:Prediction;choice:string|null;onChoose:(s:string)=>void;ghost:Ghost};
const indexed=(s:string)=>/^\[\d+\]$/.test(s);
const clean=(s:string)=>s.replace(/ ✓$/,"");
const pointerAnchor=(b:CellBox):Point=>({x:upper(b).x,y:b.y-2});
const lookup=(boxes:CellBox[],id:string|undefined)=>boxes.find(b=>b.id===id);
function ComputeUnit({x,y,width,label,detail}:{x:number;y:number;width:number;label:string;detail:string}){
 return <g transform={"translate("+x+" "+y+")"}><rect x={-width/2+2} y="-26" width={width} height="58" rx="13" fill="#E2E8F0"/><rect x={-width/2} y="-30" width={width} height="58" rx="13" fill="white" stroke="#CBD5E1"/><text textAnchor="middle" y="-9" fill="#475569" fontSize="11" fontWeight="700">{label}</text><text textAnchor="middle" y="14" fill="#1D4ED8" fontWeight="800" fontSize="16">{detail}</text></g>
}
export default function DomainPrimitiveScene({kind,before,after,prediction:q,phase:p,pending,choice,onChoose,ghost}:PrimitiveSceneProps){
 const {ref,width:w}=useStageWidth(),committed=p>=COMMIT_PHASE,visible=committed?after:before,impact=phaseBetween(p,COMMIT_PHASE,1);
 const memory=kind==="memory",acc=kind==="accumulator",indexedCells=before.cells.filter(c=>indexed(c.label)),primary=memory?before.cells:indexedCells;
 const boundary=kind==="track"&&before.cells.some(c=>c.label==="Next index"),endIndex=indexedCells.length;
 const items=[...primary.map(c=>({id:c.label,bytes:c.bytes})),...(boundary?[{id:"__end__"}]:[])];
 const layout=layoutCells(items,w,memory?122:65),bottom=(memory?122:65)+layout.height;
 const primaryBoxes=layout.boxes,summaryCells=memory?[]:before.cells.filter(c=>!indexed(c.label));
 const unit={x:w/2,y:acc?bottom+63:62},summaryTop=acc?bottom+135:bottom+45;
 const summary=layoutCells(summaryCells.map(c=>({id:c.label,bytes:c.bytes})),w,summaryTop);
 const allBoxes=[...primaryBoxes,...summary.boxes],height=Math.max(memory?bottom+25:summaryTop+summary.height+22,190);
 const src=lookup(allBoxes,q?.source),dest=lookup(allBoxes,q?.target),old=q?valueAt(before,q.target):undefined,fresh=q?valueAt(after,q.target):undefined;
 const input=src?clean(valueAt(before,src.id)??""):q?.operation==="write"?fresh:undefined;
 const sourcePoint=src?center(src):unit,destinationPoint=dest?center(dest):unit;
 const previousIndex=indexedCells.reduce((last,c,i)=>c.value.includes("✓")?i:last,-1),nextIndex=trackIndex(q);
 const prior=primaryBoxes[previousIndex],next=primaryBoxes[nextIndex],end=boundary?lookup(primaryBoxes,"__end__"):undefined;
 // A final failed condition does not visit another element; only a declared exclusive bound gets an end marker.
 const pointerTarget=next??(q?.operation==="stop"&&q.target==="Next index"?end:undefined)??prior;
 const pointerFrom=prior?pointerAnchor(prior):pointerTarget?{x:pointerAnchor(pointerTarget).x,y:pointerAnchor(pointerTarget).y-14}:undefined;
 const pointerTo=pointerTarget?pointerAnchor(pointerTarget):undefined;
 const targetPending=(id:string)=>pending?.visualTargets?.find(t=>t.kind==="cell"&&t.target===id);
 const renderCell=(box:CellBox)=>{
  if(box.id==="__end__")return <MemoryCell key={box.id} box={box} label={"["+endIndex+"]"} value="END" boundary/>;
  const cell=visible.cells.find(c=>c.label===box.id)??before.cells.find(c=>c.label===box.id);if(!cell)return null;
  const target=targetPending(box.id),mutated=!!q&&committed&&box.id===q.target&&valueAt(before,box.id)!==valueAt(after,box.id);
  return <MemoryCell key={box.id} box={box} label={cell.label} value={clean(cell.value)} address={cell.address} bytes={cell.bytes} active={mutated} visited={cell.value.includes("✓")} commitProgress={impact} selected={!!target&&choice===target.choice} ghost={ghost?.visual?.kind==="cell"&&ghost.visual.target===box.id} onSelect={target?()=>onChoose(target.choice):undefined}/>;
 };
 const moveValue=!!q&&!!dest&&(memory||acc)&&["copy","write","calculate"].includes(q.operation);
 const showResult=moveValue&&p>=.40;
 const unitDetail=acc&&q&&input!==undefined?showResult?old+" + "+input+" = "+fresh:old+" + "+input:showResult?fresh??"—":input??"Awaiting input";
 return <div className="bc-vp-root" ref={ref}><svg viewBox={"0 0 "+w+" "+height} width="100%" height={height} preserveAspectRatio="xMidYMid meet" role={pending?.visualTargets?.length?"group":"img"} aria-label={memory?"Named memory slots":acc?"Running sum with array cursor":"Array iteration track"}>
 <text x={w/2} y="22" textAnchor="middle" fill="#475569" fontSize="11" fontWeight="750" letterSpacing=".7">{memory?"READ · COMPUTE · WRITE":acc?"READ ITEM · ADD · STORE":"ITERATION TRACK"}</text>
 {memory&&<ComputeUnit x={unit.x} y={unit.y} width={Math.min(210,w-40)} label={q?.operation==="copy"?"COPY VALUE":"VALUE / CALCULATION"} detail={unitDetail}/>}
 {primaryBoxes.map(renderCell)}
 {(!memory&&indexedCells.length===0)&&<text x={w/2} y="47" textAnchor="middle" fontSize="13" fill="#475569">Empty input</text>}
 {acc&&<ComputeUnit x={unit.x} y={unit.y} width={Math.min(240,w-40)} label="ADD TO RUNNING TOTAL" detail={unitDetail}/>}
 {summary.boxes.map(renderCell)}
 {pointerFrom&&pointerTo&&!memory&&<PointerCursor from={pointerFrom} to={pointerTo} phase={q?phaseBetween(p,0,.20):1} label={nextIndex>=0?"i = "+nextIndex:previousIndex>=0?"i = "+previousIndex:"end"}/>}
 {moveValue&&<>{src&&input!==undefined&&<FlyingToken from={sourcePoint} to={unit} value={input} phase={p} start={acc ? .20 : 0} end={.40}/>}<FlyingToken from={unit} to={destinationPoint} value={fresh??"—"} phase={p} start={.43} end={COMMIT_PHASE}/></>}
 {ghost&&!ghost.visual&&dest&&committed&&<g transform={"translate("+center(dest).x+" "+(dest.y-12)+")"}><rect x="-58" y="-18" width="116" height="24" rx="7" fill="white" stroke="#B45309" strokeDasharray="5 4"/><text textAnchor="middle" y="-2" fontSize="11" fill="#92400E">Guess: {ghost.choice.slice(0,12)}</text></g>}
 </svg>{pending?.visualTargets?.length?<p className="bc-vp-help">Select a memory slot in the diagram or use the answer options.</p>:null}{kind==="track"&&<p className="bc-vp-help">Shaded cells have been inspected. END is a boundary, not an array element.</p>}</div>
}
