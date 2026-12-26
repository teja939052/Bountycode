import type {Frame} from "../learning/foundation-labs/contracts";
import {clamp01,phaseBetween,springProgress} from "./geometry";
import {useStageWidth} from "./useStageWidth";
import "./visualPrimitives.css";
export const dependencySceneIds=Object.freeze(["dbms-closure",...["superkey","candidate","full","partial","trivial"].map(x=>"dbms-fd-"+x),...["reflexive","augment","transitive","union","split","redundant","extraneous","lossless"].map(x=>"dbms-inference-"+x)]);
const read=(f:Frame,k:string)=>f.cells.find(c=>c.label===k)?.value;
export default function DependencyScene({before,after,phase,initial}:{before:Frame;after:Frame;phase:number;initial:Frame}){
 const {ref,width}=useStageWidth(),p=clamp01(springProgress(phaseBetween(phase,.05,.85))),done=phase>=.85,cur=done?after:before;
 const seed=read(initial,"Seed")??read(initial,"Selected")??"",fd=(read(initial,"FDs")??read(initial,"FD")??"").split(",").map(s=>s.trim()).filter(s=>/^[A-Z]+→[A-Z]+$/.test(s));
 const target=read(initial,"Target"),attrs=[...new Set((seed+fd.join("")+(target??"")).match(/[A-Z]/g)??[])].sort(),w=(width-32)/Math.max(1,attrs.length);
 const closure=(f:Frame)=>read(f,"After")??read(f,"Closure")??(f.title==="Result"?read(before,"After")??read(before,"Closure"):undefined)??seed;
 const from=closure(before),to=closure(after),current=done?to:from,top=70,ruleY=140,height=200+fd.length*35;
 return <div ref={ref} className="bc-vp-root"><svg viewBox={"0 0 "+width+" "+height} role="img" aria-label="Attribute closure and functional dependency rules" data-primitive="dependency-scene">
 <text x="16" y="24" fill="#0f766e" fontSize="12" fontWeight="750">ATTRIBUTE CLOSURE · GIVEN RULES</text>
 {attrs.map((a,i)=>{const on=current.includes(a),gained=!from.includes(a)&&to.includes(a);return <g key={a} transform={"translate("+(16+i*w)+" "+top+")"}><rect width={w-6} height="45" rx="8" fill={on?"#ccfbf1":"#f8fafc"} stroke={on?"#0f766e":"#cbd5e1"}/>{gained&&<rect width={w-6} height="45" rx="8" fill="#14b8a6" opacity={p*.28}/>}<text x={(w-6)/2} y="28" textAnchor="middle" fontSize="18" fontWeight="750" fill={on?"#0f766e":"#64748b"}>{a}</text></g>})}
 {fd.map((rule,i)=>{const [l,r]=rule.split("→"),eligible=[...l].every(a=>current.includes(a)),adds=[...r].some(a=>!from.includes(a)&&to.includes(a));return <g key={rule} transform={"translate(16 "+(ruleY+i*35)+")"}><rect width={width-32} height="29" rx="6" fill={eligible?"#f0fdfa":"#f8fafc"} stroke="#cbd5e1"/><text x="9" y="19" fill="#334155" fontSize="13" fontWeight="700">{rule}</text><text x={width-42} y="19" textAnchor="end" fontSize="11" fill={eligible?"#0f766e":"#64748b"}>{eligible?"determinant available":"waiting for attributes"}</text>{adds&&<rect width={width-32} height="29" rx="6" fill="none" stroke="#14b8a6" strokeWidth="2" opacity={p}/>}</g>})}
 <text x="16" y={height-30} fontSize="12" fill="#334155">Closure: {current||"empty"}</text><text x="16" y={height-12} fontSize="11" fill="#475569">{cur.output!==undefined?"Result: "+cur.output:target?"Target: "+target:"Apply only the declared dependencies"}</text>
 </svg><p className="bc-vp-help">An attribute lights up when the authored closure contains it. All determinant attributes must be available before applying a dependency.</p></div>
}
