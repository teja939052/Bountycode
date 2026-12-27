import {useEffect,useRef,useState} from "react";
import type {Frame} from "./contracts";
type Viewer={update:(cells:Frame["cells"],active?:string)=>void;dispose:()=>void};
export default function SpatialMemory({cells,active}:{cells:Frame["cells"];active?:string}){
 const host=useRef<HTMLDivElement>(null),viewer=useRef<Viewer|null>(null),latest=useRef({cells,active}),[failed,setFailed]=useState(false);
 latest.current={cells,active};
 useEffect(()=>{let live=true;setFailed(false);
  import("./memorySpatial.js").then(async m=>{
   if(!live||!host.current)return;
   const scene=await m.createMemoryScene(host.current,()=>live,()=>{if(live)setFailed(true)});
   if(!live){scene?.dispose();return}
   if(!scene){setFailed(true);return}
   viewer.current=scene;scene.update(latest.current.cells,latest.current.active);
  }).catch(()=>{if(live)setFailed(true)});
  return()=>{live=false;viewer.current?.dispose();viewer.current=null};
 },[]);
 useEffect(()=>{viewer.current?.update(cells,active)},[cells,active]);
 return <section className="bc-aq-spatial"><p className="text-sm font-medium">Memory lockers · illustrative model, not literal physical memory layout</p><div ref={host} aria-hidden="true"/>{failed&&<p role="status" className="text-xs">3D unavailable. The complete 2D state above remains usable.</p>}<p className="text-xs">{cells.map(c=>c.label+": "+c.value).join(" · ")}</p></section>
}
