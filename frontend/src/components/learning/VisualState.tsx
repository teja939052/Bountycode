import type {Frame} from "./foundation-labs/contracts";
import "./foundation-labs/foundationVisual.css";
type Props={cells:Frame["cells"];layout?:Frame["layout"];output?:string;label?:string};
/** One accessible presentation primitive for authored, immutable state snapshots. */
export default function VisualState({cells,layout="array",output,label="Illustrative state"}:Props){
 return <div className="foundation-state overflow-x-auto p-3" data-layout={layout} aria-label={label} aria-live="polite">
  <div className="foundation-cells min-w-full gap-2">{cells.map((cell,i)=>{
   const status=cell.status??(cell.active?"active":"idle");
   return <div key={cell.label+":"+i} data-status={status} className="foundation-cell relative p-2 motion-safe:transition-colors motion-safe:duration-300">
    <div className="break-words font-mono text-[11px]">{cell.label}</div>
    <strong className="mt-2 block break-words text-base">{cell.value}</strong>
    <span className="block text-[10px]">{status==="match"?"MATCH":status==="active"?"ACTIVE":status==="checked"?"CHECKED":"\u00a0"}</span>
   </div>
  })}</div>
  {!cells.length&&<p className="py-4 text-center text-sm">Empty state</p>}
  {output!==undefined&&<p className="foundation-output mt-3 p-2 font-mono text-sm whitespace-pre-wrap break-words">Output: {output}</p>}
 </div>
}
