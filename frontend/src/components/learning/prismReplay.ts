import type {PracticeFrame} from "../../services/api/releasedPractice";
type Row = {label:string;value:string};
export type PrismView = {
 kind:string; states?:Row[];contrast?:Row[];boards?:Record<string,number>[];count?:number;contrast_count?:number|null;
 contrasts?:{label:string;count:number;boards:Record<string,number>[]}[];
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
 if(view.kind==="constraint") {
  const boards=(values:Record<string,number>[],label:string,count:number):PracticeFrame[]=>{
   if(!values.length) return [{layout:"relation",caption:`${label}: no arrangement satisfies the clues`,cells:[{label:"Valid arrangements",value:"0"}]}];
   return values.map((board,i)=>{
    const entries=Object.entries(board).sort((a,b)=>a[1]-b[1]);
    return {layout:"array",caption:`${label}: valid arrangement ${i+1}; ${count} total`,cells:entries.map(([entity,seat])=>({label:`Seat ${seat}`,value:entity})),visual:{kind:"indexed_array",label:"Seats in order",items:entries.map(([entity])=>entity),changed:[]}};
   });
  };
  return {frames:boards(view.boards??[],"Original clues",view.count??0),
   extra:(view.contrasts??[]).map(c=>boards(c.boards,c.label,c.count))};
 }
 return {frames:view.evidence_frames??[],extra:[]};
}
