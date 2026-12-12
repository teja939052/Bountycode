import {pointerPose,type Point} from "./geometry";
export type PointerCursorProps={from:Point;to:Point;phase:number;label:string;ghost?:boolean};
/** Magnetic index badge. Its position and tilt are functions of the seek cursor, not a private tween. */
export default function PointerCursor({from,to,phase,label,ghost=false}:PointerCursorProps){
 const {x,y,tilt}=pointerPose(from,to,phase);
 return <g transform={"translate("+x+" "+y+") rotate("+tilt+")"} pointerEvents="none" aria-hidden="true" data-primitive="pointer-cursor">
 <rect x="-27" y="-29" width="54" height="24" rx="8" fill="#c2d8c8" opacity=".6" transform="translate(1 3)"/>
 <rect x="-27" y="-29" width="54" height="24" rx="8" fill={ghost?"#fff":"#146b43"} stroke="#146b43" strokeDasharray={ghost?"4 3":undefined}/>
 <path d="M-7 -5 H7 L0 3Z" fill={ghost?"#91aa98":"#146b43"}/>
 <text x="0" y="-13" fill={ghost?"#146b43":"#fff"} textAnchor="middle" fontSize="12" fontWeight="700">{label}</text>
 </g>
}
