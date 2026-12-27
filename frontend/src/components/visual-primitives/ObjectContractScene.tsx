import type {Frame} from "../learning/foundation-labs/contracts";
import {clamp01,phaseBetween,springProgress} from "./geometry";
import {useStageWidth} from "./useStageWidth";
import "./visualPrimitives.css";
export const objectContractIds=Object.freeze([
 ...["public","private","protected","package"].map(n=>"oop-visibility-"+n),
 ...["method","invariant","readonly","domain"].map(n=>"oop-encapsulation-"+n),
 ...["overload","delegate","factory","builder"].map(n=>"oop-construct-"+n),
 ...["abstract","interface","final-class","final-method","covariant","collection"].map(n=>"oop-dispatch-"+n),
 ...["strategy","adapter","decorator","facade","injection"].map(n=>"oop-pattern-"+n)
]);
type Props={id:string;values:Record<string,number>;before:Frame;after:Frame;phase:number;initial:Frame};
const read=(f:Frame,k:string)=>f.cells.find(c=>c.label===k)?.value;
const short=(s:string,n:number)=>s.length>n?s.slice(0,n-1)+"…":s;
const purple="#7c3aed",blue="#2563eb",amber="#b45309";
export default function ObjectContractScene({id,values:v,before,after,phase,initial}:Props){
 const {ref,width}=useStageWidth(),p=clamp01(springProgress(phaseBetween(phase,.05,.85))),done=phase>=.85,cur=done?after:before,terminal=after.title==="Result",f=terminal?before:after;
 const kind=id.replace(/^oop-/,""),w=width-32,cw=(w-16)/2;
 let height=270,picture:import("react").ReactNode;
 const box=(x:number,y:number,ww:number,title:string,fields:string[],color=purple,opacity=1)=><g transform={"translate("+x+" "+y+")"} opacity={opacity}><rect width={ww} height={38+fields.length*23} rx="9" fill="white" stroke={color}/><rect width={ww} height="27" rx="8" fill={color===blue?"#eff6ff":"#f5f3ff"}/><text x="9" y="18" fontSize="11" fill={color} fontWeight="750">{short(title,Math.floor(ww/6)-1)}</text>{fields.map((s,i)=><text x="9" y={43+i*23} fontSize="12" fill="#334155" key={i}>{short(s,Math.floor(ww/7)-1)}</text>)}<title>{title+": "+fields.join("; ")}</title></g>;
 const result=(value:string,y:number)=>{const error=/reject|denied|error|broken|inconsistent|missing/i.test(value);return <g><rect x="16" y={y} width={w} height="37" rx="8" fill={error?"#fff7ed":"#f5f3ff"} stroke={error?amber:purple}/><text x="25" y={y+23} fontSize="12" fontWeight="750" fill={error?amber:"#5b21b6"}>{short(value,Math.floor((w-18)/6.5))}</text><title>{value}</title></g>};
 if(kind.startsWith("visibility-")){
  const caller=["Declaring class","Same package","External subclass","Other package"][v.caller],outcome=cur.output,member=read(initial,"Access modifier")??kind.split("-").at(-1)!,active=cur.title!=="Member declaration";
  picture=<><rect x="16" y="52" width={w} height="112" rx="11" fill="#f8fafc" stroke="#cbd5e1" strokeDasharray="5 4"/><text x="25" y="68" fontSize="10" fontWeight="700" fill="#64748b">DECLARING PACKAGE</text>{box(25,78,cw-7,"Declaring class",[member+" member"],purple)}{box(33+cw,78,cw-9,"Same package",["Caller"],blue)}
  <path d={"M"+width/2+" 164 v37"} stroke="#94a3b8" strokeWidth="2" strokeDasharray="4 3"/>{box(16,190,cw,"External subclass",["Caller"],blue)}{box(32+cw,190,cw,"Other package",["Caller"],blue)}
  {active&&<g transform={"translate("+(v.caller%2?32+cw+cw/2:16+cw/2)+" "+(v.caller<2?107:219)+")"}><circle r="14" fill="#2563eb" opacity={.2+.6*p}/></g>}{result(outcome??("Inspect "+caller),276)}</>;height=330;
 }else if(kind==="encapsulation-method"||kind==="encapsulation-invariant"||kind==="encapsulation-domain"||kind==="encapsulation-readonly"){
  const source=initial.cells.map(c=>c.label+": "+c.value),target=(cur.title===initial.title?[]:f.cells).map(c=>c.label+": "+c.value),y=62+38+source.length*23+20,bottom=y+55,active=after.title!==initial.title&&after!==before;
  const denied=cur.cells.some(c=>/broken|reject/.test(c.value));
  height=bottom+38+Math.max(1,target.length)*23+60;
  picture=<>{box(16,55,w,"Object's initial state",source,blue)}<path d={"M"+width/2+" "+(y-26)+" V"+(y+47)} stroke="#94a3b8" strokeWidth="2" strokeDasharray="4 3"/><rect x={width/2-65} y={y} width="130" height="32" rx="8" fill="#f5f3ff" stroke={purple}/><text x={width/2} y={y+20} textAnchor="middle" fontSize="11" fontWeight="750" fill="#5b21b6">{kind.endsWith("readonly")?"SETTER ACCESS":"VALIDATION GATE"}</text>{active&&!terminal&&<circle cx={width/2} cy={y-19+62*p} r="5" fill={denied?amber:purple}/>}
  {target.length>0&&box(16,bottom,w,"Resulting object state",target,purple,done?1:p)}{result(cur.output??cur.title,height-45)}</>;
 }else if(kind.startsWith("construct-")){
  const input=initial.cells.map(c=>c.label+": "+c.value),fields=(cur.title===initial.title?[]:f.cells).map(c=>c.label+": "+c.value),y=65+input.length*23+38,bottom=y+64;
  height=bottom+38+Math.max(1,fields.length)*23+56;
  picture=<>{box(16,58,w,"Constructor / factory request",input,blue)}<path d={"M"+width/2+" "+(y-12)+" V"+(bottom-5)} stroke="#94a3b8" strokeWidth="2" strokeDasharray="4 3"/><rect x={width/2-70} y={y} width="140" height="35" rx="8" fill="#f5f3ff" stroke={purple}/><text x={width/2} y={y+22} fontSize="12" textAnchor="middle" fill="#5b21b6" fontWeight="750">{kind.endsWith("delegate")?"DELEGATE":kind.endsWith("factory")?"SELECT TYPE":kind.endsWith("builder")?"VALIDATE BUILD":"SELECT SIGNATURE"}</text>{after.title!==before.title&&!terminal&&<circle cx={width/2} cy={y-12+70*p} r="6" fill={purple}/>}
  {fields.length>0&&box(16,bottom,w,"Initialization result",fields,purple,done?1:p)}{result(cur.output??cur.title,height-45)}</>;
 }else if(kind.startsWith("dispatch-")){
  const collection=kind==="dispatch-collection",input=initial.cells.map(c=>c.label+": "+c.value),out=cur.title===initial.title?undefined:cur.output??cur.cells[0]?.value,y=60+38+input.length*23;
  height=y+135;
  picture=<>{box(16,55,w,collection?"Interface-typed collection":"Declared contract",input,blue)}
  <path d={"M"+width/2+" "+y+" v66"} stroke={purple} strokeWidth="2" strokeDasharray="4 3"/>{after.title!==before.title&&!terminal&&<circle cx={width/2} cy={y+66*p} r="6" fill={purple}/>}
  <rect x={width/2-67} y={y+20} width="134" height="32" rx="8" fill="#f5f3ff" stroke={purple}/><text x={width/2} y={y+40} textAnchor="middle" fill="#5b21b6" fontSize="11" fontWeight="750">{collection?"CALL EACH ELEMENT":"CHECK JAVA RULE"}</text>{result(out??"Evaluate declaration",y+82)}</>;
 }else{
  const label=kind.endsWith("strategy")?"Selected strategy":kind.endsWith("adapter")?"Unit adapter":kind.endsWith("decorator")?"Optional wrapper":kind.endsWith("facade")?"Booking facade":"Injected dependency",source=initial.cells.map(c=>c.label+": "+c.value),out=(cur.title===initial.title?[]:f.cells).map(c=>c.label+": "+c.value);
  const y=59+38+source.length*23+20,bottom=y+67; height=bottom+38+Math.max(1,out.length)*23+56;
  picture=<>{box(16,52,w,"Input / collaborator",source,blue)}<path d={"M"+width/2+" "+(y-20)+" v82"} stroke="#94a3b8" strokeWidth="2" strokeDasharray="5 4"/><rect x={width/2-79} y={y} width="158" height="34" rx="8" fill="#f5f3ff" stroke={purple}/><text x={width/2} y={y+21} textAnchor="middle" fill="#5b21b6" fontSize="11" fontWeight="750">{label}</text>{after.title!==before.title&&!terminal&&<circle cx={width/2} cy={y-20+82*p} r="5" fill={purple}/>}
  {out.length>0&&box(16,bottom,w,"Observed behavior",out,purple,done?1:p)}{result(cur.output??cur.title,height-45)}</>;
 }
 return <div ref={ref} className="bc-vp-root"><svg viewBox={"0 0 "+width+" "+height} role="img" data-primitive="object-contract" aria-label="Object contract and operation behavior"><text x="16" y="23" fontSize="11" fontWeight="750" fill="#6d28d9">{kind.toUpperCase().replaceAll("-"," ")}</text>{picture}</svg><p className="bc-vp-help">A conceptual Java contract/operation diagram. The result follows the actual teaching model, not a second interpreter.</p></div>
}
