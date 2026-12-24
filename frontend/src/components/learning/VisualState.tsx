import {useId} from "react";
import type {Frame,LabVisual} from "./foundation-labs/contracts";
import "./foundation-labs/foundationVisual.css";
type Props={cells:Frame["cells"];layout?:Frame["layout"];output?:string;label?:string;visual?:LabVisual};
/** One accessible presentation primitive for authored, immutable state snapshots. */
export default function VisualState({cells,layout="array",output,label="Illustrative state",visual}:Props){
 return <div className="foundation-state overflow-x-auto p-3" data-layout={layout} aria-label={label} aria-live="polite">
  {visual&&<LabGraphic visual={visual}/>}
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

function LabGraphic({visual}:{visual:LabVisual}){
 if(visual.kind==="network")return <NetworkGraphic visual={visual}/>;
 if(visual.kind==="bars"){
  const max=Math.max(1,...visual.bars.map(item=>Math.abs(item.value)));
  return <div className="fv-graphic" aria-label="Proportional value bars">{visual.bars.map(item=><div key={item.label} className="fv-bar-row"><span>{item.label}: {Number(item.value.toFixed(4))}</span><div className="fv-bar-track"><div className="fv-bar-fill" style={{width:Math.abs(item.value)/max*100+"%"}}/></div></div>)}</div>;
 }
 if(visual.kind==="clock"){
  return <div className="fv-graphic"><div className="fv-clock" role="img" aria-label={`Clock face; hour hand ${visual.hour} degrees and minute hand ${visual.minute} degrees clockwise from 12`}>
   {Array.from({length:12},(_,i)=><span aria-hidden="true" className="fv-clock-number" key={i} style={{left:50+41*Math.sin(i*Math.PI/6)+"%",top:50-41*Math.cos(i*Math.PI/6)+"%"}}>{i||12}</span>)}
   <span aria-hidden="true" className="fv-clock-hand fv-clock-hour" style={{transform:`translateX(-50%) rotate(${visual.hour}deg)`}}/>
   <span aria-hidden="true" className="fv-clock-hand fv-clock-minute" style={{transform:`translateX(-50%) rotate(${visual.minute}deg)`}}/>
   <span aria-hidden="true" className="fv-clock-center"/>
  </div></div>;
 }
 if(visual.kind==="coordinates"){
  const {x,y,extent}=visual,e=Math.max(1,extent);
  return <div className="fv-graphic"><div className="fv-plane" role="img" aria-label={`Coordinates (${x}, ${y}); center is origin; right is east and up is north`}><span className="fv-axis-x"/><span className="fv-axis-y"/><span className="fv-origin"/><span className="fv-marker" style={{left:50+x/e*44+"%",top:50-y/e*44+"%"}}/></div><p className="text-center text-xs">Position ({x}, {y}) · east / north</p></div>;
 }
 const max=Math.max(1,visual.width,visual.height);
 return <div className="fv-graphic" aria-label={`${visual.shape}: width ${visual.width}, height ${visual.height}`}><div className="fv-shape-wrap"><div className={"fv-shape "+visual.shape} style={{width:visual.width/max*120+"px",height:visual.height/max*120+"px"}}/></div><p className="text-center text-xs">{visual.shape} · {visual.width} × {visual.height}{visual.shape==="cube"?" × "+visual.width:""}</p></div>;
}


// A single responsive graph primitive for pointers, heaps, traversals and graph algorithms.
// Text state cells remain available for nonvisual learners and exact dry-run inspection.
function NetworkGraphic({visual}:{visual:Extract<LabVisual,{kind:"network"}>}){
 const marker=useId().replace(/:/g,"");
 const nodes=new Map(visual.nodes.map(n=>[n.id,n]));
 const description=visual.nodes.map(n=>n.label+(n.status?" ("+n.status+")":"")).join(", ")+"; links: "+visual.edges.map(e=>e.from+(visual.directed?" to ":" adjacent to ")+e.to).join(", ");
 return <div className="fv-graphic"><svg viewBox="0 0 360 210" className="mx-auto block w-full max-w-lg" role="img" aria-label={description}>
  <defs><marker id={marker} markerWidth="7" markerHeight="7" refX="6" refY="3.5" orient="auto"><path d="M0 0 L7 3.5 L0 7 Z" fill="currentColor"/></marker></defs>
  {visual.edges.map((e,i)=>{const a=nodes.get(e.from),b=nodes.get(e.to);if(!a||!b)return null;
   const dx=b.x-a.x,dy=b.y-a.y,len=Math.hypot(dx,dy);if(len===0)return <path key={i} d={`M ${a.x-12} ${a.y-12} C ${a.x-45} ${a.y-55}, ${a.x+45} ${a.y-55}, ${a.x+12} ${a.y-12}`} fill="none" stroke="currentColor" strokeWidth="1.8" markerEnd={visual.directed?`url(#${marker})`:undefined}/>;
   const ux=dx/len,uy=dy/len;const reverse=visual.directed&&visual.edges.some(v=>v.from===e.to&&v.to===e.from);
   const bend=reverse?15:0;
   const path=`M ${a.x+ux*18} ${a.y+uy*18} Q ${(a.x+b.x)/2-uy*bend} ${(a.y+b.y)/2+ux*bend} ${b.x-ux*22} ${b.y-uy*22}`;
   return <path key={e.from+":"+e.to+":"+i} d={path} fill="none" stroke="currentColor" strokeWidth="1.8" opacity=".7" markerEnd={visual.directed?`url(#${marker})`:undefined}/>;
  })}
  {visual.nodes.map(n=><g key={n.id} transform={`translate(${n.x} ${n.y})`} className="fv-network-node" data-status={n.status??"idle"}>
   <circle r="17" strokeWidth="2"/><text textAnchor="middle" dominantBaseline="central" fontSize="11" fontWeight="600">{n.label}</text>
  </g>)}
 </svg></div>;
}
