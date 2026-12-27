import type {Frame} from "./contracts";
import {clamp01,phaseBetween,springProgress} from "../../visual-primitives/geometry";
export const missionThemes:Record<string,{name:string;accent:string;surface:string;label:string;shape:"track"|"rows"|"steps"|"protocol"|"objects"}>={
 beginner:{name:"Programming workshop",accent:"#2563EB",surface:"#EFF6FF",label:"STATE",shape:"track"},
 dsa:{name:"Algorithm arena",accent:"#7C3AED",surface:"#F5F3FF",label:"ALGORITHM",shape:"track"},
 sql:{name:"Query workshop",accent:"#0891B2",surface:"#ECFEFF",label:"RELATION",shape:"rows"},
 dbms:{name:"Database lab",accent:"#0F766E",surface:"#F0FDFA",label:"DATA",shape:"rows"},
 oop:{name:"Object workshop",accent:"#9333EA",surface:"#FAF5FF",label:"OBJECT",shape:"objects"},
 os:{name:"Systems control room",accent:"#C2410C",surface:"#FFF7ED",label:"SYSTEM STATE",shape:"steps"},
 cn:{name:"Network command center",accent:"#1D4ED8",surface:"#EFF6FF",label:"PROTOCOL STATE",shape:"protocol"},
 git_se:{name:"Engineering workshop",accent:"#BE185D",surface:"#FDF2F8",label:"WORKFLOW",shape:"steps"},
 quant:{name:"Number laboratory",accent:"#B45309",surface:"#FFFBEB",label:"QUANTITY",shape:"steps"},
};
export const themeFor=(domain:string)=>missionThemes[domain]??missionThemes.beginner;
type Cell=Frame["cells"][number];
export function identified(cells:readonly Cell[]){
 const count=new Map<string,number>();
 return cells.map(cell=>{const n=count.get(cell.label)??0;count.set(cell.label,n+1);return {...cell,identity:JSON.stringify([cell.label,n])}});
}
/** Repeated labels are displayed as distinct rows, but cannot be assumed to be the same physical entity across frames. */
export function missionEntities(before:Frame,after:Frame,phase:number){
 const old=identified(before.cells),next=identified(after.cells),t=clamp01(phase),committed=t>=.85;
 const duplicates=new Set([...old,...next].filter(c=>old.filter(x=>x.label===c.label).length>1||next.filter(x=>x.label===c.label).length>1).map(c=>c.label));
 const entries=next.map(c=>{const a=old.find(x=>x.identity===c.identity),same=!!a&&!duplicates.has(c.label);
  return {id:c.identity,label:c.label,value:committed||!same?c.value:a!.value,oldValue:same?a!.value:undefined,changed:same&&a!.value!==c.value,entering:!same,active:!!c.active||c.status==="active"||c.status==="match",checked:c.status==="checked",visible:committed||same,departing:false};
 });
 const removed=old.filter(c=>!next.some(x=>x.identity===c.identity)||duplicates.has(c.label)).map(c=>({id:"old:"+c.identity,label:c.label,value:c.value,oldValue:c.value,changed:false,entering:false,active:false,checked:false,visible:!committed,departing:true}));
 return [...entries,...removed].filter(c=>c.visible);
}
export function entryMotion(phase:number,index:number){
 const t=phaseBetween(phase,.85,1),local=clamp01((t-index*.035)/Math.max(.15,1-index*.035)),p=springProgress(local);
 return {dy:12*(1-clamp01(p)),opacity:.45+.55*clamp01(p),scale:1+.04*Math.sin(Math.PI*local)};
}
export function mutationMotion(phase:number){
 const t=phaseBetween(phase,.85,1),p=springProgress(t);
 return {scale:1+.075*Math.max(0,1-clamp01(p)),opacity:1};
}
