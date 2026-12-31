import {useEffect, useState} from "react";
import type {PrismView} from "./prismReplay";
import "./percentageScene.css";
type Node = NonNullable<PrismView["nodes"]>[number];
type Edge = NonNullable<PrismView["edges"]>[number];
/** Draw the exact server-provided teaching trace, without grading. */
export default function PercentageScene({nodes,edges}:{nodes:Node[];edges:Edge[]}) {
 const [index,setIndex]=useState(0),[playing,setPlaying]=useState(false),[reducedMotion,setReducedMotion]=useState(false);
 const safeIndex=Math.min(index,Math.max(0,nodes.length-1));
 const active=nodes[safeIndex],edge=edges.find(e=>e.to===safeIndex);
 useEffect(()=>{const query=window.matchMedia("(prefers-reduced-motion: reduce)");const update=()=>setReducedMotion(query.matches);update();query.addEventListener?.("change",update);return ()=>query.removeEventListener?.("change",update);},[]);
 useEffect(()=>{if(!playing||reducedMotion)return;if(safeIndex>=nodes.length-1){setPlaying(false);return;}const timer=window.setTimeout(()=>setIndex(i=>i+1),1700);return ()=>window.clearTimeout(timer);},[playing,reducedMotion,safeIndex,nodes.length]);
 useEffect(()=>{if(reducedMotion)setPlaying(false);},[reducedMotion]);
 if(!active)return null;
 const seek=(value:number)=>{setPlaying(false);setIndex(Math.max(0,Math.min(nodes.length-1,value)));};
 return <section className="ps-scene" aria-label="Changing base visualization">
  <div className="ps-heading"><div><p className="ps-eyebrow">Changing base</p><h3>Follow the amount</h3></div><span className="ps-count">{safeIndex+1} / {nodes.length}</span></div>
  <p className="ps-intro">Each change uses the amount immediately before it.</p>
  <ol className="ps-trace" aria-label="Amount after each change">{nodes.map((node,i)=>{const shown=i<=safeIndex;const scale=Number.isFinite(node.scale)?Math.max(0,Math.min(1,node.scale)):0;return <li key={node.id} className="ps-row" data-state={i===safeIndex?"active":shown?"complete":"future"}><div className="ps-row-head"><span>{node.label}</span><strong>{shown?node.value:"—"}</strong></div><div className="ps-track" aria-hidden="true"><div className="ps-bar" style={{width:shown?`${scale*100}%`:"0%"}}/></div></li>;})}</ol>
  <div className="ps-explanation" aria-live={playing?"off":"polite"}>{edge?<><span className="ps-tag">Current base</span><p><strong>{edge.base}</strong> × <strong>{edge.rate}%</strong> gives a change of <strong>{edge.delta}</strong>.</p><p>The updated amount is <strong>{active.value}</strong>.</p></>:<><span className="ps-tag">Starting point</span><p>The starting amount is <strong>{active.value}</strong>.</p><p>Move forward to see the first change.</p></>}</div>
  <nav className="ps-controls" aria-label="Visualization controls"><button type="button" disabled={safeIndex===0} onClick={()=>seek(safeIndex-1)}>Previous</button>{!reducedMotion&&nodes.length>1&&<button type="button" className="ps-play" onClick={()=>{if(playing)setPlaying(false);else{if(safeIndex===nodes.length-1)setIndex(0);setPlaying(true);}}}>{playing?"Pause":safeIndex===nodes.length-1?"Replay":"Play"}</button>}<button type="button" disabled={safeIndex===nodes.length-1} onClick={()=>seek(safeIndex+1)}>Next change</button><button type="button" className="ps-reset" disabled={safeIndex===0&&!playing} onClick={()=>seek(0)}>Reset</button></nav>
 </section>;
}
