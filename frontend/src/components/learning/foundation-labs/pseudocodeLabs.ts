import type {Demo,Frame} from "./contracts";
const cell=(label:string,value:unknown,active=false)=>({label,value:String(value),active});
const frame=(title:string,narration:string,cells:Frame["cells"],output?:string):Frame=>({title,narration,cells,...(output===undefined?{}:{output})});
export const assignmentOrder:Demo={
 id:"pseudo-assignment-order",title:"Which old values survive?",
 purpose:"Compare sequential updates with simultaneous assignment as explicitly defined in this pseudocode dialect.",
 controls:[{key:"a",label:"Initial a",min:-4,max:9,initial:2},{key:"b",label:"Initial b",min:-4,max:9,initial:9},{key:"parallel",label:"Simultaneous (0=no, 1=yes)",min:0,max:1,initial:0}],
 trace:({a,b,parallel})=>{
  const frames=[frame("Initial state","Both names have independent integer values.",[cell("a",a),cell("b",b)])];
  if(parallel){
   frames.push(frame("Evaluate both right sides","Read old b and old a before either write.",[cell("old a",a),cell("old b",b),cell("new a",b,true),cell("new b",a,true)]));
   return [...frames,frame("Commit both","The values are exchanged.",[cell("a",b,true),cell("b",a,true)],b+","+a)];
  }
  frames.push(frame("a ← b","The first write overwrites old a.",[cell("a",b,true),cell("b",b)]));
  return [...frames,frame("b ← a","The second read uses the updated a, not its old value.",[cell("a",b),cell("b",b,true)],b+","+b)];
 },
 shortcut:"Sequential reads use current state. Simultaneous assignment evaluates all right sides before any writes. Predict the pair separated by a comma.",
 trap:"Two sequential copies are not a swap unless the original values happen to be equal."
};
export const outputOrder:Demo={
 id:"pseudo-output-order",title:"Same final state, different printed trace",
 purpose:"Move PRINT before or after the update. Observe that output is an event at a particular time, not just the final value.",
 controls:[{key:"start",label:"Initial x",min:-3,max:5,initial:0},{key:"step",label:"Increment",min:-2,max:3,initial:2},{key:"n",label:"Iterations",min:0,max:5,initial:3},{key:"after",label:"Print after update (0=no,1=yes)",min:0,max:1,initial:0}],
 trace:({start,step,n,after})=>{
  let x=start;const output:number[]=[],f=[frame("Initialize","Output is initially empty.",[cell("x",x,true),cell("Output","empty")])];
  for(let i=0;i<n;i++){
   if(!after){output.push(x);f.push(frame("Print "+(i+1),"Observe the value before the update.",[cell("x",x,true),cell("Output",output.join(","))]));}
   x+=step;f.push(frame("Update "+(i+1),"Add the stated increment.",[cell("x",x,true),cell("Output",output.join(",")||"empty")]));
   if(after){output.push(x);f.push(frame("Print "+(i+1),"Observe the new value.",[cell("x",x,true),cell("Output",output.join(","))]));}
  }
  return [...f,frame("End","The final state depends on updates; the printed sequence also depends on their order.",[cell("Final x",x),cell("Output",output.join(",")||"empty",true)],output.join(",")||"empty")];
 },
 shortcut:"Final x = start + n × step. For the prediction, enter printed values separated by commas, or empty for zero iterations.",
 trap:"Do not report final x as the complete printed output."
};
export const pseudocodeLabs=[assignmentOrder,outputOrder];
