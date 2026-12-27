import type {ReactNode} from "react";
import type {Frame} from "../learning/foundation-labs/contracts";
import {clamp01,phaseBetween,springProgress} from "./geometry";
import {useStageWidth} from "./useStageWidth";
import "./visualPrimitives.css";
type Props={id:string;values:Record<string,number>;before:Frame;after:Frame;phase:number};
export const mathSceneIds=Object.freeze([45,49,50,51,53,58,59,65,66,67,70,72,73,74,75].map(n=>"quant-closure-"+n));
const amount=(f:Frame,label:string)=>{const v=f.cells.find(c=>c.label===label)?.value;return v===undefined?undefined:Number(v)};
const numberOutput=(f:Frame)=>f.output===undefined?undefined:Number(f.output);
const lastNumeric=(f:Frame)=>Number(f.cells.at(-1)?.value);
const fmt=(n:number)=>String(Number(n.toFixed(3)));
const transition=(p:number)=>clamp01(springProgress(phaseBetween(p,.05,.85)));
const blend=(a:number,b:number,t:number)=>a+(b-a)*t;
function Bar({x,y,w,h,ratio,color,label,value}:{x:number;y:number;w:number;h:number;ratio:number;color:string;label:string;value:number}){
 return <g transform={"translate("+x+" "+y+")"}><text y="-9" fontSize="12" fontWeight="700" fill="#334155">{label}</text><text x={w} y="-9" textAnchor="end" fontSize="13" fontWeight="750" fill="#0f172a">{fmt(value)}</text><rect width={w} height={h} rx="7" fill="#e2e8f0"/><rect width={w} height={h} rx="7" fill={color} transform={"scale("+clamp01(ratio)+" 1)"}/></g>
}
function Tank({x,y,w,h,volume,solute,capacity,label}:{x:number;y:number;w:number;h:number;volume:number;solute:number;capacity:number;label:string}){
 const v=clamp01(volume/capacity),s=clamp01(solute/capacity);
 return <g transform={"translate("+x+" "+y+")"}><rect width={w} height={h} rx="9" fill="#f8fafc" stroke="#94a3b8" strokeWidth="2"/><rect x="3" y="3" width={w-6} height={h-6} rx="6" fill="#67e8f9" transform={"translate(0 "+((h-6)*(1-v))+") scale(1 "+v+")"}/><rect x="3" y="3" width={w-6} height={h-6} rx="6" fill="#7c3aed" transform={"translate(0 "+((h-6)*(1-s))+") scale(1 "+s+")"}/><text x={w/2} y={h+19} textAnchor="middle" fill="#334155" fontSize="11" fontWeight="700">{label}</text><text x={w/2} y={h+35} textAnchor="middle" fontSize="10" fill="#475569">{fmt(solute)} solute / {fmt(volume)} total</text></g>
}
function Train({x,y,w,color,label,direction=1}:{x:number;y:number;w:number;color:string;label:string;direction?:number}){
 return <g transform={"translate("+x+" "+y+")"}><rect x="0" y="-23" width={w} height="22" rx="5" fill={color}/><rect x={direction===1?Math.max(2,w-15):3} y="-18" width={Math.min(12,w*.5)} height="8" rx="2" fill="#fff" opacity=".85"/><circle cx={Math.min(9,w*.25)} cy="2" r="4" fill="#334155"/><circle cx={w-Math.min(9,w*.25)} cy="2" r="4" fill="#334155"/><text x={w/2} y="-30" textAnchor="middle" fill="#334155" fontSize="11" fontWeight="700">{label}</text></g>
}
/** Explicit model adapters. Visual quantities are read from the authored trace or known inputs, not guessed from labels across unrelated concepts. */
export default function MathCanvas({id,values:v,before,after,phase}:Props){
 const {ref,width}=useStageWidth(),n=Number(id.replace("quant-closure-","")),t=transition(phase),done=phase>=.85,current=done?after:before,w=width-44;let drawing:ReactNode;
 let heading="QUANTITY LAB",height=220;
 if([45,49,50,51,53,58,67].includes(n)){
  const start=n===45?v.total:n===49||n===53?100:n===50?v.start:n===51?v.cost:n===58?v.p:v.v;
  const at=(f:Frame):number=>{
   if(f.title==="Read the values")return start;
   if(n===45)return f.output!==undefined?Number(f.output):amount(f,"Second removal")!==undefined?(amount(f,"After first removal")??start)-amount(f,"Second removal")!:(amount(f,"After first removal")??start);
   if(n===49)return f.output!==undefined?100:amount(f,"Remaining from 100")??100;
   if(n===50)return amount(f,"After decrease")??amount(f,"After increase")??(f.output!==undefined?start*(1+Number(f.output)/100):start);
   if(n===51)return f.output!==undefined?Number(f.output):start+(amount(f,"Profit amount")??0);
   if(n===53)return f.output!==undefined?100-Number(f.output):start*(amount(f,"First retained fraction")??1)*(amount(f,"Second retained fraction")??1);
   return numberOutput(f)??lastNumeric(f);
  };
  const from=at(before),to=at(after),now=blend(from,to,t),scale=Math.max(1,start*2,from,to);heading=n===58?"DEPRECIATION OVER TIME":n===67?"SOLUTE REMAINING":n===53?"SEQUENTIAL DISCOUNTS":"CHANGING QUANTITY";
  drawing=<><Bar x={22} y={66} w={w} h={27} ratio={start/scale} value={start} label="Starting quantity" color="#94a3b8"/><Bar x={22} y={139} w={w} h={31} ratio={now/scale} value={now} label={current.title==="Read the values"?"Current quantity":current.title==="Result"?"Final quantity":current.title} color={now<start?"#d97706":"#2563eb"}/><text x={22} y={197} fontSize="11" fill="#475569">Same measurement scale. Changes use the current base.</text></>;
 }else if(n===59){
  const start=v.total,first=start*v.a/(v.a+v.b),second=start-first,reveal=after.title==="Result"?t:before.title==="Result"?1:0;
  heading="DIVIDE IN A RATIO";const split=w*first/start;
  drawing=<><text x={22} y="61" fill="#475569" fontSize="12">Total {start} · ratio {v.a}:{v.b}</text><rect x="22" y="78" width={w} height="55" rx="9" fill="#e2e8f0"/><rect x="22" y="78" width={split} height="55" rx="8" fill="#2563eb" opacity={reveal}/><rect x={22+split} y="78" width={w-split} height="55" rx="8" fill="#7c3aed" opacity={reveal}/>{reveal>.95&&<><text x={22+split/2} y="109" textAnchor="middle" fill="white" fontSize="13" fontWeight="750">{fmt(first)}</text><text x={22+split+(w-split)/2} y="109" textAnchor="middle" fill="white" fontSize="13" fontWeight="750">{fmt(second)}</text></>}<text x={22} y="162" fill="#475569" fontSize="12">First share uses {v.a} parts; second uses {v.b} parts.</text></>;
 }else if(n===65||n===66){
  heading=n===65?"MIX TWO SOLUTIONS":"DILUTE WITH PURE WATER";height=270;const tw=Math.min(84,(width-72)/3),h=110;
  if(n===65){const capacity=v.a+v.b,s1=v.a*v.x/100,s2=v.b*v.y/100,show=before.title==="Result"||amount(before,"Total volume")!==undefined?1:after.title==="Result"||amount(after,"Total volume")!==undefined?t:0;
   drawing=<><Tank x={18} y={70} w={tw} h={h} volume={v.a} solute={s1} capacity={capacity} label="Solution A"/><Tank x={(width-tw)/2} y={70} w={tw} h={h} volume={v.b} solute={s2} capacity={capacity} label="Solution B"/><Tank x={width-tw-18} y={70} w={tw} h={h} volume={capacity*show} solute={(s1+s2)*show} capacity={capacity} label="Mixture"/></>;
  }else{const solute=v.v*v.p/100,capacity=v.v+v.water,read=(f:Frame)=>amount(f,"New volume")??(f.output!==undefined?capacity:v.v),now=blend(read(before),read(after),t);
   drawing=<><Tank x={width*.22-tw/2} y={70} w={tw} h={h} volume={v.v} solute={solute} capacity={capacity} label="Original"/><Tank x={width*.72-tw/2} y={70} w={tw} h={h} volume={now} solute={solute} capacity={capacity} label="After water"/><path d={"M"+width*.4+" 115 H"+width*.56} stroke="#0891b2" strokeWidth="3" strokeDasharray="4 4"/><text x={width*.48} y="101" textAnchor="middle" fill="#0891b2" fontSize="11">+ water</text></>;
  }
 }else if(n===70){
  heading="INLET AND OUTLET";height=240;const positive=v.inlet>v.outlet,run=after.title==="Result"?t:before.title==="Result"?1:0,volume=positive?v.capacity*run:0;
  drawing=<><path d={"M"+width*.28+" 50 V76 H"+width*.40} fill="none" stroke="#0891b2" strokeWidth="8" strokeLinecap="round"/><path d={"M"+width*.60+" 164 H"+width*.75+" V194"} fill="none" stroke="#d97706" strokeWidth="8" strokeLinecap="round"/><text x={width*.28} y="40" textAnchor="middle" fill="#0e7490" fontSize="11">In {v.inlet}/h</text><text x={width*.75} y="214" textAnchor="middle" fill="#b45309" fontSize="11">Out {v.outlet}/h</text><Tank x={width*.4} y={76} w={width*.2} h={95} volume={volume} solute={0} capacity={v.capacity} label="Tank"/>{!positive&&run>=.95&&<text x={width/2} y="226" textAnchor="middle" fontSize="12" fill="#b45309">Net inflow is not positive.</text>}</>;
 }else{
  heading=n===72?"CATCH THE LEADER":n===73?"MEET IN THE MIDDLE":"CLEAR THE OBSTACLE";height=205;const run=after.title==="Result"?t:before.title==="Result"?1:0,rail=width-84;
  if(n===72||n===73){const time=numberOutput(after)??numberOutput(before)??0,dist=n===72?v.gap+(v.slow+v.delta)*v.gap/v.delta:v.d,scale=rail/Math.max(1,dist),origin=20;
   const xa=n===72?origin+(v.slow+v.delta)*time*run*scale:origin+v.a*time*run*scale,xb=n===72?origin+(v.gap+v.slow*time*run)*scale:origin+(v.d-v.b*time*run)*scale;
   drawing=<><path d={"M18 97 H"+(width-18)+" M18 151 H"+(width-18)} stroke="#94a3b8" strokeWidth="2" strokeDasharray="6 5"/><Train x={xa} y={92} w={36} color="#2563eb" label="A"/><Train x={xb} y={146} w={36} color="#db2777" label="B" direction={n===72?1:-1}/>{run>=.99&&<text x={width/2} y="185" textAnchor="middle" fill="#047857" fontSize="12" fontWeight="700">Meeting time: {fmt(time)}</text>}</>;
  }else{const length=n===74?v.length:v.train,platform=n===74?0:v.platform,distance=length+platform,scale=rail/Math.max(1,distance+length),tw=Math.max(12,length*scale),origin=22,obstacle=origin+tw,front=origin+distance*scale*run;
   drawing=<><path d={"M18 118 H"+(width-18)} stroke="#64748b" strokeWidth="2"/><rect x={obstacle} y="126" width={Math.max(2,platform*scale)} height="17" rx="3" fill="#f59e0b"/><text x={obstacle+platform*scale/2} y="160" textAnchor="middle" fill="#92400e" fontSize="11">{n===74?"Pole":"Platform"}</text><Train x={front} y={111} w={tw} color="#7c3aed" label="Train"/><text x={22} y="183" fontSize="12" fill="#475569">Distance travelled: {fmt(distance*run)} m</text></>;
  }
 }
 return <div ref={ref} className="bc-vp-root"><svg viewBox={"0 0 "+width+" "+height} role="img" aria-label={heading}><text x={16} y="22" fontSize="12" fontWeight="750" fill="#334155">{heading}</text>{drawing}</svg><p className="bc-vp-help">This picture uses your input values and the same authored calculation. Review any revealed step to replay it.</p></div>
}
