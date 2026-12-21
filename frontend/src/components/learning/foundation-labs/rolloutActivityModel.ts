import type {Control,Demo,Frame} from "./contracts";
export const control=(key:string,label:string,min:number,max:number,initial:number):Control=>({key,label,min,max,initial});
export const toggle=(label:string,initial=0)=>control("option",label,0,1,initial);
export const display=(v:unknown)=>typeof v==="number"?String(Number(v.toFixed(6))):String(v);
export const cell=(label:string,value:unknown,active=false)=>({label,value:display(value),active});
export const frame=(title:string,narration:string,values:Record<string,unknown>,output?:unknown,layout:Frame["layout"]="flow"):Frame=>({title,narration,cells:Object.entries(values).map(([k,v])=>cell(k,v,true)),...(output===undefined?{}:{output:display(output)}),layout});
export const lab=(id:string,title:string,purpose:string,controls:Control[],trace:Demo["trace"],trap:string):Demo=>({id:"rollout-"+id,title,purpose,controls,trace,shortcut:purpose,trap});
export const number=(n:number)=>String(n).padStart(3,"0");
