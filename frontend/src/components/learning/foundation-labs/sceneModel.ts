import type {Frame,Prediction} from "./contracts";
export const valueAt=(frame:Frame,label:string)=>frame.cells.find(c=>c.label===label)?.value;
export const trackIndex=(q:Prediction|undefined)=>{
 if(!q)return -1;
 for(const label of [q.source,q.target]){const m=label?.match(/^\[(\d+)\]$/);if(m)return Number(m[1]);}
 return -1;
};
export function branchPath(frame:Frame,q:Prediction|undefined):"body"|"alternate"|"stop"|"continue"|"unknown"{
 if(!q)return "unknown";
 if(q.operation==="stop")return "stop";
 if(q.operation==="visit")return "continue";
 const gate=valueAt(frame,"Gate"),result=valueAt(frame,"Result");
 if(gate==="open"||gate==="body ran"||result==="pass")return "body";
 if(gate==="closed"||gate==="body skipped"||result==="fail"||q.operation==="skip")return "alternate";
 if(q.operation==="calculate")return "body";
 return "unknown";
}
export function numericValue(value:string|undefined):number|null{
 if(value===undefined||!/^[-+]?\d+(\.\d+)?$/.test(value.trim()))return null;
 const n=Number(value);return Number.isFinite(n)?n:null;
}
export const lerp=(a:number,b:number,t:number)=>a+(b-a)*Math.max(0,Math.min(1,t));
export function signedBar(value:number,limit:number,center=320,half=210){
 const x=center+Math.max(-1,Math.min(1,value/Math.max(1,limit)))*half;
 return {x:Math.min(center,x),width:Math.abs(x-center)};
}
