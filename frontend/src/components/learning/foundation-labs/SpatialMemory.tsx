import {useEffect,useRef,useState} from "react";
import type {Frame} from "./contracts";
export default function SpatialMemory({cells,active}:{cells:Frame["cells"];active?:string}){
 const host=useRef<HTMLDivElement>(null),[failed,setFailed]=useState(false);
 useEffect(()=>{let live=true,dispose:undefined|(()=>void);setFailed(false);
  import("./memorySpatial.js").then(async m=>{if(!live||!host.current)return;const cleanup=await m.renderMemory(host.current,cells,active,()=>live);if(live){if(!cleanup)setFailed(true);else dispose=cleanup}else cleanup?.()}).catch(()=>{if(live)setFailed(true)});
  return()=>{live=false;dispose?.()};
 },[cells,active]);
 return <section className="bc-aq-spatial"><p className="text-sm font-medium">Memory lockers · illustrative model, not literal physical memory layout</p><div ref={host} aria-hidden="true"/>{failed&&<p role="status" className="text-xs">3D unavailable. The complete 2D state above remains usable.</p>}<p className="text-xs">{cells.map(c=>c.label+": "+c.value).join(" · ")}</p></section>
}
