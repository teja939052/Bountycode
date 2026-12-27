import type {Frame} from "../learning/foundation-labs/contracts";
import {clamp01,phaseBetween,springProgress} from "./geometry";
import {useStageWidth} from "./useStageWidth";
import "./visualPrimitives.css";
export const databaseDesignIds=Object.freeze(["insertion","update","deletion","decomposition","spurious"].map(x=>"dbms-anomaly-"+x));
export default function DatabaseDesignScene({id,values,before,after,phase,initial}:{id:string;values:Record<string,number>;before:Frame;after:Frame;phase:number;initial:Frame}){
 const {ref,width}=useStageWidth(),p=clamp01(springProgress(phaseBetween(phase,.05,.85))),done=phase>=.85,cur=done?after:before,f=after.title==="Result"?before:after,kind=id.replace("dbms-anomaly-",""),w=width-32;
 const start=initial.cells,rows=f.title===initial.title?[]:f.cells,original=new Set(start.map(c=>c.value)),height=130+(start.length+rows.length)*43;
 const row=(label:string,value:string,y:number,color:string,opacity=1)=><g key={label+":"+y} opacity={opacity}><rect x="16" y={y} width={w} height="35" rx="6" fill="white" stroke={color}/><text x="24" y={y+13} fontSize="10" fill="#475569">{label}</text><text x="24" y={y+27} fontSize="12" fontWeight="750" fill={color}>{value.length>Math.floor(w/7)?value.slice(0,Math.floor(w/7)-1)+"…":value}</text><title>{label+": "+value}</title></g>;
 const base=70+start.length*43;
 return <div ref={ref} className="bc-vp-root"><svg viewBox={"0 0 "+width+" "+height} role="img" data-primitive="database-design" aria-label="Relational design and anomaly outcome">
 <text x="16" y="24" fontSize="12" fontWeight="750" fill="#0f766e">{kind.toUpperCase()} · {values.separate?"SEPARATE DESIGN":"MIXED DESIGN"}</text><text x="16" y="44" fontSize="11" fill="#475569">Original stored facts</text>
 {start.map((c,i)=>row(c.label,c.value,53+i*43,"#2563eb",kind==="deletion"&&c.label.startsWith("Enrollment")?1-.7*p:1))}
 <path d={"M"+width/2+" "+(base-15)+" v14"} stroke="#0f766e" strokeWidth="2"/>
 <text x="16" y={base+9} fontSize="11" fill="#475569">Observed result of the operation</text>
 {rows.map((c,i)=>row(c.label,c.value,base+19+i*43,kind==="spurious"&&!original.has(c.value)||/lost|cannot|inconsistent/.test(c.value)?"#b45309":"#0f766e",p))}
 <text x="16" y={height-11} fontSize="11" fill="#475569">{cur.output!==undefined?"Outcome: "+cur.output:cur.title}</text></svg><p className="bc-vp-help">The original and resulting facts are kept separate. Orange highlights facts lost, inconsistent or introduced by a lossy join.</p></div>
}
