import type {Frame} from "../learning/foundation-labs/contracts";
import {clamp01,phaseBetween,springProgress,mix} from "./geometry";
import {useStageWidth} from "./useStageWidth";
import "./visualPrimitives.css";
type Row={id:string;label:string;value:string};
type Pair={label:string;left?:string;right?:string};
type Props={id:string;values:Record<string,number>;before:Frame;after:Frame;phase:number};
const basic=["inner-multiplicity","left","on-filter","where-filter","anti"].map(n=>"sql-join-"+n);
const extended=["composite","range","cartesian","self","cross","full","right"].map(n=>"sql-relational-join-"+n);
export const relationalSceneIds=Object.freeze([...basic,...extended]);
/** Input relation identities correspond to the exact teaching models; pair labels come from the canonical trace. */
export function joinInputs(id:string,v:Record<string,number>){
 const rows=(prefix:string,values:(string|number)[]):Row[]=>values.map((value,i)=>({id:prefix+(i+1),label:prefix+(i+1),value:String(value)}));
 if(basic.includes(id))return {left:rows("L",[1,2,3]),right:rows("R",["key 1 · score "+(v.firstScore??5),"key "+v.secondKey+" · score "+(v.secondScore??2)])};
 if(id.endsWith("-composite"))return {left:rows("L",["(1,1)","(1,2)"]),right:[{id:"R1",label:"X",value:"(1,1)"},{id:"R2",label:"Y",value:"(1,2)"}]};
 if(id.endsWith("-range"))return {left:rows("L",[v.score]),right:[{id:"R1",label:"A",value:"0–"+v.boundary},{id:"R2",label:"B",value:(v.boundary+1)+"–20"}]};
 if(id.endsWith("-cartesian"))return {left:rows("L",[1,2]),right:rows("R",[1,3])};
 if(id.endsWith("-self"))return {left:rows("L",["manager NULL","manager 1","manager "+(v.manager||"NULL")]),right:rows("R",["employee 1","employee 2","employee 3"])};
 if(id.endsWith("-cross"))return {left:rows("L",Array.from({length:v.a},(_,i)=>i+1)),right:rows("R",Array.from({length:v.b},(_,i)=>i+1))};
 return {left:rows("L",[1,2]),right:rows("R",[1,v.right])};
}
export function emittedPairs(id:string,f:Frame):Pair[]{
 const labels=basic.includes(id)?f.cells.some(c=>c.label==="Pair")?f.cells.filter(c=>c.label==="Pair").map(c=>c.value):(f.cells.find(c=>c.label==="Emitted")?.value??f.output??"empty").split(","):f.cells.some(c=>/^Row \d+$/.test(c.label))?f.cells.filter(c=>/^Row \d+$/.test(c.label)).map(c=>c.value):(f.output??"empty").split(",");
 return labels.filter(s=>s&&s!=="empty").map(label=>{
  const [a,b]=label.split(":");
  if(id.endsWith("-range"))return {label,left:"L1",right:label==="A"?"R1":"R2"};
  const left=a==="NULL"?undefined:"L"+a;
  const right=b==="NULL"?undefined:id.endsWith("-composite")?b==="X"?"R1":"R2":id.endsWith("-cartesian")?b==="1"?"R1":"R2":b?.startsWith("R")?b:"R"+b;
  return {label,left,right};
 });
}
export default function RelationalGrid({id,values,before,after,phase}:Props){
 const {ref,width}=useStageWidth(),{left,right}=joinInputs(id,values),old=emittedPairs(id,before),next=emittedPairs(id,after),p=clamp01(springProgress(phaseBetween(phase,.05,.85))),committed=phase>=.85;
 const gap=42,w=(width-32-gap)/2,x1=16,x2=16+w+gap,rowH=53,start=77;
 const y=(i:number)=>start+i*rowH,base=start+Math.max(left.length,right.length)*rowH+40;
 const cols=Math.max(1,Math.floor((width-24)/100)),tile=(width-24)/cols,capacity=Math.max(1,old.length,next.length),height=base+Math.ceil(capacity/cols)*53+40;
 const key=(pair:Pair)=>pair.label,retained=old.filter(a=>next.some(b=>key(a)===key(b))),enter=next.filter(a=>!old.some(b=>key(a)===key(b))),exit=old.filter(a=>!next.some(b=>key(a)===key(b)));
 const loc=(i:number)=>({x:12+(i%cols)*tile+tile/2,y:base+Math.floor(i/cols)*53+20});
 const rowAnchor=(row:string|undefined,side:"left"|"right")=>{const list=side==="left"?left:right,i=list.findIndex(r=>r.id===row);return i<0?undefined:{x:side==="left"?x1+w:x2,y:y(i)+20}};
 const pairs=committed?next:old,focus=Number((committed?after:before).title.match(/^Evaluate left (\d+)$/)?.[1]);
 function table(rows:Row[],x:number,side:"left"|"right"){
  return rows.map((row,i)=>{const active=pairs.some(pair=>pair[side]===row.id)||(side==="left"&&focus===i+1),color=side==="left"?"#2563eb":"#7c3aed";return <g key={row.id} transform={"translate("+x+" "+y(i)+")"} opacity={Number.isFinite(focus)&&side==="left"&&focus!==i+1 ? .4 : 1}><rect width={w} height="42" rx="8" fill={active?(side==="left"?"#eff6ff":"#f5f3ff"):"#fff"} stroke={active?color:"#cbd5e1"}/><text x="9" y="15" fill={color} fontSize="10" fontWeight="750">{row.label}</text><text x="9" y="32" fill="#0f172a" fontSize="11" fontWeight="650">{row.value.length>Math.floor(w/6)?row.value.slice(0,Math.floor(w/6)-1)+"…":row.value}</text><title>{row.label+": "+row.value}</title></g>});
 }
 const connector=(pair:Pair,alpha:number)=>{const a=rowAnchor(pair.left,"left"),b=rowAnchor(pair.right,"right");if(!a||!b)return null;return <path key={pair.label} d={"M"+a.x+" "+a.y+" C"+(a.x+gap*.55)+" "+a.y+" "+(b.x-gap*.55)+" "+b.y+" "+b.x+" "+b.y} fill="none" stroke="#0891b2" strokeWidth="2.5" strokeOpacity={alpha}/>};
 const output=(pair:Pair,i:number,progress:number,opacity:number)=>{
  const target=loc(i),a=rowAnchor(pair.left,"left"),b=rowAnchor(pair.right,"right"),origin=a&&b?{x:(a.x+b.x)/2,y:(a.y+b.y)/2}:a??b??target,at=mix(origin,target,progress);
  return <g key={pair.label} data-pair={pair.label} transform={"translate("+at.x+" "+at.y+")"} opacity={opacity}><rect x={-tile/2+5} y="-17" width={tile-10} height="35" rx="8" fill={pair.left&&pair.right?"#cffafe":"#ffedd5"} stroke={pair.left&&pair.right?"#0891b2":"#c2410c"}/><text y="5" textAnchor="middle" fill="#0f172a" fontSize="12" fontWeight="750">{pair.label}</text></g>
 };
 return <div ref={ref} className="bc-vp-root"><svg viewBox={"0 0 "+width+" "+height} role="img" aria-label="SQL input relations and emitted rows" data-primitive="relational-grid">
 <text x={x1} y="24" fontSize="12" fontWeight="750" fill="#2563eb">LEFT RELATION</text><text x={x2} y="24" fontSize="12" fontWeight="750" fill="#7c3aed">RIGHT RELATION</text>
 <text x={width/2} y="49" fontSize="11" fill="#475569" textAnchor="middle">Match according to the current join rule</text>
 {retained.map(a=>connector(a,.9))}{enter.map(a=>connector(a,p))}{exit.map(a=>connector(a,1-p))}
 {table(left,x1,"left")}{table(right,x2,"right")}
 <rect x="10" y={base-22} width={width-20} height={height-base+12} rx="12" fill="#f8fafc" stroke="#cbd5e1"/>
 <text x="20" y={base-6} fill="#475569" fontSize="10" fontWeight="750">EMITTED ROWS · {pairs.length}</text>
 {retained.map(a=>{const i=old.findIndex(b=>b.label===a.label),j=next.findIndex(b=>b.label===a.label);const at=mix(loc(i),loc(j),p);return <g key={a.label} transform={"translate("+(at.x-loc(j).x)+" "+(at.y-loc(j).y)+")"}>{output(a,j,1,1)}</g>})}
 {exit.map(a=>output(a,old.findIndex(b=>b.label===a.label),1,1-p))}
 {enter.map(a=>output(a,next.findIndex(b=>b.label===a.label),p,p))}
 {!pairs.length&&<text x={width/2} y={base+25} textAnchor="middle" fontSize="12" fill="#64748b">No rows emitted at this state</text>}
 </svg><p className="bc-vp-help">Cyan links identify actual matched rows. Orange rows represent NULL extension. Each pair is taken from the authored trace.</p></div>
}
