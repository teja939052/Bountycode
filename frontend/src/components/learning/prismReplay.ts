import type {PracticeFrame} from "../../services/api/releasedPractice";
type Row = {label:string;value:string};
export type PrismView = {
 kind:string; states?:Row[];contrast?:Row[];boards?:Record<string,number>[];count?:number;contrast_count?:number|null;
 nodes?:{id:string;label:string;value:string;scale:number}[];
 edges?:{from:number;to:number;rate:string;base:string;delta:string}[];
 evidence_frames?:PracticeFrame[];message?:string;
 diagnostic?:{prompt:string;options:string[]};retest?:{base:string;rates:string[]};probe_outcome?:string;
};
export function prismFrames(view:PrismView):{frames:PracticeFrame[];extra:PracticeFrame[][]}{
 const trace=(rows:Row[]):PracticeFrame[]=>rows.map((row,i)=>({layout:"flow",caption:row.label,cells:rows.slice(0,i+1)}));
 if(view.kind==="quantitative") return {frames:trace(view.states??[]),extra:view.contrast?.length?[trace(view.contrast)]:[]};
 if(view.kind==="percentage") return {frames:(view.nodes??[]).map((n,i)=>({layout:"flow",caption:i===0?"Starting amount":`Apply ${view.edges?.[i-1]?.rate}% to base ${view.edges?.[i-1]?.base}: change ${view.edges?.[i-1]?.delta}`,cells:(view.nodes??[]).slice(0,i+1).map(x=>({label:x.label,value:x.value}))})),extra:[]};
 if(view.kind==="constraint" && !view.boards?.length) return {frames:[{layout:"relation",caption:"No arrangement satisfies all these clues.",cells:[{label:"Valid arrangements",value:"0"}]}],extra:[]};
 if(view.kind==="constraint") return {frames:(view.boards??[]).map((board,i)=>{
  const entries=Object.entries(board).sort((a,b)=>a[1]-b[1]);
  return {layout:"array",caption:`Valid arrangement ${i+1}; ${view.count} total`,cells:entries.map(([entity,seat])=>({label:`Seat ${seat}`,value:entity})),visual:{kind:"indexed_array",label:"Seats in order",items:entries.map(([entity])=>entity),changed:[]}};
 }),extra:[]};
 return {frames:view.evidence_frames??[],extra:[]};
}
