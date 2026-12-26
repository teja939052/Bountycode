import type {Frame} from "../learning/foundation-labs/contracts";
import {clamp01,phaseBetween,springProgress} from "./geometry";
import {useStageWidth} from "./useStageWidth";
import "./visualPrimitives.css";
export const gitHistorySceneIds=Object.freeze(["working-diff","staged-diff","history","show","bisect","tag","fast-forward","merge-commit"].map(x=>"git-workflow-"+x));
const read=(f:Frame,k:string)=>f.cells.find(c=>c.label===k)?.value;
export default function GitHistoryScene({id,values:v,before,after,phase,initial}:{id:string;values:Record<string,number>;before:Frame;after:Frame;phase:number;initial:Frame}){
 const {ref,width}=useStageWidth(),p=clamp01(springProgress(phaseBetween(phase,.05,.85))),done=phase>=.85,cur=done?after:before,kind=id.replace("git-workflow-",""),terminal=after.title==="Result",f=terminal?before:after;
 let height=220,picture:import("react").ReactNode;
 if(kind==="working-diff"||kind==="staged-diff"){
  const names=["HEAD","Index","Working"],cw=(width-44)/3,compare=kind==="working-diff"?[1,2]:[0,1];
  picture=<>{names.map((n,i)=><g key={n} transform={"translate("+(14+i*(cw+8))+" 65)"}><rect width={cw} height="61" rx="8" fill={compare.includes(i)?"#fdf2f8":"#f8fafc"} stroke={compare.includes(i)?"#be185d":"#cbd5e1"}/><text x={cw/2} y="19" fontSize="11" textAnchor="middle" fill="#475569">{n}</text><text x={cw/2} y="44" fontSize="17" fontWeight="750" textAnchor="middle" fill="#831843">{read(initial,n)}</text></g>)}<path d={"M"+(14+compare[0]*(cw+8)+cw/2)+" 130 V145 H"+(14+compare[1]*(cw+8)+cw/2)+" V130"} stroke="#be185d" strokeWidth="2" strokeDasharray="4 3" fill="none"/><text x={width/2} y="180" textAnchor="middle" fontSize="14" fill="#831843" opacity={cur===initial?0:p}>{cur.output??read(cur,"Diff")??"Compare snapshots"}</text></>;
 }else if(kind==="bisect"||kind==="tag"){
  const range=kind==="bisect"?16:Math.max(v.release+v.advance,1),scale=(width-44)/range;
  const n=(f:Frame,k:string,def:number)=>Number(read(f,k)??def);
  const a=kind==="bisect"?n(before,"Good",0):v.release,b=kind==="bisect"?n(f,"Good",a):v.release,c=kind==="bisect"?n(before,"Bad",16):n(before,"Branch",v.release),d=kind==="bisect"?n(f,"Bad",c):n(f,"Branch",c);
  const low=a+(b-a)*p,high=c+(d-c)*p;
  picture=<><line x1="22" y1="100" x2={width-22} y2="100" stroke="#cbd5e1" strokeWidth="3"/>{Array.from({length:range+1},(_,i)=><circle key={i} cx={22+i*scale} cy="100" r={range>10?4:6} fill={i>=low&&i<=high?"#be185d":"#cbd5e1"}/>)}{[{x:low,label:kind==="bisect"?"Good":"v1 tag",color:"#047857"},{x:high,label:kind==="bisect"?"Bad":"Branch",color:"#be185d"}].map((q,i)=><g key={i} transform={"translate("+(22+q.x*scale)+" "+(i?137:67)+")"}><rect x="-26" y="-12" width="52" height="24" rx="6" fill={q.color}/><text y="4" textAnchor="middle" fontSize="10" fontWeight="700" fill="white">{q.label}</text></g>)}<text x="16" y="194" fontSize="12" fill="#475569">{cur.output!==undefined?"Result: "+cur.output:cur.title}</text></>;
 }else{
  const graph=kind==="merge-commit"||kind==="fast-forward",diverged=kind==="merge-commit"||kind==="fast-forward"&&v.option===1;
  const points:Record<string,{x:number;y:number}>={A:{x:42,y:108},B:{x:width*.46,y:graph?71:108},C:{x:width-43,y:graph?71:108},D:{x:width*.46,y:156},M:{x:width-43,y:144}};
  const edges=kind==="merge-commit"?[["A","B"],["A","C"]]:[["A","B"],["B","C"],...(diverged?[["A","D"]]:[])];
  const merged=kind==="merge-commit"&&read(f,"Result")==="M",nodes=[...new Set(edges.flat())];
  const selected=kind==="show"?read(cur,"Commit"):kind==="history"?read(cur,"Commits")?.split(",")[0]:read(cur,"main")??(merged&&done?"M":undefined);
  picture=<>{edges.map(([a,b])=><path key={a+b} d={"M"+points[a].x+" "+points[a].y+" L"+points[b].x+" "+points[b].y} stroke="#cbd5e1" strokeWidth="2" fill="none"/>)}{nodes.map(k=><g key={k} transform={"translate("+points[k].x+" "+points[k].y+")"}><circle r="17" fill={selected===k?"#be185d":"#fdf2f8"} stroke="#be185d"/><text y="4" textAnchor="middle" fill={selected===k?"white":"#831843"} fontSize="12" fontWeight="750">{k}</text></g>)}{merged&&<g opacity={p}>{["B","C"].map(k=><path key={k} d={"M"+points[k].x+" "+points[k].y+" L"+points.M.x+" "+points.M.y} stroke="#be185d" strokeWidth="2" fill="none"/>)}<circle cx={points.M.x} cy={points.M.y} r="17" fill="#be185d"/><text x={points.M.x} y={points.M.y+4} textAnchor="middle" fill="white" fontSize="12">M</text></g>}<text x="16" y="203" fontSize="12" fill="#475569">{cur.output??cur.title}</text></>;
 }
 return <div ref={ref} className="bc-vp-root"><svg viewBox={"0 0 "+width+" "+height} role="img" aria-label="Git snapshot and commit history" data-primitive="git-history"><text x="16" y="24" fill="#be185d" fontSize="12" fontWeight="750">{kind.toUpperCase().replaceAll("-"," ")}</text>{picture}</svg><p className="bc-vp-help">The diagram represents the bounded authored commit or snapshot model, not a live Git repository.</p></div>
}
