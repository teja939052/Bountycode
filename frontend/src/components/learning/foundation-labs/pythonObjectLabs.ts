import type {Demo,Frame} from "./contracts";
const cell=(label:string,value:unknown,active=false)=>({label,value:String(value),active});
export const nestedAliases:Demo={
 id:"python-nested-alias",title:"Two rows or two names for one row?",
 purpose:"Inspect list repetition versus independent row construction. The row IDs are symbolic object identities, not memory addresses.",
 controls:[{key:"shared",label:"Repeat a row (1) or construct separately (0)",min:0,max:1,initial:1},{key:"column",label:"Column to change",min:0,max:1,initial:1},{key:"value",label:"New value",min:0,max:9,initial:7}],
 trace:({shared,column,value})=>{
  const a=[0,0],b=shared?a:[0,0];
  const cells=()=>[cell("row 0 → A",JSON.stringify(a)),cell("row 1 → "+(shared?"A":"B"),JSON.stringify(b))];
  const f:Frame[]=[{title:"Construct rows",narration:shared?"Repetition stores two references to A.":"The comprehension constructs distinct row objects.",cells:cells()}];
  a[column]=value;
  return [...f,{title:"Write one cell",narration:shared?"Both row references observe the same mutated object.":"Only the first row changes because the second refers to B.",cells:cells(),output:JSON.stringify([a,b])}];
 },
 shortcut:"Predict the resulting matrix as compact JSON. Repeat immutable values safely; build distinct mutable rows separately.",
 trap:"Repeating an outer list does not deep-copy its elements."
};
export const generatorState:Demo={
 id:"python-generator-resume",title:"Pull one value at a time",
 purpose:"Request a bounded number of next calls and see the generator's suspended position. No work is performed for future values until requested.",
 controls:[{key:"n",label:"Number of values",min:0,max:6,initial:3},{key:"requests",label:"next requests",min:0,max:7,initial:2}],
 trace:({n,requests})=>{
  const out:string[]=[],f:Frame[]=[{title:"Create generator",narration:"Calling a generator function creates its iterator without running the loop body.",cells:[cell("State","not started"),cell("Output","empty")]}];
  let emitted=0;
  for(let i=0;i<requests;i++){
   if(emitted<n){out.push(String(2*emitted));emitted++;f.push({title:"Request "+(i+1),narration:"Run until yield, return one value, and suspend.",cells:[cell("Yielded",out[out.length-1],true),cell("Produced",emitted),cell("State","suspended")]});}
   else {out.push("end");f.push({title:"Request "+(i+1),narration:"The iterator is exhausted; next(g, 'end') returns the fallback.",cells:[cell("State","exhausted",true),cell("Fallback","end")]});}
  }
  return [...f,{title:"Inspect requests",narration:"Only the requested values were produced. A suspended generator can be resumed.",cells:[cell("Produced",emitted),cell("Remaining",n-emitted)],output:out.join(",")||"empty"}];
 },
 shortcut:"For next(g,'end'), predict comma-separated values and end markers, or empty for no requests.",
 trap:"A generator is not a precomputed list and cannot automatically restart after exhaustion."
};
export const pythonObjectLabs=[nestedAliases,generatorState];
