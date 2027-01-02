import type {Control,Demo as CurrentDemo,Frame as CurrentFrame} from "./contracts";
// Compatibility type for the recovered source-bound leaf models. No new
// renderer or public route: current player adapters choose reviewed geometry.
export type LabVisual = {kind:"bars";bars:{label:string;value:number}[]} | {kind:"coordinates";x:number;y:number;extent:number} | {kind:"clock";hour:number;minute:number} | {kind:"shape";shape:"rectangle"|"triangle"|"cube";width:number;height:number};
export type Frame = CurrentFrame & {layout?:"flow"|"array"|"relation"|"timeline"|"passage";visual?:LabVisual};
export type Demo = Omit<CurrentDemo,"trace"> & {trace:(values:Record<string,number>)=>Frame[]};
export const control=(key:string,label:string,min:number,max:number,initial:number):Control=>({key,label,min,max,initial});
export const toggle=(label:string,initial=0)=>control("option",label,0,1,initial);
export const display=(v:unknown)=>typeof v==="number"?String(Number(v.toFixed(6))):String(v);
export const cell=(label:string,value:unknown,active=false)=>({label,value:display(value),active});
export const frame=(title:string,narration:string,values:Record<string,unknown>,output?:unknown,layout:Frame["layout"]="flow"):Frame=>({title,narration,cells:Object.entries(values).map(([k,v])=>cell(k,v,true)),...(output===undefined?{}:{output:display(output)}),layout});
export const lab=(id:string,title:string,purpose:string,controls:Control[],trace:Demo["trace"],trap:string):Demo=>({id:"rollout-"+id,title,purpose,controls,trace,shortcut:purpose,trap});
export const number=(n:number)=>String(n).padStart(3,"0");
