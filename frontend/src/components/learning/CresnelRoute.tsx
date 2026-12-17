import GuideCreature from "./GuideCreature";
import {routeWindow} from "../../utils/cresnelContext.mjs";
import "./cresnelGuide.css";
export default function CresnelRoute({titles,current}:{titles:string[];current:number}){
 const route=routeWindow(titles,current);
 if(!route)return null;
 return <section className="cresnel-route" aria-label="Sequential learning route">
  <div className="cresnel-route-heading"><span>YOUR ROUTE</span><span>Step {route.index+1} of {route.total}</span></div>
  <div className="cresnel-route-track" aria-hidden="true">
   <div className="cresnel-route-line"/><div className="cresnel-route-fill" style={{width:route.progress+"%"}}/>
   {titles.length<=12&&titles.map((_,i)=><i key={i} className="cresnel-route-node" data-reached={i<=current} style={{left:(titles.length===1?0:100*i/(titles.length-1))+"%"}}/>)}
   <div className="cresnel-route-bird" style={{left:route.progress+"%"}}><GuideCreature state="idle"/></div>
  </div>
  <div className="cresnel-route-labels">
   <div><small>Previous</small><span>{route.previous??"Starting point"}</span></div>
   <div aria-current="step"><small>Here</small><strong>{route.current}</strong></div>
   <div><small>Next in sequence</small><span>{route.next??"Finish this stage"}</span></div>
  </div>
 </section>;
}
