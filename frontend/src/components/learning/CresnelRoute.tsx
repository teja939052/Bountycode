import {useEffect,useState} from "react";
import GuideCreature from "./GuideCreature";
import useReducedMotion from "../../hooks/useReducedMotion";
import {routeWindow,routeMotion} from "../../utils/cresnelContext.mjs";
import "./cresnelGuide.css";
type CresnelRouteProps = {
 titles:string[];
 current:number;
 routeLabel?:string;
 routeKind?:"steps"|"seven-beat";
};

export default function CresnelRoute({titles,current,routeLabel="Sequential learning route",routeKind="steps"}:CresnelRouteProps){
 const reducedMotion=useReducedMotion();
 const signature=JSON.stringify(titles);
 const [position,setPosition]=useState(()=>({signature,index:current,direction:"still",animate:false}));
 useEffect(()=>{setPosition(old=>{const move=old.signature===signature?routeMotion(old.index,current,titles.length):{direction:"still",animate:false};return {signature,index:current,...move}})},[signature,current,titles.length]);
 const visualIndex=position.signature===signature?position.index:current;
 const visual=routeWindow(titles,visualIndex);
 const route=routeWindow(titles,current);
 if(!route||!visual)return null;
 return <section className="cresnel-route" aria-label={routeLabel} data-route-kind={routeKind} data-reduced-motion={reducedMotion?"true":"false"}>
  <div className="cresnel-route-heading"><span>YOUR ROUTE</span><span>Step {route.index+1} of {route.total}</span></div>
  <div className="cresnel-route-track" aria-hidden="true" data-animate={position.signature===signature&&position.animate&&!reducedMotion} data-direction={position.direction}>
   <div className="cresnel-route-line"/><div className="cresnel-route-fill" style={{width:visual.progress+"%"}}/>
   {titles.length<=12&&titles.map((_,i)=><i key={i} className="cresnel-route-node" data-reached={i<=visualIndex} style={{left:(titles.length===1?0:100*i/(titles.length-1))+"%"}}/>)}
   <div className="cresnel-route-bird" style={{left:visual.progress+"%"}}><GuideCreature state="idle"/></div>
  </div>
  <div className="cresnel-route-labels">
   <div><small>Previous</small><span>{route.previous??"Starting point"}</span></div>
   <div><small>Here</small><strong aria-current="step">{route.current}</strong></div>
   <div><small>Next in sequence</small><span>{route.next??"Finish this stage"}</span></div>
  </div>
 </section>;
}
