import type {Frame} from "../learning/foundation-labs/contracts";
import {clamp01,phaseBetween,springProgress} from "./geometry";
import {useStageWidth} from "./useStageWidth";
import "./visualPrimitives.css";
const ids=(prefix:string,names:string[])=>names.map(x=>prefix+x);
export const queryOperationIds=Object.freeze([
 ...ids("sql-aggregate-",["count-all","count-value","count-distinct","sum","average","minimum","maximum","empty-fallback"]),
 ...ids("sql-set-",["union","union-all","intersect","except"]),
 ...ids("sql-window-",["rank","dense-rank","row-number"]),
 ...ids("sql-logic-",["and","or","not","precedence"]),
 ...ids("sql-relational-project-",["alias","arithmetic","case","coalesce"]),
 ...ids("sql-relational-predicate-",["between","in","like","is-null"]),
 ...ids("sql-relational-order-",["desc","ties","null-last","alias","limit","offset","keyset","with-ties"]),
 ...ids("sql-relational-group-",["count","sum","mean","prefilter"]),
 ...ids("sql-relational-subquery-",["scalar","membership","exists","not-exists","all"])
]);
type Cell=Frame["cells"][number];
type Props={id:string;before:Frame;after:Frame;phase:number;initial:Frame};
const val=(f:Frame,key:string)=>f.cells.find(c=>c.label===key)?.value;
const short=(v:string,n:number)=>v.length>n?v.slice(0,n-1)+"…":v;
const truthColor=(s:string)=>s==="TRUE"||s==="keep"?"#047857":s==="FALSE"||s==="discard"?"#b91c1c":s==="UNKNOWN"||s==="NULL"?"#b45309":"#2563eb";
export function rowTransition(before:readonly Cell[],after:readonly Cell[],p:number){
 const old=before.map((c,i)=>({...c,i})),next=after.map((c,i)=>({...c,i}));
 // A row identity must be unambiguous on both sides. Never treat repeated labels as row IDs.
 const keys=[...new Set([...old.map(c=>c.label),...next.map(c=>c.label)])];
 return keys.flatMap(label=>{
  const a=old.filter(c=>c.label===label),b=next.filter(c=>c.label===label);
  if(a.length>1||b.length>1)return [...a.map(c=>({key:"old:"+c.i,cell:c,index:c.i,opacity:1-p})),...b.map(c=>({key:"new:"+c.i,cell:c,index:c.i,opacity:p}))];
  const x=a[0],y=b[0];if(x&&y)return [{key:label,cell:p>=1?y:x,index:x.i+(y.i-x.i)*p,opacity:1}];
  return x?[{key:label,cell:x,index:x.i,opacity:1-p}]:[{key:label,cell:y,index:y.i,opacity:p}];
 });
}
export default function QueryOperationScene({id,before,after,phase,initial}:Props){
 const {ref,width}=useStageWidth(),p=clamp01(springProgress(phaseBetween(phase,.05,.85))),done=phase>=.85,current=done?after:before;
 const order=id.startsWith("sql-relational-order-"),rank=id.startsWith("sql-window-"),agg=id.startsWith("sql-aggregate-"),set=id.startsWith("sql-set-"),group=id.startsWith("sql-relational-group-");
 const gate=id.startsWith("sql-logic-")||id.startsWith("sql-relational-predicate-"),w=width-32;
 const terminal=(f:Frame)=>f.title==="Result"&&f.cells.length===1&&f.cells[0].label==="Answer";
 // Terminal summary frames do not pretend that a result row disappeared.
 const visibleAfter=terminal(after)?before:after;
 const visibleBefore=before;
 const header=order?"ORDER / SELECT ROWS":rank?"ASSIGN WINDOW RANKS":agg?"ACCUMULATE ROWS":set?"SET MEMBERSHIP":group?"GROUP AND FILTER":gate?"THREE-VALUED SQL LOGIC":id.includes("-subquery-")?"INNER QUERY → OUTER EXPRESSION":"PROJECT AN EXPRESSION";
 const drawRow=(c:Cell,x:number,y:number,ww:number,opacity=1,accent="#0891b2",key?:string)=><g key={key??c.label} transform={"translate("+x+" "+y+")"} opacity={opacity}><rect width={ww} height="36" rx="7" fill={c.active?"#cffafe":"white"} stroke={c.active?accent:"#cbd5e1"}/><text x="9" y="14" fontSize="10" fontWeight="700" fill="#475569">{short(c.label,Math.max(8,Math.floor(ww/6)))}</text><text x="9" y="28" fontSize="12" fontWeight="750" fill={truthColor(c.value)}>{short(c.value,Math.max(6,Math.floor(ww/7)))}</text><title>{c.label+": "+c.value}</title></g>;
 let height=220;let picture:import("react").ReactNode;
 if(order||rank){
  const a=visibleBefore.cells.filter(c=>/^ID \d+$/.test(c.label)),b=visibleAfter.cells.filter(c=>/^ID \d+$/.test(c.label)),rows=rowTransition(a,b,p);
  height=100+Math.max(a.length,b.length,1)*47;
  picture=<><text x="16" y="49" fontSize="11" fill="#64748b">Stable row IDs · rows retain their identity when reordered</text>{rows.map(row=>drawRow(row.cell,16,63+row.index*47,w,row.opacity,"#0891b2",row.key))}{!rows.length&&<text x={width/2} y="84" textAnchor="middle" fill="#64748b" fontSize="12">No rows selected</text>}<text x="16" y={height-15} fontSize="11" fill="#475569">{current.title}</text></>;
 }else if(agg){
  const rows=initial.cells.filter(c=>/^Row \d+$/.test(c.label)),n=rows.length,cellW=Math.min(100,(w-8*Math.max(0,n-1))/Math.max(1,n)),base=(width-(cellW*n+8*Math.max(0,n-1)))/2;
  const prior=Number(before.title.match(/^Process row (\d+)$/)?.[1]??(before.output!==undefined?n:0)),next=Number(after.title.match(/^Process row (\d+)$/)?.[1]??(after.output!==undefined?n:0)),cursor=prior+(next-prior)*p;
  const result=(f:Frame)=>val(f,"Current result")??f.output??"—",value=done?result(after):result(before);
  picture=<>{rows.map((c,i)=>drawRow({...c,active:cursor>i},base+i*(cellW+8),64,cellW,cursor>=i+1 ? .65 : 1,"#0891b2"))}{n===0&&<text x={width/2} y="86" textAnchor="middle" fontSize="12" fill="#64748b">Empty input relation</text>}{n>0&&cursor>0&&<g transform={"translate("+(base+(Math.max(0,cursor-1))*(cellW+8)+cellW/2)+" 110)"}><path d="M-5 0 H5 L0 8 Z" fill="#0891b2"/><path d="M0 8 V24" stroke="#0891b2" strokeDasharray="3 3"/></g>}<rect x={width/2-65} y="145" width="130" height="50" rx="10" fill="#ecfeff" stroke="#0891b2"/><text x={width/2} y="162" textAnchor="middle" fill="#0e7490" fontSize="10" fontWeight="700">AGGREGATE RESULT</text><text x={width/2} y="184" textAnchor="middle" fill={truthColor(value)} fontSize="18" fontWeight="800">{short(value,15)}</text></>;
 }else if(set){
  const left=initial.cells.filter(c=>/^A\d+$/.test(c.label)),right=initial.cells.filter(c=>/^B\d+$/.test(c.label)),result=(f:Frame)=>f.output===undefined?[]:f.cells.filter(c=>/^Row \d+$/.test(c.label)),old=result(before),next=result(after),rows=rowTransition(old,next,p),cw=(w-20)/2;
  const base=65+Math.max(left.length,right.length)*44; height=base+Math.max(old.length,next.length,1)*42+52;
  picture=<><text x="16" y="49" fill="#2563eb" fontSize="11" fontWeight="700">QUERY A</text><text x={36+cw} y="49" fill="#7c3aed" fontSize="11" fontWeight="700">QUERY B</text>{left.map((c,i)=>drawRow(c,16,58+i*44,cw,1,"#2563eb"))}{right.map((c,i)=>drawRow(c,36+cw,58+i*44,cw,1,"#7c3aed"))}<text x="16" y={base} fontSize="11" fontWeight="750" fill="#0891b2">{id.slice(8).toUpperCase()} · RESULT</text>{rows.map(row=>drawRow(row.cell,16,base+12+row.index*42,w,row.opacity,"#0891b2",row.key))}{done&&after.output==="empty"&&<text x="16" y={base+36} fontSize="12" fill="#475569">Empty result</text>}</>;
 }else if(group){
  // Group labels are authored. Row numbering can change after filtering, so no invented row correspondence.
  const rows=initial.cells.filter(c=>c.value.includes(":")),groups=["A","B","C"],cw=(w-16)/3,top=66;
  height=285;
  picture=<>{groups.map((g,i)=>{const groupRows=rows.filter(c=>c.value.startsWith(g+":")),x=16+i*(cw+8),stat=val(current,g);return <g key={g}><rect x={x} y={top} width={cw} height="112" rx="10" fill={["#eff6ff","#f5f3ff","#fff7ed"][i]} stroke="#cbd5e1"/><text x={x+cw/2} y={top+20} textAnchor="middle" fontSize="13" fontWeight="750" fill="#334155">Group {g}</text>{groupRows.map((c,j)=><g key={c.label} opacity={current.title==="Group input"&&!current.cells.some(x=>x.value===c.value) ? .28 : 1}><rect x={x+7} y={top+30+j*33} width={cw-14} height="26" rx="6" fill="white"/><text x={x+cw/2} y={top+47+j*33} textAnchor="middle" fontSize="12" fill="#0f172a">{c.value.split(":")[1]}</text></g>)}{stat!==undefined&&<g opacity={done?1:p}><rect x={x+6} y={top+123} width={cw-12} height="31" rx="7" fill="#cffafe" stroke="#0891b2"/><text x={x+cw/2} y={top+143} fontSize="12" fontWeight="750" textAnchor="middle" fill="#0e7490">{short(stat,9)}</text></g>}</g>})}<text x="16" y="264" fontSize="11" fill="#475569">{current.title} · {current.output??"Follow the group operation"}</text></>;
 }else{
  const a=initial.cells,b=visibleAfter.cells,prior=visibleBefore===initial||visibleBefore.title===initial.title?[]:visibleBefore.cells,next=visibleAfter.title===initial.title?[]:b;
  const cw=(w-12)/2,rows=rowTransition(prior,next,p),top=64,opY=top+Math.ceil(a.length/2)*46+30; height=opY+90+Math.max(prior.length,next.length,1)*43;
  picture=<>{a.map((c,i)=>drawRow(c,16+(i%2)*(cw+12),top+Math.floor(i/2)*46,cw,1,"#2563eb",c.label+":"+i))}<path d={"M"+width/2+" "+(opY-23)+" V"+opY} stroke="#94a3b8" strokeWidth="2" strokeDasharray="4 3"/><rect x={width/2-76} y={opY} width="152" height="37" rx="12" fill={gate?"#fef3c7":"#cffafe"} stroke={gate?"#d97706":"#0891b2"}/><text x={width/2} y={opY+23} textAnchor="middle" fill={gate?"#92400e":"#0e7490"} fontSize="12" fontWeight="750">{gate?"EVALUATE PREDICATE":id.includes("-subquery-")?"EVALUATE SUBQUERY":"PROJECT VALUE"}</text>{rows.map(row=>drawRow(row.cell,16,opY+49+row.index*43,w,row.opacity,"#0891b2",row.key))}</>;
 }
 return <div ref={ref} className="bc-vp-root"><svg viewBox={"0 0 "+width+" "+height} data-primitive="query-operation" role="img" aria-label={header}><text x="16" y="24" fontSize="12" fontWeight="750" fill="#0e7490">{header}</text>{picture}</svg><p className="bc-vp-help">The rows and values come from the authored query trace. Change the inputs in the experiment to run a new case.</p></div>
}
