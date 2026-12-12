import {arcControl,arcPoint,clamp01,phaseBetween,type Point} from "./geometry";
export type FlyingTokenProps={from:Point;to:Point;value:string;phase:number;start?:number;end?:number;showPath?:boolean};
/** The token is a read/copy or computed result, never the source cell itself. */
export default function FlyingToken({from,to,value,phase,start=0,end=1,showPath=true}:FlyingTokenProps){
 const p=phaseBetween(phase,start,end),at=arcPoint(from,to,p),control=arcControl(from,to),visible=phase>start&&phase<end;
 return <g aria-hidden="true" pointerEvents="none" data-primitive="flying-token">
 {showPath&&<path d={"M"+from.x+" "+from.y+" Q"+control.x+" "+control.y+" "+to.x+" "+to.y} fill="none" stroke="#94A3B8" strokeWidth="1.5" strokeDasharray="4 5" opacity=".8"/>}
 {visible&&<g transform={"translate("+at.x+" "+at.y+")"} opacity={clamp01((1-p)*9)}><rect x="-31" y="-13" width="62" height="32" rx="9" fill="#1E293B" opacity=".15"/><rect x="-33" y="-17" width="66" height="32" rx="9" fill="#1D4ED8" stroke="#3B82F6"/><text textAnchor="middle" y="4" fill="white" fontSize="15" fontWeight="750">{value.length>8?value.slice(0,7)+"…":value}</text></g>}
 </g>
}
