import {pointerPose,type Point} from "./geometry";
export type PointerCursorProps={from:Point;to:Point;phase:number;label:string;ghost?:boolean;tone?:"blue"|"slate"|"violet"};
/** Magnetic index badge. Its position and tilt are functions of the seek cursor, not a private tween. */
export default function PointerCursor({from,to,phase,label,ghost=false,tone="blue"}:PointerCursorProps){
 const {x,y,tilt}=pointerPose(from,to,phase),color=tone==="slate"?"#475569":tone==="violet"?"#6D28D9":"#1D4ED8";
 return <g transform={"translate("+x+" "+y+") rotate("+tilt+")"} pointerEvents="none" aria-hidden="true" data-primitive="pointer-cursor">
 <rect x="-27" y="-29" width="54" height="24" rx="8" fill="#CBD5E1" opacity=".6" transform="translate(1 3)"/>
 <rect x="-27" y="-29" width="54" height="24" rx="8" fill={ghost?"#fff":color} stroke={color} strokeDasharray={ghost?"4 3":undefined}/>
 <path d="M-7 -5 H7 L0 3Z" fill={ghost?"#94A3B8":color}/>
 <text x="0" y="-13" fill={ghost?color:"#fff"} textAnchor="middle" fontSize="12" fontWeight="700">{label}</text>
 </g>
}
