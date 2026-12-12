import type {KeyboardEvent} from "react";
import {clamp01,springProgress,type CellBox} from "./geometry";
export type MemoryCellProps={box:CellBox;label:string;value:string;address?:string;bytes?:number;active?:boolean;selected?:boolean;ghost?:boolean;visited?:boolean;commitProgress?:number;onSelect?:()=>void;selectLabel?:string;boundary?:boolean};
const short=(s:string,n:number)=>s.length>n?s.slice(0,n-1)+"…":s;
/** 2.5D semantic storage. A byte size/address is displayed only if supplied by the authored model. */
export default function MemoryCell({box,label,value,address,bytes,active=false,selected=false,ghost=false,visited=false,commitProgress=1,onSelect,selectLabel,boundary=false}:MemoryCellProps){
 const {x,y,width:w,height:h}=box,depth=8,accent=active||selected,impact=active?Math.max(0,1-springProgress(clamp01(commitProgress))):0;
 const key=(e:KeyboardEvent<SVGGElement>)=>{if(onSelect&&(e.key==="Enter"||e.key===" ")){e.preventDefault();onSelect()}};
 return <g transform={"translate("+x+" "+y+")"} role={onSelect?"button":undefined} tabIndex={onSelect?0:undefined} aria-label={onSelect?selectLabel??"Select slot "+label:undefined} aria-pressed={onSelect?selected:undefined} onClick={onSelect} onKeyDown={key} className={onSelect?"bc-vp-choice":undefined} data-primitive="memory-cell" data-cell={label}>
 <title>{label}: {value}{address?" · "+address:""}{bytes?" · "+bytes+"B":""}</title>
 <rect x="2" y="9" width={w} height={h} rx="12" fill="#dce8df" opacity=".52"/>
 <path d={"M0 12 L"+depth+" 4 H"+(w+depth)+" L"+w+" 12 Z"} fill={accent?"#b8ddc3":"#e3eee6"} stroke="#b4cbb9"/>
 <path d={"M"+w+" 12 L"+(w+depth)+" 4 V"+(h-8)+" L"+w+" "+h+" Z"} fill={accent?"#91c6a0":"#d4e3d8"} stroke="#b4cbb9"/>
 <rect y="12" width={w} height={h-12} rx="10" fill={boundary?"#f7faf8":active||visited?"#e6f5e9":"#fff"} stroke={accent?"#168047":"#bcd2c1"} strokeWidth={accent?2.2:1} strokeDasharray={boundary?"4 4":undefined}/>
 {ghost&&<rect x="-4" y="8" width={w+8} height={h-4} rx="13" fill="none" stroke="#577566" strokeWidth="2" strokeDasharray="6 4"/>}
 <rect x="10" y="22" width={Math.max(5,w-20)} height="1" fill="#d9e8dc"/>
 <text x={w/2} y="39" textAnchor="middle" fill="#4c6c58" fontSize="12" fontWeight="650">{short(label,18)}</text>
 <g style={{transformBox:"fill-box",transformOrigin:"center",transform:"scale("+(1+impact*.09)+")"}}>
 <text x={w/2} y="63" textAnchor="middle" fill="#153b29" fontSize={value.length>9?13:22} fontWeight="800" fontFamily="ui-monospace, monospace">{short(value,18)}</text></g>
 {(address||bytes)&&<text x={w/2} y="78" textAnchor="middle" fontSize="10" fill="#567564">{[address,bytes?bytes+"B":""].filter(Boolean).join(" · ")}</text>}
 {active&&<rect x="4" y="16" width={w-8} height={h-20} rx="8" fill="none" stroke="#168047" strokeWidth="3" opacity={impact*.35}/>}
 </g>
}
