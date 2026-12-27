import type {Frame} from "../learning/foundation-labs/contracts";
import {clamp01,phaseBetween,springProgress,mix} from "./geometry";
import {useStageWidth} from "./useStageWidth";
import "./visualPrimitives.css";
export const objectReferenceIds=Object.freeze(["oop-state-instance","oop-state-static","oop-state-receiver","oop-encapsulation-copy","oop-pattern-observer","oop-pattern-proxy","oop-dispatch-dynamic","oop-dispatch-upcast","oop-dispatch-downcast","oop-dispatch-overload","oop-dispatch-super","oop-dispatch-static"]);
type Props={id:string;values:Record<string,number>;before:Frame;after:Frame;phase:number;initial:Frame};
const read=(f:Frame,k:string)=>f.cells.find(c=>c.label===k)?.value;
const shorten=(s:string,n=25)=>s.length>n?s.slice(0,n-1)+"…":s;
function ObjectBox({x,y,w,label,fields,color="#7c3aed",active=false}:{x:number;y:number;w:number;label:string;fields:readonly string[];color?:string;active?:boolean}){
 return <g transform={"translate("+x+" "+y+")"}><rect width={w} height={46+fields.length*24} rx="10" fill="white" stroke={color} strokeWidth={active?2.5:1}/><rect width={w} height="31" rx="9" fill={active?"#ede9fe":"#f8fafc"}/><text x="10" y="20" fontSize="11" fontWeight="750" fill={color}>{shorten(label,Math.floor(w/7))}</text>{fields.map((f,i)=><text key={i} x="10" y={47+i*24} fontSize="12" fontWeight="650" fill="#0f172a">{shorten(f,Math.floor((w-16)/7))}</text>)}<title>{label+": "+fields.join("; ")}</title></g>
}
export default function ObjectReferenceScene({id,values:v,before,after,phase,initial}:Props){
 const {ref,width}=useStageWidth(),p=clamp01(springProgress(phaseBetween(phase,.05,.85))),done=phase>=.85,cur=done?after:before,f=after.title==="Result"?before:after,w=(width-48)/2,x1=16,x2=32+w;
 let height=250,picture:import("react").ReactNode;
 if(id.startsWith("oop-state-")){
  const shared=id.endsWith("-static"),target=v.option?"B":"A",a=done?read(f,"A.value")??String(v.first):read(before,"A.value")??String(v.first),b=done?read(f,"B.value")??String(v.second):read(before,"B.value")??String(v.second);
  if(shared){
   const n=(frame:Frame)=>Number(read(frame,"Class field")??read(frame,"A sees")??v.first),current=done?n(f):n(before);
   picture=<><ObjectBox x={x1} y={61} w={w} label="Object A" fields={["class reference"]} color="#2563eb"/><ObjectBox x={x2} y={61} w={w} label="Object B" fields={["class reference"]}/><path d={"M"+(x1+w/2)+" 132 L"+width/2+" 155 M"+(x2+w/2)+" 132 L"+width/2+" 155"} stroke="#7c3aed" strokeWidth="2" fill="none"/><ObjectBox x={width/2-w/2} y={156} w={w} label="Shared class field" fields={["value = "+current]} active={n(before)!==n(f)&&done}/></>;height=250;
  }else{
   const from={x:width/2,y:45},to={x:(target==="A"?x1:x2)+w/2,y:73},at=mix(from,to,p);
   picture=<><ObjectBox x={x1} y={80} w={w} label="Object A" fields={["value = "+a]} color="#2563eb" active={done&&target==="A"}/><ObjectBox x={x2} y={80} w={w} label="Object B" fields={["value = "+b]} active={done&&target==="B"}/>{after.title!==before.title&&after.title!=="Result"&&<g transform={"translate("+at.x+" "+at.y+")"}><rect x="-35" y="-12" width="70" height="24" rx="6" fill="#7c3aed"/><text y="4" textAnchor="middle" fontSize="10" fontWeight="750" fill="white">increment</text></g>}<text x="16" y="202" fill="#475569" fontSize="12">Receiver {target} · other object's field is independent.</text></>;
  }
 }else if(id==="oop-encapsulation-copy"){
  const initialValue=read(initial,"Internal")??"",internal=read(cur,"Internal")??read(f,"Internal")??initialValue,returned=read(cur,"Returned")??initialValue,copy=!!v.option;
  picture=<><ObjectBox x={x1} y={75} w={w} label="Internal array" fields={[internal]} color="#2563eb"/><ObjectBox x={x2} y={75} w={w} label={copy?"Returned copy":"Returned alias"} fields={[returned]} color="#7c3aed"/>{!copy&&<path d={"M"+x2+" 109 H"+(x1+w)} stroke="#d97706" strokeWidth="2.5" strokeDasharray="4 3"/>}<text x={width/2} y="174" textAnchor="middle" fill={copy?"#047857":"#b45309"} fontSize="12" fontWeight="750">{copy?"Separate array containers":"Both references denote the same array"}</text><text x="16" y="213" fill="#475569" fontSize="12">{cur.output!==undefined?"Internal first value: "+cur.output:"Client mutation can affect an aliased object."}</text></>;
 }else if(id==="oop-pattern-observer"){
  const n=v.subscribers,active=done?Number(read(f,"Active subscribers")??n):Number(read(before,"Active subscribers")??n),source={x:width/2,y:70},nodes=Array.from({length:n},(_,i)=>({x:24+(i+.5)*(width-48)/n,y:160}));
  picture=<><rect x={source.x-54} y="49" width="108" height="42" rx="9" fill="#ede9fe" stroke="#7c3aed"/><text x={source.x} y="74" textAnchor="middle" fill="#5b21b6" fontSize="12" fontWeight="750">Publisher</text>{nodes.map((at,i)=><g key={i}><path d={"M"+source.x+" 91 L"+at.x+" "+(at.y-16)} stroke={i<active?"#7c3aed":"#cbd5e1"} strokeDasharray={i<active?undefined:"4 5"} fill="none"/><circle cx={at.x} cy={at.y} r="15" fill={i<active?"#f5f3ff":"#f1f5f9"} stroke={i<active?"#7c3aed":"#cbd5e1"}/><text x={at.x} y={at.y+4} textAnchor="middle" fontSize="11" fill="#334155">{i+1}</text>{i<active&&after.title==="Change state"&&<circle cx={source.x+(at.x-source.x)*p} cy={91+(at.y-107)*p} r="4" fill="#7c3aed"/>}</g>)}<text x="16" y="219" fontSize="12" fill="#475569">Active subscribers: {active}</text></>;
 }else if(id==="oop-pattern-proxy"){
  const allowed=!!v.option,a={x:40,y:112},b={x:width/2,y:112},c={x:width-40,y:112},q=mix(a,allowed?c:b,p);
  picture=<><path d={"M"+a.x+" 112 H"+c.x} stroke="#cbd5e1" strokeWidth="3"/>{[{at:a,l:"Client"},{at:b,l:"Proxy"},{at:c,l:"Target"}].map(n=><g key={n.l}><circle cx={n.at.x} cy={n.at.y} r="22" fill="#f5f3ff" stroke="#7c3aed"/><text x={n.at.x} y="152" textAnchor="middle" fontSize="11" fill="#334155">{n.l}</text></g>)}{after.title==="Forward decision"&&<circle cx={q.x} cy={q.y-30} r="7" fill={allowed?"#047857":"#d97706"}/>}<text x={width/2} y="195" textAnchor="middle" fill="#475569" fontSize="12">{cur.output??read(cur,"Target invocations")??"Check authorization before forwarding"}</text></>;
 }else if(id.startsWith("oop-dispatch-")){
  const runtime=read(initial,"Runtime object")??read(initial,"Actual object")??read(initial,"Receiver")??"Dog",reference=read(initial,"Reference type")??read(initial,"Declared reference")??read(initial,"Reference declared")??read(initial,"Argument declared")??"Dog";
  const resolution=cur.title===initial.title?undefined:cur.output??cur.cells[0]?.value,compile=id.endsWith("-overload")||id.endsWith("-static"),blocked=resolution==="ClassCastException";
  const end={x:width/2,y:171},start={x:(compile?x1:x2)+w/2,y:114},at=mix(start,end,p);
  picture=<><ObjectBox x={x1} y={66} w={w} label="Declared type" fields={[reference]} color="#2563eb"/><ObjectBox x={x2} y={66} w={w} label="Runtime object" fields={[runtime]}/><path d={"M"+start.x+" 135 L"+end.x+" 170"} stroke="#7c3aed" strokeWidth="2" strokeDasharray="4 3"/>{after.title!==before.title&&after.title!=="Result"&&<circle cx={at.x} cy={at.y} r="6" fill="#7c3aed"/>}<rect x="16" y="179" width={width-32} height="42" rx="8" fill={blocked?"#fff7ed":"#f5f3ff"} stroke={blocked?"#d97706":"#7c3aed"}/><text x={width/2} y="205" textAnchor="middle" fill="#334155" fontSize="13" fontWeight="750">{resolution?shorten(resolution,30):compile?"Compile-time selection":"Runtime check / dispatch"}</text></>;
 }else{
  const fields=initial.cells.map(c=>c.label+": "+c.value),output=cur.title===initial.title?[]:cur.cells.map(c=>c.label+": "+c.value),widthBox=width-32; height=193+(fields.length+Math.max(1,output.length))*24;
  picture=<><ObjectBox x={16} y={58} w={widthBox} label="Object state before operation" fields={fields} color="#2563eb"/><path d={"M"+width/2+" "+(110+fields.length*24)+" v18"} stroke="#7c3aed" strokeWidth="2"/><g opacity={output.length?Math.max(.05,p):0} transform={"translate(0 "+(12*(1-p))+")"}><ObjectBox x={16} y={132+fields.length*24} w={widthBox} label="State after operation" fields={output}/></g></>;
 }
 return <div ref={ref} className="bc-vp-root"><svg viewBox={"0 0 "+width+" "+height} role="img" data-primitive="object-reference" aria-label="Object state and reference behavior"><text x="16" y="24" fill="#6d28d9" fontSize="12" fontWeight="750">OBJECT BEHAVIOR · {id.replace(/^oop-/,"").replaceAll("-"," ").toUpperCase()}</text>{picture}</svg><p className="bc-vp-help">The object illustration follows this bounded Java teaching model. It does not execute a separate program.</p></div>
}
